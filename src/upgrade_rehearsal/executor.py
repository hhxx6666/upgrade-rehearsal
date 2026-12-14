import os
import secrets
import signal
from collections.abc import Callable
from contextlib import contextmanager
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from .backup import asset_row_count, copy_media, inspect_database_archive, restore_database
from .docker import Project
from .evidence import FAIL, PASS, UNKNOWN, CheckError, PathResult
from .immich import Immich, png_image
from .spec import (
    DEFAULT_REGISTRY,
    DIRECT,
    DOCS,
    SOURCE,
    STAGED,
    TARGET,
    Asset,
    Backup,
    Login,
    ReleaseRegistry,
    Timeouts,
)

SAMPLE_ASSETS = (("rehearsal.png", "image/png"), ("rehearsal.mp4", "video/mp4"))


@contextmanager
def cleanup_on_exit(report, stages, project):
    try:
        yield
    finally:
        # An initial interrupt reaches this block. A repeat during cleanup should not cut it short.
        handlers = {}
        try:
            for name in (signal.SIGINT, signal.SIGTERM):
                try:
                    handlers[name] = signal.signal(name, signal.SIG_IGN)
                except ValueError:
                    pass  # The library may run in a background thread without signal handlers.
            try:
                report.step(stages, "cleanup", project.cleanup)
            except CheckError:
                pass  # The failed cleanup stage remains visible and affects the verdict.
        finally:
            for name, handler in handlers.items():
                signal.signal(name, handler)


def boot(report, stages, project, api, version):
    report.step(stages, "image pull", lambda: project.pull(version), version=version)
    report.step(stages, "dependencies", project.dependencies, version=version)
    start_application(report, stages, project, api, version)


def start_application(report, stages, project, api, version):
    report.step(stages, "container start", project.start, version=version)
    report.step(stages, "migration", api.migration, version=version)
    report.step(stages, "API readiness", api.ready, version=version)


def verify(report, stages, api, backup, version):
    report.step(stages, "authentication", lambda: api.authenticate(backup.login), version=version)
    for index, asset in enumerate(backup.assets, start=1):
        alias = f"asset-{index}"
        report.step(stages, "read asset", lambda asset=asset: api.asset(asset), version=version, asset=alias)
        report.step(stages, "original SHA-256", lambda asset=asset: api.original(asset), version=version, asset=alias)


def run_path(report, config, versions, *, project_factory=Project, api_factory=Immich):
    source = versions[0]
    label = "Path A" if len(versions) == 2 else "Path B"
    path = PathResult(label, versions, assets_requested=len(config.backup.assets))
    report.paths.append(path)
    try:
        with TemporaryDirectory(prefix="upgrade-rehearsal-") as temporary:
            step = report.step
            stages = path.stages
            if project_factory is Project:
                project = Project(Path(temporary), config.timeouts, registry=config.registry, source_version=source)
            else:
                project = project_factory(Path(temporary), config.timeouts)
            api = api_factory(project)

            def check_count(version):
                count = asset_row_count(project, version)
                path.asset_counts[version] = count
                if count != path.restored_asset_rows:
                    raise CheckError("asset-count-changed",
                                     f"Database asset rows changed from {path.restored_asset_rows} to {count}.", FAIL)
                return "asset-count-matched", f"Database asset row count matched the restore baseline ({count})."

            def restored_count():
                path.restored_asset_rows = asset_row_count(project, source)
                return "asset-count-baseline", f"The restored database contains {path.restored_asset_rows} asset rows."

            with cleanup_on_exit(report, stages, project):
                step(stages, "image pull", lambda: project.pull(source), version=source)
                step(stages, "dependencies", project.dependencies, version=source)
                step(stages, "archive preflight",
                     lambda: inspect_database_archive(project, config.backup.dump, source_version=source),
                     version=source)
                step(stages, "restore database", lambda: restore_database(project, config.backup.dump), version=source)
                step(stages, "restored asset rows", restored_count, version=source)
                step(stages, "copy media", lambda: copy_media(project, config.backup.media), version=source)
                start_application(report, stages, project, api, source)
                step(stages, "database asset rows", lambda: check_count(source), version=source)
                verify(report, stages, api, config.backup, source)
                for version in versions[1:]:
                    boot(report, stages, project, api, version)
                    step(stages, "database asset rows", lambda version=version: check_count(version), version=version)
                    verify(report, stages, api, config.backup, version)
    except CheckError:
        pass
    except OSError:
        def unavailable():
            raise CheckError("workspace-unavailable", "The isolated project workspace could not be used.")

        try:
            report.step(path.stages, "temporary workspace", unavailable)
        except CheckError:
            pass
    finally:
        path.finish()
    return path


def export_backup(project, destination):
    deadline = project.timeouts.restore
    stopped = project.compose("stop", "-t", "15", "immich", timeout=project.timeouts.startup)
    if stopped.code:
        raise CheckError("sample-stop-failed", "Could not stop Immich before taking the synthetic backup.")
    with (destination / "database.dump").open("wb") as stream:
        dumped = project.compose("exec", "-T", "database", "pg_dump", "--username=postgres", "--dbname=immich",
                                 "--format=custom", "--no-owner", "--no-acl", timeout=deadline, stdout=stream)
    if dumped.code:
        raise CheckError("sample-dump-failed", "pg_dump could not export the synthetic database.")
    media = destination / "media"
    media.mkdir()
    copied = project.compose("cp", "probe:/media/.", str(media.resolve()), timeout=deadline)
    if copied.code:
        raise CheckError("sample-media-failed", "Compose could not export the synthetic media.")
    return "sample-exported", "The custom-format database dump and media tree were exported from the stopped instance."


