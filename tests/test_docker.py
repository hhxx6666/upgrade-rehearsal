import pytest
import yaml

from upgrade_rehearsal.docker import PROJECT_LABEL, Command, Project, preflight
from upgrade_rehearsal.evidence import UNKNOWN, CheckError
from upgrade_rehearsal.spec import SOURCE, TARGET, Timeouts, parse_registry


@pytest.mark.parametrize("version", [b"2.40.1\n", b"v5.1.3\n", b"1.29.2\n"])
def test_preflight_checks_the_compose_plugin_and_linux_daemon(monkeypatch, version):
    def invoke(args, **kwargs):
        return Command(0, version if args[1:3] == ["compose", "version"] else b"linux/x86_64\n", b"")

    monkeypatch.setattr("upgrade_rehearsal.docker.invoke", invoke)
    if version.startswith(b"1."):
        with pytest.raises(CheckError, match="Compose v2 or v5"):
            preflight()
    else:
        assert preflight()[0] == "docker-ready"


def test_cleanup_uses_compose_project_and_both_resource_labels(tmp_path, monkeypatch):
    project = Project(tmp_path, Timeouts())
    project.begun = True
    seen = []

    def invoke(args, **kwargs):
        seen.append(args)
        if args[1] == "compose":
            assert args[args.index("--project-name") + 1] == project.name
            assert "--volumes" in args and "down" in args
        elif args[2] == "ls":
            assert f"label=com.docker.compose.project={project.name}" in args
            assert f"label={PROJECT_LABEL}={project.name}" in args
            # Simulate a container that Compose left behind.
            if args[1] == "container" and not any(command[1:3] == ["container", "rm"] for command in seen):
                return Command(0, b"cab123\n", b"")
        else:
            assert args == ["docker", "container", "rm", "-f", "cab123"]
        return Command(0, b"", b"")

    monkeypatch.setattr("upgrade_rehearsal.docker.invoke", invoke)
    assert project.cleanup()[0] == "cleanup-verified"
    assert len(seen) == 6


def test_images_and_project_are_fixed_before_launch(tmp_path, monkeypatch):
    workspaces = [tmp_path / name for name in ("first", "second")]
    for workspace in workspaces:
        workspace.mkdir()
    first, second = (Project(workspace, Timeouts()) for workspace in workspaces)
    assert first.name != second.name
    assert first.env["UR_DB_PASSWORD"] != second.env["UR_DB_PASSWORD"]
    observed = []

    def invoke(args, *, env, **kwargs):
        observed.append((args, env))
        return Command(0, b"", b"")

    monkeypatch.setattr("upgrade_rehearsal.docker.invoke", invoke)
    first.pull(SOURCE)
    first.pull(TARGET)
    assert f":{SOURCE}@sha256:" in observed[0][1]["UR_SERVER"] and "pgvecto-rs" in observed[0][1]["UR_DATABASE"]
    assert f":{TARGET}@sha256:" in observed[1][1]["UR_SERVER"] and "vectorchord" in observed[1][1]["UR_DATABASE"]
    assert "legacy.yaml" in " ".join(observed[0][0])
    assert "legacy.yaml" not in " ".join(observed[1][0])


def test_registry_timeout_is_independent_of_migration_and_redacted(tmp_path, monkeypatch):
    project = Project(tmp_path, Timeouts())
    monkeypatch.setattr(project, "compose", lambda *args, **kwargs: Command(1, b"", b"i/o timeout /private/file"))
    with pytest.raises(CheckError) as error:
        project.pull(TARGET)
    assert error.value.code == "registry-timeout" and error.value.status == UNKNOWN
    assert "private" not in str(error.value)


def test_declarative_media_mount_and_env_generate_release_compose_overlays(tmp_path, monkeypatch):
    digest = "a" * 64
    registry = parse_registry({
        "schema_version": 1,
        "releases": {
            "v1.137.0": {
                "server_image": f"ghcr.io/immich-app/immich-server:v1.137.0@sha256:{digest}",
                "database_image": f"ghcr.io/immich-app/postgres:14@sha256:{digest}",
                "cache_image": f"docker.io/valkey/valkey:8@sha256:{digest}",
                "overlay": "target",
                "media_mount": "/usr/src/app/upload",
                "env": {"IMMICH_LOG_LEVEL": "verbose"},
            },
            "v1.140.0": {
                "server_image": f"ghcr.io/immich-app/immich-server:v1.140.0@sha256:{digest}",
                "database_image": f"ghcr.io/immich-app/postgres:14@sha256:{digest}",
                "cache_image": f"docker.io/valkey/valkey:8@sha256:{digest}",
                "overlay": "target",
                "media_mount": "/data",
                "env": {"IMMICH_LOG_LEVEL": "debug", "DB_STORAGE_TYPE": "SSD"},
            },
        },
        "paths": [["v1.137.0", "v1.140.0"]],
    })
    project = Project(tmp_path, Timeouts(), registry=registry, source_version="v1.137.0")
    observed = []

    def invoke(args, *, env, **kwargs):
        observed.append((args, env))
        return Command(0, b"", b"")

    monkeypatch.setattr("upgrade_rehearsal.docker.invoke", invoke)
    project.pull("v1.137.0")
    project.pull("v1.140.0")

    args_137, env_137 = observed[0]
    assert env_137["UR_MEDIA_MOUNT"] == "/usr/src/app/upload"
    assert "target.yaml" in " ".join(args_137)
    assert "release-v1.137.0.yaml" in " ".join(args_137)
    overlay_137 = yaml.safe_load((tmp_path / "release-v1.137.0.yaml").read_text(encoding="utf-8"))
    assert overlay_137 == {"services": {"immich": {"environment": {"IMMICH_LOG_LEVEL": "verbose"}}}}

    args_140, env_140 = observed[1]
    assert env_140["UR_MEDIA_MOUNT"] == "/data"
    assert "target.yaml" not in " ".join(args_140)
    assert "release-v1.140.0.yaml" in " ".join(args_140)
    overlay_140 = yaml.safe_load((tmp_path / "release-v1.140.0.yaml").read_text(encoding="utf-8"))
    immich_140 = overlay_140["services"]["immich"]
    assert immich_140["environment"] == {
        "IMMICH_MEDIA_LOCATION": "/data",
        "IMMICH_LOG_LEVEL": "debug",
        "DB_STORAGE_TYPE": "SSD",
    }
    assert "tmpfs" not in immich_140
