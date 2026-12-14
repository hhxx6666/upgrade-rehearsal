# UpgradeRehearsal

Mode **run** · Result **passed**

- **Path A** · First failed check none · Final originals asset-1 passed, asset-2 passed

## Setup

| Version | Check | Asset | Result | Seconds | Evidence |
| --- | --- | --- | --- | ---: | --- |
| — | configuration | — | passed | 0.004 | E001 |
| — | validate backup | — | passed | 0.001 | E002 |
| — | Docker preflight | — | passed | 0.090 | E003 |

## Path A — v1.137.0 → v1.140.0 — passed

| Version | Check | Asset | Result | Seconds | Evidence |
| --- | --- | --- | --- | ---: | --- |
| v1.137.0 | image pull | — | passed | 0.259 | E004 |
| v1.137.0 | dependencies | — | passed | 1.987 | E005 |
| v1.137.0 | archive preflight | — | passed | 0.126 | E006 |
| v1.137.0 | restore database | — | passed | 0.384 | E007 |
| v1.137.0 | restored asset rows | — | passed | 0.128 | E008 |
| v1.137.0 | copy media | — | passed | 0.098 | E009 |
| v1.137.0 | container start | — | passed | 0.351 | E010 |
| v1.137.0 | migration | — | passed | 4.862 | E011 |
| v1.137.0 | API readiness | — | passed | 0.720 | E012 |
| v1.137.0 | database asset rows | — | passed | 0.124 | E013 |
| v1.137.0 | authentication | — | passed | 0.278 | E014 |
| v1.137.0 | read asset | asset-1 | passed | 0.192 | E015 |
| v1.137.0 | original SHA-256 | asset-1 | passed | 0.186 | E016 |
| v1.137.0 | read asset | asset-2 | passed | 0.187 | E017 |
| v1.137.0 | original SHA-256 | asset-2 | passed | 0.187 | E018 |
| v1.140.0 | image pull | — | passed | 18.945 | E019 |
| v1.140.0 | dependencies | — | passed | 2.072 | E020 |
| v1.140.0 | container start | — | passed | 0.387 | E021 |
| v1.140.0 | migration | — | passed | 4.832 | E022 |
| v1.140.0 | API readiness | — | passed | 0.394 | E023 |
| v1.140.0 | database asset rows | — | passed | 0.145 | E024 |
| v1.140.0 | authentication | — | passed | 0.288 | E025 |
| v1.140.0 | read asset | asset-1 | passed | 0.217 | E026 |
| v1.140.0 | original SHA-256 | asset-1 | passed | 0.208 | E027 |
| v1.140.0 | read asset | asset-2 | passed | 0.203 | E028 |
| v1.140.0 | original SHA-256 | asset-2 | passed | 0.196 | E029 |
| — | cleanup | — | passed | 10.364 | E030 |

## Database asset rows

Counts come from the entire database asset table. Originals are checked separately below.

| Path | Restored | Version | Observed | Net change |
| --- | ---: | --- | ---: | ---: |
| Path A | 2 | v1.137.0 | 2 | 0 |
| Path A | 2 | v1.140.0 | 2 | 0 |

## Original-file coverage

The denominator is the number of configured assets for each version.

| Path | Version | Requested | SHA-256 attempted | SHA-256 matched | Matched share |
| --- | --- | ---: | ---: | ---: | ---: |
| Path A | v1.137.0 | 2 | 2 | 2 | 100.0% |
| Path A | v1.140.0 | 2 | 2 | 2 | 100.0% |

## Evidence

- **E001** `configuration-valid` — The configuration lists only supported upgrade paths and valid asset selectors.
- **E002** `backup-format` — The dump has the PostgreSQL custom archive signature. Opened 8 regular media files.
- **E003** `docker-ready` — A supported Docker Compose plugin and a Linux x86_64 daemon responded.
- **E004** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E005** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E006** `archive-readable` — The source pg_restore listed the archive and found the expected asset data entry.
- **E007** `database-restored` — pg_restore committed the archive into the fresh database.
- **E008** `asset-count-baseline` — The restored database contains 2 asset rows.
- **E009** `media-copied` — The source media was read into a separate project volume.
- **E010** `container-started` — Compose started the requested Immich container.
- **E011** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E012** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E013** `asset-count-matched` — Database asset row count matched the restore baseline (2).
- **E014** `authenticated` — Immich login returned an access token inside the project network.
- **E015** `asset-read` — The authenticated API returned the requested asset.
- **E016** `sha256-match` — The streamed original matched the expected SHA-256.
- **E017** `asset-read` — The authenticated API returned the requested asset.
- **E018** `sha256-match` — The streamed original matched the expected SHA-256.
- **E019** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E020** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E021** `container-started` — Compose started the requested Immich container.
- **E022** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E023** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E024** `asset-count-matched` — Database asset row count matched the restore baseline (2).
- **E025** `authenticated` — Immich login returned an access token inside the project network.
- **E026** `asset-read` — The authenticated API returned the requested asset.
- **E027** `sha256-match` — The streamed original matched the expected SHA-256.
- **E028** `asset-read` — The authenticated API returned the requested asset.
- **E029** `sha256-match` — The streamed original matched the expected SHA-256.
- **E030** `cleanup-verified` — No containers, networks or volumes with both project labels remain.

## Scope

Passed rows identify the operations actually verified. Asset checks cover the requested assets and versions. Machine learning, external libraries, background jobs and production traffic are outside scope.
