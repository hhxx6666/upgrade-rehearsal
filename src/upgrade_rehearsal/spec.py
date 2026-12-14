import json
import os
import re
from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path, PurePosixPath
from uuid import UUID

import yaml

IMAGE_REF_RE = re.compile(r"^[A-Za-z0-9._/-]+(?::[A-Za-z0-9._-]+)?@sha256:[0-9a-f]{64}$")
VERSION_RE = re.compile(r"^v[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?$")
OVERLAYS = frozenset({"legacy", "target"})
ASSET_TABLE_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
DEFAULT_MEDIA_MOUNT = "/usr/src/app/upload"
MEDIA_MOUNT_RE = re.compile(r"^/[A-Za-z0-9._/-]+$")
ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
RESERVED_ENV_KEYS = frozenset({"DB_PASSWORD", "POSTGRES_PASSWORD"})


class ConfigError(ValueError):
    """A safe configuration diagnostic without user-supplied values."""


class ConfigLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in seen:
                raise ConfigError("YAML mappings require distinct string keys")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


@dataclass(frozen=True)
class ReleaseSpec:
    version: str
    server_image: str
    database_image: str
    cache_image: str
    overlay: str = "target"
    asset_table: str = "asset"
    media_mount: str | None = None
    env: tuple[tuple[str, str], ...] = ()

    @property
    def effective_media_mount(self) -> str:
        return self.media_mount or DEFAULT_MEDIA_MOUNT

    @property
    def env_dict(self) -> dict[str, str]:
        return dict(self.env)


@dataclass(frozen=True)
class ReleaseRegistry:
    releases: dict[str, ReleaseSpec]
    paths: tuple[tuple[str, ...], ...]
    docs: dict[str, str]
    invalid_upgrade_path_signals: tuple[str, ...]

    def supported_for(self, source: str, target: str) -> tuple[tuple[str, ...], ...]:
        return tuple(path for path in self.paths if path[0] == source and path[-1] == target)


def mapping(value, allowed, required):
    if not isinstance(value, dict) or not required <= value.keys() <= allowed:
        raise ConfigError("Configuration fields do not match the documented schema")
    return value


def _validate_image_ref(value) -> str:
    if not isinstance(value, str) or not IMAGE_REF_RE.fullmatch(value):
        raise ConfigError("Registry images must be pinned by @sha256 digest")
    return value


def _validate_media_mount(value) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not MEDIA_MOUNT_RE.fullmatch(value):
        raise ConfigError("Registry media_mount must be a safe absolute container path like /data")
    normalized = value.rstrip("/")
    if not normalized or ".." in PurePosixPath(normalized).parts:
        raise ConfigError("Registry media_mount must be a safe absolute container path like /data")
    return normalized


def _validate_env(value) -> tuple[tuple[str, str], ...]:
    if value is None:
        return ()
    if not isinstance(value, dict):
        raise ConfigError("Registry env must map environment variable names to single-line strings")
    items: list[tuple[str, str]] = []
    for key, val in value.items():
        if (not isinstance(key, str) or not ENV_KEY_RE.fullmatch(key)
                or key in RESERVED_ENV_KEYS or key.startswith("UR_")):
            raise ConfigError("Registry env contains an invalid or reserved environment variable name")
        if not isinstance(val, str) or any(ch in val for ch in ("\x00", "\r", "\n")):
            raise ConfigError("Registry env must map environment variable names to single-line strings")
        items.append((key, val))
    return tuple(items)


