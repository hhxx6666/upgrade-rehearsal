import json
import tarfile
from pathlib import Path

import pytest

from upgrade_rehearsal.cli import main
from upgrade_rehearsal.docker import Command
from upgrade_rehearsal.evidence import FAIL, PASS, SIGNAL_TEXT, UNKNOWN, CheckError, Report
from upgrade_rehearsal.executor import classify, export_backup, run_path, run_rehearsals
from upgrade_rehearsal.immich import Immich
from upgrade_rehearsal.spec import DIRECT, SOURCE, STAGED, TARGET, Asset, Backup, Config, Login, Timeouts


def test_seed_publish_is_retryable_after_partial_media_export(tmp_path, monkeypatch, config):
    output = tmp_path / "sample-backup"
    reports = tmp_path / "reports"
    interrupted = True

    def generate(_report, staged, _timeouts):
        assert staged.parent == output.parent
        assert staged != output and not output.exists()
        dump = staged / "database.dump"
        dump.write_bytes(b"PGDMP")
        media = staged / "media"
        media.mkdir()
        (media / "photo.png").write_bytes(b"partial" if interrupted else b"complete")
        if interrupted:
            raise CheckError("sample-media-failed", "Injected failure during export.")
        return Backup(dump, media, config.backup.login, config.backup.assets)

    monkeypatch.setattr("upgrade_rehearsal.cli.preflight", lambda: ("ready", "Docker stubbed."))
    monkeypatch.setattr("upgrade_rehearsal.cli.generate_backup", generate)
    args = ["seed", "--output", str(output), "--report-dir", str(reports)]
    assert main(args) == 2
    assert not output.exists()
    assert not list(tmp_path.glob(".upgrade-rehearsal-seed-*"))
    interrupted = False
    assert main(args) == 0
    assert (output / "media" / "photo.png").read_bytes() == b"complete"
    assert (output / "database.dump").read_bytes() == b"PGDMP"
    assert (output / "rehearsal.yaml").is_file() and (output / "sample.env").is_file()
    assert main(args) == 2
    assert (output / "media" / "photo.png").read_bytes() == b"complete"
    assert not list(tmp_path.glob(".upgrade-rehearsal-seed-*"))


def test_seed_refuses_report_directory_inside_the_backup(tmp_path):
    output = tmp_path / "sample-backup"
    assert main(["seed", "--output", str(output), "--report-dir", str(output / "reports")]) == 2
    assert not output.exists()


@pytest.fixture
def config(tmp_path):
    dump = tmp_path / "private-backup.dump"
    dump.write_bytes(b"PGDMP private-database-content")
    media = tmp_path / "private-media"
    media.mkdir()
    (media / "private-photo.png").write_bytes(b"private-photo-bytes")
    login = Login("private-email@example.test", "private-password")
    return Config(Backup(dump, media, login, (Asset("9c898770-b501-4a62-88b0-1f6175fff885", "1" * 64),)), (DIRECT, STAGED))


class FakeProject:
    def __init__(self, work, timeouts, *, failure=None):
        self.work = work
        self.timeouts = timeouts
        self.failure = failure
        self.version = SOURCE
        self.dump = None
        self.media = None
        self.cleaned = False

    def pull(self, version):
        self.version = version
        return "image", "Images ready."

    def dependencies(self):
        return "dependencies", "Dependencies ready."

    def start(self):
        if self.failure == "interrupt":
            raise KeyboardInterrupt
        return "start", "Container started."

    def compose(self, *args, **options):
        if "psql" in args:
            table = "asset" if self.version == TARGET else "assets"
            assert args[-1] == f"SELECT count(*) FROM public.{table}"
            count = 0 if self.version == TARGET and self.failure == "asset-loss" else 1
            return Command(0, f"{count}\n".encode(), b"")
        stream = options["stdin"]
        if "pg_restore" in args:
            if "--list" in args:
                content = b"3316; 0 16394 TABLE DATA public assets postgres\n"
                return Command(0, b"" if self.failure == "archive" else content, b"")
            assert "--single-transaction" in args
            self.dump = stream.read()
            if self.failure == "restore":
                return Command(1, b"", b"private database error /private-path")
        else:
            with tarfile.open(fileobj=stream) as archive:
                file = archive.extractfile("private-photo.png")
                assert file is not None
                self.media = file.read()
        return Command(0, b"", b"")

    def cleanup(self):
        self.cleaned = True
        return "cleanup-verified", "Project resources removed."


class FakeAPI(Immich):
    def migration(self):
        if self.project.version == TARGET and self.project.failure == "migration":
            raise CheckError("invalid-upgrade-path", SIGNAL_TEXT["invalid-upgrade-path"], FAIL)
        return "migrated", "Bootstrap completed."

    def ready(self):
        if self.project.version == TARGET and self.project.failure == "startup":
            raise CheckError("startup-timeout", "API readiness timed out.")
        return "ready", "API ready."

    def probe(self, operation, **arguments):
        if operation == "login":
            assert arguments["fields"]["password"] == "private-password"
            return {"status": 201, "value": "private-token"}
        if operation == "asset":
            return {"status": 200, "value": arguments["asset_id"]}
        if self.project.version == TARGET:
            if self.project.failure == "missing":
                return {"status": 404}
            if self.project.failure == "digest":
                return {"status": 200, "match": False}
        return {"status": 200, "match": True}


