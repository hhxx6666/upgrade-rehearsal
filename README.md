# UpgradeRehearsal

UpgradeRehearsal restores an Immich backup in isolated Docker Compose projects, rehearses version upgrades, and verifies original photos by SHA-256 through the authenticated API.

[简体中文](README.zh-CN.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE)

```sh
python -m pip install -e '.[test]'
upgrade-rehearsal demo
```

Use Python 3.11 or newer and Docker Compose v2 or v5 with a Linux x86_64 Docker daemon. The demo requires access to the image registries and runs without a model API key.

The Docker integration run on commit `a7d4336` restored a synthetic backup with two assets, a PNG and an MP4. The staged route preserved both rows through both upgrades and matched both originals at the target. The direct route stopped at migration, before the target row count and original-file checks. [Report](docs/docker-demo/report.md) · [Download JSON](docs/docker-demo/report.json?raw=1) · [GitHub Actions run](https://github.com/hhxx6666/upgrade-rehearsal/actions/runs/47303893916)

| Path | Restored asset rows | v1.131.3 | v1.132.3 | v1.137.0 | Target originals matched |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · Direct | 2 | 2 | — | Not reached | 0/2 (0 attempted) |
| B · Staged | 2 | 2 | 2 | 2 | 2/2 |

## Supported releases and images

| Stage | Immich server tag | PostgreSQL 14 image | Cache image |
| --- | --- | --- | --- |
| Source | `v1.131.3` | `tensorchord/pgvecto-rs:pg14-v0.2.0` | `redis:6.2-alpine` |
| Intermediate | `v1.132.3` | `tensorchord/pgvecto-rs:pg14-v0.2.0` | `valkey/valkey:8-bookworm` |
| Target | `v1.137.0` | `ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0` | `valkey/valkey:8-bookworm` |

The adapter pins every image by digest in the bundled release registry (`src/upgrade_rehearsal/registry.yaml`). To rehearse newer or custom Immich upgrade paths without modifying source code, supply an external YAML or JSON registry via `registry:` in `rehearsal.yaml` or `--registry path/to/registry.yaml` on `seed` and `run` (see [examples/custom-registry.yaml](examples/custom-registry.yaml), pre-populated with official pinned digests for `v1.137.0 -> v1.140.0`). Every custom image must still be pinned by `@sha256` digest. Each release entry also accepts optional declarative `media_mount` (e.g. `/data`, defaulting to `/usr/src/app/upload`) and `env` key-value overrides so future Immich Compose changes do not require editing Python source. It uses `ghcr.io/immich-app/immich-server` and the PostgreSQL and cache digests from each release asset. The network probe uses `docker.io/library/python:3.12.11-alpine3.22`. At the target transition it restarts PostgreSQL with the release image against the same rehearsal-only PostgreSQL 14 volume. It keeps the source media mount at `/usr/src/app/upload` on the bundled path, a location `v1.137.0` still supports. [v1.131.3 Compose](https://github.com/immich-app/immich/releases/download/v1.131.3/docker-compose.yml) · [v1.132.3 Compose](https://github.com/immich-app/immich/releases/download/v1.132.3/docker-compose.yml) · [v1.137.0 Compose](https://github.com/immich-app/immich/releases/download/v1.137.0/docker-compose.yml) · [v1.140.0 Compose](https://github.com/immich-app/immich/releases/download/v1.140.0/docker-compose.yml) · [v1.140.0 release notes](https://github.com/immich-app/immich/releases/tag/v1.140.0)

The adapter calls the release-specific `/api/server/ping`, `/api/server/version`, `/api/auth/login`, `/api/assets/{id}` and `/api/assets/{id}/original` endpoints. The seed command also uses `/api/auth/admin-sign-up` and multipart `/api/assets`. [v1.131.3 API](https://github.com/immich-app/immich/blob/v1.131.3/open-api/immich-openapi-specs.json) · [v1.132.3 API](https://github.com/immich-app/immich/blob/v1.132.3/open-api/immich-openapi-specs.json) · [v1.137.0 API](https://github.com/immich-app/immich/blob/v1.137.0/open-api/immich-openapi-specs.json)

Each path starts with a fresh restore of the same source backup and checks the baseline against the source release. Path A upgrades directly to `v1.137.0`. Path B verifies `v1.132.3` before trying `v1.137.0`. The demo passes when Path A produces the documented migration error and Path B reaches the target with the requested photo intact. The executor requires the exact application migration signal before attributing a failure to the missing intermediate release. [Immich TypeORM upgrade error](https://docs.immich.app/errors/#typeorm-upgrade)

## Generate and reuse a sample backup

```sh
python examples/generate_sample.py --output sample-backup
. ./sample-backup/sample.env
upgrade-rehearsal run --config sample-backup/rehearsal.yaml --report-dir rehearsal-output/from-backup
```

The generator starts the source release, creates a synthetic account, and uploads a PNG and a one-second H.264 MP4. It records both asset IDs and original-file SHA-256 hashes in `sample-backup/rehearsal.yaml`. The dump, media tree, configuration and local `sample.env` are written to a temporary sibling directory before the complete backup is published. An interrupted export can be retried at the same path. Keep `--report-dir` outside the backup directory. The example configuration selects both paths, so `run` returns `1` when Path A reproduces the migration failure. List only Path B to rehearse the staged route by itself.

## Use your own backup

Provide a trusted, quiescent logical backup from Immich `v1.131.3` running PostgreSQL 14 with pgvecto.rs 0.2.0. Use a PostgreSQL 14 `pg_dump` custom archive with one database, no owner or ACL requirements, and a `.dump` extension. Export the matching `UPLOAD_LOCATION` tree while the source application is stopped. Keep its subdirectory layout, including the `.immich` marker files. Supported backups store the requested assets inside that tree. [Immich backup and restore](https://docs.immich.app/administration/backup-and-restore/)

```sh
docker compose stop immich-server
docker compose exec -T database pg_dump --username=postgres --dbname=immich \
  --format=custom --no-owner --no-acl > database.dump
```

This version accepts the `PGDMP` custom archive and a regular media directory tree. Plain SQL, compressed SQL, physical data directories, media archives, external library mounts and links within the media tree are outside its supported input format. The tool restores with `pg_restore --single-transaction --exit-on-error --no-owner --no-acl` before starting Immich. [PostgreSQL 14 pg_dump](https://www.postgresql.org/docs/14/app-pgdump.html) · [PostgreSQL 14 pg_restore](https://www.postgresql.org/docs/14/app-pgrestore.html)

Copy [the sample YAML](examples/rehearsal.yaml), set the dump and media paths, replace the sample UUID and SHA-256, and set the two credential environment variables for an account in the restored backup with access to the selected assets. Relative paths are resolved from the configuration file. Select either or both supported paths. The optional `timeouts` mapping controls image pulls, restore and media operations, migration, startup and readiness, API requests, and cleanup in seconds.

```sh
upgrade-rehearsal run --config rehearsal.yaml
```

| Exit code | `run` result | Meaning |
| --- | --- | --- |
| `0` | `passed` | All configured paths passed the baseline and upgrade checks, including cleanup. |
| `1` | `check failed` | At least one path with a verified baseline produced a conclusive upgrade failure. See the individual path verdicts when results differ. |
| `2` | `inconclusive` | The run lacked enough evidence for a verdict, such as an invalid input, unavailable Docker, restore error, timeout or unverified cleanup. |
| `130` | Interrupted | Cleanup runs before the report is written. |

## Reports and optional GPT analysis

The CLI writes `report.md` and `report.json` to `rehearsal-output` by default. Reports record the version path, check timings, first failed check, evidence IDs, final original-file checks and verified scope. Each path has an independent temporary directory, internal Compose network, PostgreSQL volume and media volume. The source backup is read from the host and streamed into the rehearsal project. There are no published ports. HTTP checks run from the probe container. The executor uses the project's Compose identity and labels to verify container, volume and network cleanup after completion or a handled interruption. The Docker daemon may cache pulled images.

Evidence is derived from allowlisted application log messages, API outcomes and command statuses. Reports use asset labels such as `asset-1` and omit dump contents, source paths, raw logs, photo bytes, UUIDs, hashes and credentials. To enable GPT analysis, add `--gpt-model MODEL` and set `OPENAI_API_KEY` (and optionally `OPENAI_BASE_URL`, defaulting to `https://api.openai.com/v1`, for a gateway or OpenAI-compatible Responses API endpoint). The model receives the same sanitized evidence, stage results, the official documentation index and the untried configured paths. Its structured response cites evidence and can prioritize a permitted remaining path. Each path reuses the original backup with a new project. Executor checks determine verdicts. Built-in analysis runs without the GPT service.

The rehearsal covers application bootstrap and migration, API readiness and version, authentication, asset metadata, and original-file integrity for the configured assets. It does not exercise production traffic, external libraries, background jobs, machine learning, mobile clients or a rollback. Stop signals permit cleanup while abrupt process or daemon termination may require manual cleanup of the temporary project.

Original-file coverage reports requested, attempted and matched SHA-256 checks for each path and version. Matched share is the number of matching originals divided by the number configured for that version. It measures coverage of the configured selection.

For a supplied backup, preflight opens each regular media file and checks the dump signature. Before each restore, the pinned source image's `pg_restore --list` checks that the archive table of contents can be read and includes the Immich asset table data. The transactional restore still validates the data payload. The report records the restored database asset row count and compares it with the row count after each version starts. A changed count fails the path. Row counts cover the entire asset table, while API reads and original-file hash checks cover only the configured assets.

## Rehearse a newer Immich path (`v1.137.0 -> v1.140.0`)

[examples/custom-registry.yaml](examples/custom-registry.yaml) pins official digests for `v1.137.0` and `v1.140.0` with `media_mount: /data`. On any Linux x86_64 Docker host (or via the GitHub Actions manual `workflow_dispatch` Docker job with `docker_test: custom_registry`):

```sh
upgrade-rehearsal seed --registry examples/custom-registry.yaml --output sample-v137 --report-dir rehearsal-output/seed-v137
. ./sample-v137/sample.env
upgrade-rehearsal run --registry examples/custom-registry.yaml --config sample-v137/rehearsal.yaml --report-dir rehearsal-output/v137-to-v140
```

## Test

```sh
python -m pytest -q -m 'not docker'
python -m pytest -q -m docker
```

GitHub Actions runs `ruff` static checks and the Docker-free tests on Python 3.11, 3.12 and 3.13 by default, and builds & verifies the release wheel artifact. Manual `workflow_dispatch` runs the real-container Docker integration suite (`test_real_demo` for `v1.131.3 -> v1.137.0` and `test_real_custom_registry_v1_137_to_v1_140` for `v1.137.0 -> v1.140.0`) on Linux x86_64 and uploads the sanitized reports.

## Publishing to PyPI

`.github/workflows/publish.yml` is triggered manually (`workflow_dispatch`) so publishing to PyPI always requires explicit confirmation. Before running it for the first time:

1. Verify that the package name `upgrade-rehearsal` is available or owned by your PyPI account.
2. Create a GitHub Actions Environment named `pypi` in repository settings.
3. Register `.github/workflows/publish.yml` as a PyPI Trusted Publisher bound to this repository and the `pypi` environment.

After publishing to PyPI, the CLI can also be invoked without cloning:

```sh
uvx --from upgrade-rehearsal upgrade-rehearsal demo
```

## Running without cloning

Today the package is not on PyPI, so use the wheel attached to the release — that is the artifact CI verifies:

```sh
uvx --from https://github.com/hhxx6666/upgrade-rehearsal/releases/download/v0.4.0/upgrade_rehearsal-0.4.0-py3-none-any.whl upgrade-rehearsal --version
```

Swap `--version` for `demo` or `seed` once you have a Docker host; the Docker rehearsal needs image pulls and a daemon. After a PyPI release exists, `uvx --from upgrade-rehearsal upgrade-rehearsal --version` becomes valid as well.