def parse_registry(data) -> ReleaseRegistry:
    required = {"schema_version", "releases", "paths"}
    root = mapping(data, required | {"docs", "migration_signals"}, required)
    if root["schema_version"] != 1:
        raise ConfigError("Unsupported release registry schema_version")
    raw_releases = root["releases"]
    if not isinstance(raw_releases, dict) or len(raw_releases) < 2:
        raise ConfigError("Registry must declare at least two releases")
    releases: dict[str, ReleaseSpec] = {}
    release_required = {"server_image", "database_image", "cache_image"}
    release_allowed = release_required | {"overlay", "asset_table", "media_mount", "env"}
    for version, entry in raw_releases.items():
        if not isinstance(version, str) or not VERSION_RE.fullmatch(version):
            raise ConfigError("Registry release keys must be semantic version tags like v1.137.0")
        record = mapping(entry, release_allowed, release_required)
        overlay = record.get("overlay", "target")
        if overlay not in OVERLAYS:
            raise ConfigError("Registry release overlay must be 'legacy' or 'target'")
        asset_table = record.get("asset_table", "asset")
        if not isinstance(asset_table, str) or not ASSET_TABLE_RE.fullmatch(asset_table):
            raise ConfigError("Registry asset_table must be a simple lowercase SQL identifier")
        releases[version] = ReleaseSpec(
            version=version,
            server_image=_validate_image_ref(record["server_image"]),
            database_image=_validate_image_ref(record["database_image"]),
            cache_image=_validate_image_ref(record["cache_image"]),
            overlay=overlay,
            asset_table=asset_table,
            media_mount=_validate_media_mount(record.get("media_mount")),
            env=_validate_env(record.get("env")),
        )
    raw_paths = root["paths"]
    if not isinstance(raw_paths, list) or not raw_paths:
        raise ConfigError("Registry paths must be a non-empty list")
    paths: list[tuple[str, ...]] = []
    for raw_path in raw_paths:
        if (not isinstance(raw_path, list) or len(raw_path) < 2
                or any(not isinstance(ver, str) or ver not in releases for ver in raw_path)
                or len(set(raw_path)) != len(raw_path)):
            raise ConfigError("Each registry path must list at least two distinct declared releases")
        candidate = tuple(raw_path)
        if candidate in paths:
            raise ConfigError("Registry contains duplicate upgrade paths")
        paths.append(candidate)
    raw_docs = root.get("docs", {})
    if not isinstance(raw_docs, dict) or any(
        not isinstance(k, str) or not isinstance(v, str) or not v.startswith(("http://", "https://"))
        for k, v in raw_docs.items()
    ):
        raise ConfigError("Registry docs must map string keys to http/https URLs")
    raw_signals = root.get("migration_signals", {})
    if raw_signals:
        signals_map = mapping(raw_signals, {"invalid_upgrade_path"}, set())
        invalid_list = signals_map.get("invalid_upgrade_path", [])
    else:
        invalid_list = []
    if not isinstance(invalid_list, list) or any(not isinstance(s, str) or not s.strip() for s in invalid_list):
        raise ConfigError("Registry migration_signals.invalid_upgrade_path must be a list of strings")
    return ReleaseRegistry(
        releases=releases,
        paths=tuple(paths),
        docs=dict(raw_docs),
        invalid_upgrade_path_signals=tuple(s.strip() for s in invalid_list),
    )


def load_registry(path: Path | None = None) -> ReleaseRegistry:
    try:
        if path is None:
            raw_text = files(__package__).joinpath("registry.yaml").read_text(encoding="utf-8")
            data = yaml.load(raw_text, Loader=ConfigLoader)
        else:
            raw_text = path.read_text(encoding="utf-8")
            if path.suffix.lower() == ".json":
                data = json.loads(raw_text)
            else:
                data = yaml.load(raw_text, Loader=ConfigLoader)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ConfigError("Unable to read a valid release registry YAML or JSON file") from exc
    return parse_registry(data)


DEFAULT_REGISTRY = load_registry()

SOURCE = "v1.131.3"
BRIDGE = "v1.132.3"
TARGET = "v1.137.0"
DIRECT = (SOURCE, TARGET)
STAGED = (SOURCE, BRIDGE, TARGET)
SUPPORTED_PATHS = DEFAULT_REGISTRY.paths
DOCS = DEFAULT_REGISTRY.docs

PG_VECTORS = DEFAULT_REGISTRY.releases[SOURCE].database_image
PG_VECTORCHORD = DEFAULT_REGISTRY.releases[TARGET].database_image
REDIS = DEFAULT_REGISTRY.releases[SOURCE].cache_image
VALKEY = DEFAULT_REGISTRY.releases[BRIDGE].cache_image
TARGET_VALKEY = DEFAULT_REGISTRY.releases[TARGET].cache_image


