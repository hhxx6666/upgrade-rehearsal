# Changelog

## 0.2.0

- Preflight a supplied backup under a deadline: walk the media tree, open every regular file, and check the dump signature before restoring anything.
- Record the restored asset row count and compare it after each version starts; a changed count fails that path. Row counts cover the whole asset table, while API reads and hash checks cover only the configured assets.
- Rehearse two asset types, a PNG and an MP4, and stage the sample backups before publishing them. An injected media export failure keeps the previous artefacts and leaves the path retryable.
- Archive a verified Docker integration report with per-version coverage in [docs/docker-demo](docs/docker-demo/report.md).

Python 3.11 or newer is required, with Docker Compose v2 or v5 on a Linux x86_64 daemon for the rehearsal itself.