def generate_backup(
    report,
    destination: Path,
    timeouts: Timeouts,
    *,
    registry: ReleaseRegistry = DEFAULT_REGISTRY,
    source_version: str | None = None,
) -> Backup:
    source = source_version or (registry.paths[0][0] if registry.paths else SOURCE)
    login = Login("rehearsal@example.test", secrets.token_urlsafe(24))
    with TemporaryDirectory(prefix="upgrade-rehearsal-seed-") as temporary:
        project = Project(Path(temporary), timeouts, registry=registry, source_version=source)
        api = Immich(project)
        stages = report.setup
        with cleanup_on_exit(report, stages, project):
            boot(report, stages, project, api, source)
            report.step(stages, "create synthetic account", lambda: api.authenticate(login, create=True), version=source)
            assets = []

            for number, (filename, media_type) in enumerate(SAMPLE_ASSETS, start=1):
                def upload(filename=filename, media_type=media_type):
                    content = (png_image() if media_type == "image/png"
                               else files(__package__).joinpath("sample.mp4").read_bytes())
                    assets.append(Asset(*api.upload(content, filename=filename, media_type=media_type)))
                    return "sample-uploaded", f"Immich returned a new asset ID for the synthetic {media_type}."

                label = f"asset-{number}"
                report.step(stages, f"upload synthetic {media_type}", upload, version=source, asset=label)
                asset = assets[-1]
                report.step(stages, "read asset", lambda asset=asset: api.asset(asset), version=source, asset=label)
                report.step(stages, "original SHA-256", lambda asset=asset: api.original(asset), version=source, asset=label)
            report.step(stages, "export synthetic backup", lambda: export_backup(project, destination), version=source)
        if stages[-1].status != PASS:
            raise CheckError("seed-cleanup-failed", "Cleanup of the synthetic source project could not be verified.")
    return Backup(destination / "database.dump", destination / "media", login, tuple(assets))


def save_example(
    backup,
    destination,
    *,
    registry: ReleaseRegistry = DEFAULT_REGISTRY,
    source_version: str | None = None,
):
    if registry is DEFAULT_REGISTRY and source_version is None:
        source, target, selected_paths = SOURCE, TARGET, (DIRECT, STAGED)
    else:
        source = source_version or registry.paths[0][0]
        target = registry.paths[0][-1]
        selected_paths = registry.supported_for(source, target) or (registry.paths[0],)
    config = {
        "source": source,
        "target": target,
        "paths": [list(path) for path in selected_paths],
        "backup": {"dump": "database.dump", "media": "media"},
        "auth": {"email_env": "IMMICH_REHEARSAL_EMAIL", "password_env": "IMMICH_REHEARSAL_PASSWORD"},
        "assets": [{"id": asset.id, "sha256": asset.sha256} for asset in backup.assets],
    }
    (destination / "rehearsal.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    fd = os.open(destination / "sample.env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as secret:
        secret.write(f"export IMMICH_REHEARSAL_EMAIL={backup.login.email}\n"
                     f"export IMMICH_REHEARSAL_PASSWORD={backup.login.password}\n")


def classify(report, demonstration):
    if any(stage.status != PASS for stage in report.setup) or not report.paths:
        return UNKNOWN
    if demonstration:
        if len(report.paths) != 2 or any(path.status == UNKNOWN for path in report.paths):
            return UNKNOWN
        direct, staged = report.paths
        failure = direct.first_failure
        if (direct.status == FAIL and failure is not None and failure.version == TARGET
                and failure.name == "migration" and report.evidence_for(failure).code == "invalid-upgrade-path"
                and staged.status == PASS and staged.final_originals):
            return PASS
        return FAIL
    statuses = {path.status for path in report.paths}
    if FAIL in statuses:
        return FAIL
    if UNKNOWN in statuses:
        return UNKNOWN
    return PASS


def explain_rules(report, path, candidates, *, docs=DOCS):
    stage = path.first_failure
    if stage is None or report.evidence_for(stage).code != "invalid-upgrade-path":
        return None
    doc_links = [docs["typeorm"]] if "typeorm" in docs else []
    item = {"mode": "built-in", "diagnosis": "Immich reported the documented TypeORM upgrade path error",
            "failure_stage": stage.name, "evidence_ids": [stage.evidence_id], "documentation_links": doc_links,
            "next_path": STAGED if STAGED in candidates else None}
    report.analysis.append(item)
    return item


def run_rehearsals(report, config, *, analyze: Callable | None = None, execute=run_path):
    pending = list(config.paths)
    while pending:
        versions = pending.pop(0)
        outcome = execute(report, config, versions)
        explanation = explain_rules(report, outcome, pending, docs=config.registry.docs)
        suggested = explanation.get("next_path") if explanation else None
        if analyze is not None and outcome.first_failure is not None:
            item = analyze(report, outcome, tuple(pending))
            report.analysis.append(item)
            if item.get("next_path"):
                suggested = tuple(item["next_path"])
        if suggested in pending:
            pending.remove(suggested)
            pending.insert(0, suggested)
