import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from upgrade_rehearsal.backup import validate_backup
from upgrade_rehearsal.cli import checked_config, main
from upgrade_rehearsal.evidence import CheckError
from upgrade_rehearsal.spec import DIRECT, STAGED, ConfigError, load_config


@pytest.fixture
def example(tmp_path, monkeypatch):
    config_file = tmp_path / "rehearsal.yaml"
    config_file.write_bytes((Path(__file__).parent.parent / "examples" / "rehearsal.yaml").read_bytes())
    monkeypatch.setenv("IMMICH_REHEARSAL_EMAIL", "example@example.test")
    monkeypatch.setenv("IMMICH_REHEARSAL_PASSWORD", "test-secret")
    return config_file


def test_example_parses_and_paths_are_relative_to_config(example):
    config = load_config(example)
    assert config.paths == (DIRECT, STAGED)
    assert config.backup.media == example.parent / "media"
    assert "test-secret" not in repr(config)
    with pytest.raises(ConfigError, match="outside"):
        checked_config(example, config.backup.media / "reports")


def test_rejects_duplicate_keys_and_unlisted_versions(example):
    config = example.read_text(encoding="utf-8")
    example.write_text(config + "source: v1.131.3\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(example)
    example.write_text(config.replace("v1.132.3", "v1.133.0"), encoding="utf-8")
    with pytest.raises(ConfigError, match="Unsupported"):
        load_config(example)


def test_rejects_a_plain_sql_dump(example):
    config = load_config(example)
    config.backup.dump.write_bytes(b"CREATE TABLE example (id INTEGER);")
    config.backup.media.mkdir()
    with pytest.raises(CheckError) as error:
        validate_backup(config.backup)
    assert error.value.code == "unsupported-dump"


def test_preflight_opens_nested_regular_media_files_and_rejects_special_entries(example, monkeypatch):
    config = load_config(example)
    config.backup.dump.write_bytes(b"PGDMP header fixture")
    (config.backup.media / "upload").mkdir(parents=True)
    original = config.backup.media / "upload" / "photo.png"
    original.write_bytes(b"image")
    assert "Opened 1" in validate_backup(config.backup)[1]

    real_lstat = Path.lstat
    monkeypatch.setattr(Path, "lstat",
                        lambda path: SimpleNamespace(st_file_attributes=0x400) if path == original else real_lstat(path))
    with pytest.raises(CheckError) as error:
        validate_backup(config.backup)
    assert error.value.code == "unsupported-media"


def test_custom_registry_supports_new_immich_version_paths(tmp_path, monkeypatch):
    monkeypatch.setenv("IMMICH_REHEARSAL_EMAIL", "example@example.test")
    monkeypatch.setenv("IMMICH_REHEARSAL_PASSWORD", "test-secret")
    digest_a = "a" * 64
    digest_b = "b" * 64
    digest_db = "c" * 64
    digest_cache = "d" * 64
    registry_file = tmp_path / "custom-registry.yaml"
    registry_file.write_text(
        f"""schema_version: 1
docs:
  typeorm: https://docs.immich.app/errors/#typeorm-upgrade
releases:
  v1.137.0:
    server_image: ghcr.io/immich-app/immich-server:v1.137.0@sha256:{digest_a}
    database_image: ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0@sha256:{digest_db}
    cache_image: docker.io/valkey/valkey:8-bookworm@sha256:{digest_cache}
    overlay: target
    asset_table: asset
  v1.140.0:
    server_image: ghcr.io/immich-app/immich-server:v1.140.0@sha256:{digest_b}
    database_image: ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0@sha256:{digest_db}
    cache_image: docker.io/valkey/valkey:8-bookworm@sha256:{digest_cache}
    overlay: target
    asset_table: asset
paths:
  - [v1.137.0, v1.140.0]
""",
        encoding="utf-8",
    )
    config_file = tmp_path / "rehearsal.yaml"
    config_file.write_text(
        """registry: custom-registry.yaml
source: v1.137.0
target: v1.140.0
paths:
  - [v1.137.0, v1.140.0]
backup:
  dump: database.dump
  media: media
auth:
  email_env: IMMICH_REHEARSAL_EMAIL
  password_env: IMMICH_REHEARSAL_PASSWORD
assets:
  - id: 9c898770-b501-4a62-88b0-1f6175fff885
    sha256: 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
""",
        encoding="utf-8",
    )
    loaded = load_config(config_file)
    assert loaded.paths == (("v1.137.0", "v1.140.0"),)
    assert loaded.registry.releases["v1.140.0"].server_image.endswith(f"@sha256:{digest_b}")

    registry_file.write_text(registry_file.read_text(encoding="utf-8").replace(f"@sha256:{digest_b}", ""), encoding="utf-8")
    with pytest.raises(ConfigError, match="sha256"):
        load_config(config_file)


def test_version_flag_matches_pyproject(capsys):
    with (Path(__file__).resolve().parents[1] / "pyproject.toml").open("rb") as handle:
        expected = tomllib.load(handle)["project"]["version"]
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"upgrade-rehearsal {expected}"
