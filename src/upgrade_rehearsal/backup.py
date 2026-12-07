import os
from pathlib import Path
import re
import stat
import tarfile
from tempfile import TemporaryFile
from time import monotonic

from .docker import remaining
from .evidence import CheckError
from .spec import DEFAULT_REGISTRY


ASSET_TABLES = {
    version: release.asset_table for version, release in DEFAULT_REGISTRY.releases.items()
}


def regular_kind(path: Path):
    info = path.lstat()
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return None
    if stat.S_ISDIR(info.st_mode):
        return "directory"
    if stat.S_ISREG(info.st_mode):
        return "file"
    return None


def media_entries(root, deadline, timeout_code):
    pending = [root]
    while pending:
        path = pending.pop()
        if not remaining(deadline):
            raise CheckError(timeout_code, "Walking the backup media tree exceeded its deadline.")
        kind = regular_kind(path)
        if kind is None or (path == root and kind != "directory"):
            raise CheckError("unsupported-media", "The media tree must contain only regular directories and files.")
        if kind == "directory":
            pending.extend(sorted(path.iterdir(), reverse=True))
        yield path, kind


def validate_backup(backup, timeout=300):
    deadline = monotonic() + timeout
    try:
        if backup.dump.suffix.lower() != ".dump" or regular_kind(backup.dump) != "file":
            raise CheckError("unsupported-dump", "A regular PostgreSQL custom-format .dump file is required.")
        with backup.dump.open("rb") as stream:
            if stream.read(5) != b"PGDMP":
                raise CheckError("unsupported-dump", "The supplied dump lacks the PostgreSQL custom archive signature.")
        files = 0
        for path, kind in media_entries(backup.media, deadline, "backup-preflight-timeout"):
            if kind == "file":
                with path.open("rb") as stream:
                    stream.read(1)
                files += 1
    except OSError as exc:
        raise CheckError("backup-unreadable", "The supplied backup could not be read.") from exc
    return "backup-format", f"The dump has the PostgreSQL custom archive signature. Opened {files} regular media files."


class TimedReader:
    def __init__(self, stream, deadline):
        self.stream = stream
        self.deadline = deadline

    def read(self, size):
        if not remaining(self.deadline):
            raise CheckError("media-copy-timeout", "Copying media exceeded its deadline.")
        return self.stream.read(size)


def copy_media(project, root):
    deadline = monotonic() + project.timeouts.restore
    try:
        with TemporaryFile(dir=project.work) as stream:
            with tarfile.open(fileobj=stream, mode="w") as archive:
                for path, kind in media_entries(root, deadline, "media-copy-timeout"):
                    name = path.relative_to(root).as_posix()
                    if kind == "directory":
                        member = tarfile.TarInfo(name)
                        member.type, member.mode = tarfile.DIRTYPE, 0o755
                        archive.addfile(member)
                    else:
                        with path.open("rb") as source:
                            member = tarfile.TarInfo(name)
                            member.size = os.fstat(source.fileno()).st_size
                            member.mode = 0o644
                            archive.addfile(member, TimedReader(source, deadline))
            stream.seek(0)
            result = project.compose("exec", "-T", "probe", "tar", "-xf", "-", "-C", "/media",
                                     timeout=remaining(deadline), stdin=stream)
    except OSError as exc:
        raise CheckError("media-copy-failed", "The backup media tree could not be copied.") from exc
    except CheckError as exc:
        if exc.code != "command-timeout":
            raise
        raise CheckError("media-copy-timeout", "Copying media exceeded its deadline.") from exc
    if result.code:
        raise CheckError("media-copy-failed", "The probe could not extract media into the project volume.")
    return "media-copied", "The source media was read into a separate project volume."


def inspect_database_archive(project, dump, *, source_version=None):
    registry = getattr(project, "registry", DEFAULT_REGISTRY)
    version = source_version or getattr(project, "source_version", None) or getattr(project, "version", None)
    table = registry.releases[version].asset_table if version in registry.releases else "assets"
    try:
        with dump.open("rb") as stream:
            result = project.compose("exec", "-T", "database", "pg_restore", "--list", "--format=custom",
                                     timeout=project.timeouts.restore, stdin=stream)
    except OSError as exc:
        raise CheckError("backup-unreadable", "The database archive could not be opened for inspection.") from exc
    except CheckError as exc:
        if exc.code != "command-timeout":
            raise
        raise CheckError("archive-preflight-timeout", "Reading the archive table of contents timed out.") from exc
    pattern = rf"^\s*\d+;\s+\d+\s+\d+\s+TABLE DATA public {re.escape(table)}(?:\s|$)".encode("ascii")
    if result.code or not re.search(pattern, result.stdout, re.MULTILINE):
        raise CheckError("archive-incompatible", f"The source pg_restore could not list a public.{table} data entry.")
    return "archive-readable", "The source pg_restore listed the archive and found the expected asset data entry."


def asset_row_count(project, version):
    registry = getattr(project, "registry", DEFAULT_REGISTRY)
    table = registry.releases[version].asset_table if version in registry.releases else ASSET_TABLES[version]
    try:
        result = project.compose("exec", "-T", "database", "psql", "--no-psqlrc", "--quiet",
                                 "--tuples-only", "--no-align", "--set=ON_ERROR_STOP=1",
                                 "--username=postgres", "--dbname=immich",
                                 "--command", f"SELECT count(*) FROM public.{table}",
                                 timeout=project.timeouts.api)
    except CheckError as exc:
        if exc.code != "command-timeout":
            raise
        raise CheckError("asset-count-timeout", "Reading the database asset row count timed out.") from exc
    count = result.stdout.strip()
    if result.code or not re.fullmatch(rb"[0-9]{1,19}", count):
        raise CheckError("asset-count-unavailable", "The version-specific asset table did not return a row count.")
    return int(count)


def restore_database(project, dump):
    try:
        with dump.open("rb") as stream:
            result = project.compose("exec", "-T", "database", "pg_restore", "--username=postgres", "--dbname=immich",
                                     "--single-transaction", "--exit-on-error", "--no-owner", "--no-acl",
                                     timeout=project.timeouts.restore, stdin=stream)
    except OSError as exc:
        raise CheckError("restore-failed", "The database archive could not be opened for restoration.") from exc
    except CheckError as exc:
        if exc.code != "command-timeout":
            raise
        raise CheckError("restore-timeout", "The PostgreSQL restore exceeded its deadline.") from exc
    if result.code:
        raise CheckError("restore-failed", "pg_restore exited unsuccessfully. Restore output was withheld.")
    return "database-restored", "pg_restore committed the archive into the fresh database."