def test_paths_restore_the_same_unmodified_backup_in_separate_projects(config, tmp_path):
    report = Report("demo")
    projects = []

    def execute(report, config, versions):
        def factory(work, timeouts):
            project = FakeProject(work, timeouts, failure="migration" if versions == DIRECT else None)
            projects.append(project)
            return project

        return run_path(report, config, versions, project_factory=factory, api_factory=FakeAPI)

    before = {f: (f.read_bytes(), f.stat().st_mtime_ns) for f in (config.backup.dump, *config.backup.media.iterdir())}
    run_rehearsals(report, config, execute=execute)
    assert len(projects) == 2
    assert projects[0].work != projects[1].work
    assert all(project.cleaned and not project.work.exists() for project in projects)
    assert projects[0].media == projects[1].media == b"private-photo-bytes"
    assert projects[0].dump == projects[1].dump == b"PGDMP private-database-content"
    assert all((file.read_bytes(), file.stat().st_mtime_ns) == value for file, value in before.items())
    assert [path.status for path in report.paths] == [FAIL, PASS]
    assert classify(report, demonstration=True) == PASS
    assert classify(report, demonstration=False) == FAIL
    assert report.paths[1].final_originals[0].status == PASS
    paths = report.as_json()["paths"]
    assert paths[0]["restored_asset_rows"] == paths[1]["restored_asset_rows"] == 1
    assert paths[0]["asset_counts"] == {SOURCE: 1}
    assert paths[1]["asset_counts"] == {SOURCE: 1, STAGED[1]: 1, TARGET: 1}
    assert paths[0]["asset_coverage"][TARGET] == {
        "requested": 1, "attempted": 0, "matched": 0, "matched_fraction": 0,
    }
    assert paths[1]["asset_coverage"][TARGET] == {
        "requested": 1, "attempted": 1, "matched": 1, "matched_fraction": 1,
    }
    assert f"| Path A | {TARGET} | 1 | 0 | 0 | 0.0% |" in report.markdown()
    assert f"| Path B | 1 | {TARGET} | 1 | 0 |" in report.markdown()
    assert report.analysis[0]["next_path"] == STAGED
    report.write(tmp_path / "reports")
    for file in (tmp_path / "reports").iterdir():
        text = file.read_text(encoding="utf-8")
        assert "private-" not in text and "9c898770" not in text and "1" * 64 not in text


@pytest.mark.parametrize("failure, code, verdict", [
    ("archive", "archive-incompatible", UNKNOWN),
    ("restore", "restore-failed", UNKNOWN),
    ("migration", "invalid-upgrade-path", FAIL),
    ("startup", "startup-timeout", UNKNOWN),
    ("missing", "original-missing", FAIL),
    ("digest", "sha256-mismatch", FAIL),
    ("asset-loss", "asset-count-changed", FAIL),
])
def test_failed_checks_have_distinct_evidence(config, failure, code, verdict):
    report = Report("run")
    outcome = run_path(report, config, DIRECT, api_factory=FakeAPI,
                       project_factory=lambda work, timeout: FakeProject(work, timeout, failure=failure))
    assert outcome.status == verdict
    assert report.evidence_for(outcome.first_failure).code == code
    assert outcome.stages[-1].name == "cleanup"
    assert outcome.stages[-1].status == PASS
    if failure in {"restore", "archive"}:
        assert not any(stage.version == TARGET for stage in outcome.stages)
    if failure == "archive":
        assert not any(stage.name == "restore database" for stage in outcome.stages)
    if failure == "asset-loss":
        assert outcome.restored_asset_rows == 1 and outcome.asset_counts[TARGET] == 0
        assert not outcome.final_originals
    if failure in {"missing", "digest"}:
        assert outcome.final_originals[0].status == FAIL
        assert outcome.asset_coverage()[TARGET] == {
            "requested": 1, "attempted": 1, "matched": 0, "matched_fraction": 0,
        }


def test_interrupt_cleans_project_and_removes_temporary_workspace(config):
    report = Report("run")
    projects = []

    def factory(work, timeouts):
        project = FakeProject(work, timeouts, failure="interrupt")
        projects.append(project)
        return project

    with pytest.raises(KeyboardInterrupt):
        run_path(report, config, DIRECT, api_factory=FakeAPI, project_factory=factory)
    assert projects[0].cleaned and not projects[0].work.exists()
    assert report.paths[0].status == UNKNOWN
    assert report.evidence_for(report.paths[0].first_failure).code == "interrupted"


def test_startup_deadline_is_distinct_from_migration(monkeypatch):
    project = FakeProject(Path.cwd(), Timeouts())
    api = Immich(project)
    monkeypatch.setattr(api, "probe", lambda *args, **kwargs: {"status": 0})

    def deadline(seconds, check, code, message):
        assert not check(seconds)
        raise CheckError(code, message)

    monkeypatch.setattr("upgrade_rehearsal.immich.wait_for", deadline)
    with pytest.raises(CheckError) as error:
        api.ready()
    assert error.value.code == "startup-timeout"


def test_probe_passes_login_over_stdin_only():
    class Project:
        timeouts = Timeouts()

        def compose(self, *args, **options):
            assert not any("sensitive-password" in arg for arg in args)
            assert json.loads(options["data"])["fields"]["password"] == "sensitive-password"
            return Command(0, b'{"status":201,"value":"sensitive-token"}', b"")

    result = Immich(Project()).authenticate(Login("user@example.test", "sensitive-password"))
    assert "sensitive" not in str(result)


def test_seed_media_export_resolves_host_paths_before_changing_compose_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    destination = Path("sample-backup")
    destination.mkdir()

    class Project:
        timeouts = Timeouts()

        def compose(self, *args, **options):
            if args[0] == "cp":
                assert Path(args[-1]) == tmp_path / "sample-backup" / "media"
            if "pg_dump" in args:
                options["stdout"].write(b"PGDMP")
            return Command(0, b"", b"")

    assert export_backup(Project(), destination)[0] == "sample-exported"
    assert (destination / "database.dump").read_bytes() == b"PGDMP"