@dataclass(frozen=True)
class Timeouts:
    pull: int = 600
    restore: int = 300
    migration: int = 300
    startup: int = 120
    api: int = 60
    cleanup: int = 60


@dataclass(frozen=True)
class Login:
    email: str = field(repr=False)
    password: str = field(repr=False)


@dataclass(frozen=True)
class Asset:
    id: str = field(repr=False)
    sha256: str = field(repr=False)


@dataclass(frozen=True)
class Backup:
    dump: Path = field(repr=False)
    media: Path = field(repr=False)
    login: Login
    assets: tuple[Asset, ...]


@dataclass(frozen=True)
class Config:
    backup: Backup
    paths: tuple[tuple[str, ...], ...]
    timeouts: Timeouts = Timeouts()
    registry: ReleaseRegistry = DEFAULT_REGISTRY


def parse_asset(value) -> Asset:
    fields_set = {"id", "sha256"}
    record = mapping(value, fields_set, fields_set)
    try:
        identifier = UUID(record["id"])
    except (ValueError, AttributeError, TypeError) as exc:
        raise ConfigError("Asset IDs must be UUID strings") from exc
    digest = record["sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ConfigError("Each asset requires a 64-digit SHA-256")
    return Asset(str(identifier), digest.lower())


def parse_paths(source, target, raw, *, registry: ReleaseRegistry = DEFAULT_REGISTRY) -> tuple[tuple[str, ...], ...]:
    if not isinstance(source, str) or not isinstance(target, str):
        raise ConfigError("Unsupported source and target combination")
    allowed = registry.supported_for(source, target)
    if not allowed:
        raise ConfigError("Unsupported source and target combination")
    if not isinstance(raw, list) or not raw:
        raise ConfigError("paths must list one or more supported upgrade paths")
    paths = []
    for path in raw:
        if not isinstance(path, list) or tuple(path) not in allowed or tuple(path) in paths:
            raise ConfigError("Unsupported or duplicate upgrade path")
        paths.append(tuple(path))
    return tuple(paths)


def credential(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        raise ConfigError("Credentials must reference environment variable names")
    value = os.environ.get(name)
    if not value:
        raise ConfigError("An Immich login environment variable is missing or empty")
    return value


def load_config(path: Path, *, registry_path: Path | None = None) -> Config:
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=ConfigLoader)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ConfigError("Unable to read a valid rehearsal YAML configuration") from exc
    required = {"source", "target", "paths", "backup", "auth", "assets"}
    data = mapping(data, required | {"timeouts", "registry"}, required)
    parent = path.absolute().parent
    resolved_registry_path = registry_path
    if resolved_registry_path is None and "registry" in data:
        raw_reg = data["registry"]
        if not isinstance(raw_reg, str) or not raw_reg.strip() or "\x00" in raw_reg:
            raise ConfigError("Expected a valid registry path string")
        resolved_registry_path = parent / raw_reg
    registry = load_registry(resolved_registry_path) if resolved_registry_path is not None else DEFAULT_REGISTRY
    paths = parse_paths(data["source"], data["target"], data["paths"], registry=registry)
    auth_fields = {"email_env", "password_env"}
    auth = mapping(data["auth"], auth_fields, auth_fields)
    backups = {"dump", "media"}
    files_map = mapping(data["backup"], backups, backups)
    if any(not isinstance(value, str) or not value.strip() or "\x00" in value for value in files_map.values()):
        raise ConfigError("Expected dump and media paths")
    if not isinstance(data["assets"], list) or not data["assets"]:
        raise ConfigError("Specify at least one asset to verify")
    assets = tuple(map(parse_asset, data["assets"]))
    if len({asset.id for asset in assets}) != len(assets):
        raise ConfigError("Asset IDs must be unique")
    timeouts = mapping(data.get("timeouts", {}), Timeouts.__dataclass_fields__.keys(), set())
    if any(type(value) is not int or value <= 0 or value > 3600 for value in timeouts.values()):
        raise ConfigError("Timeouts must be whole seconds between 1 and 3600")
    login = Login(credential(auth["email_env"]), credential(auth["password_env"]))
    backup = Backup(parent / files_map["dump"], parent / files_map["media"], login, assets)
    return Config(backup, paths, Timeouts(**timeouts), registry=registry)
