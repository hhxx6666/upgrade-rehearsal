# UpgradeRehearsal

Mode **demo** · Result **passed**

- **Path A** · First failed check migration (E029) · Final originals not run
- **Path B** · First failed check none · Final originals asset-1 passed

## Setup

| Version | Check | Asset | Result | Seconds | Evidence |
| --- | --- | --- | --- | ---: | --- |
| — | Docker preflight | — | passed | 0.210 | E001 |
| v1.131.3 | image pull | — | passed | 23.344 | E002 |
| v1.131.3 | dependencies | — | passed | 11.236 | E003 |
| v1.131.3 | container start | — | passed | 0.299 | E004 |
| v1.131.3 | migration | — | passed | 4.679 | E005 |
| v1.131.3 | API readiness | — | passed | 0.578 | E006 |
| v1.131.3 | create synthetic account | — | passed | 0.438 | E007 |
| v1.131.3 | upload synthetic PNG | asset-1 | passed | 0.173 | E008 |
| v1.131.3 | read asset | asset-1 | passed | 0.157 | E009 |
| v1.131.3 | original SHA-256 | asset-1 | passed | 0.155 | E010 |
| v1.131.3 | export synthetic backup | — | passed | 0.462 | E011 |
| — | cleanup | — | passed | 10.363 | E012 |

## Path A — v1.131.3 → v1.137.0 — check failed

| Version | Check | Asset | Result | Seconds | Evidence |
| --- | --- | --- | --- | ---: | --- |
| v1.131.3 | image pull | — | passed | 0.204 | E013 |
| v1.131.3 | dependencies | — | passed | 1.797 | E014 |
| v1.131.3 | archive preflight | — | passed | 0.098 | E015 |
| v1.131.3 | restore database | — | passed | 0.239 | E016 |
| v1.131.3 | restored asset rows | — | passed | 0.103 | E017 |
| v1.131.3 | copy media | — | passed | 0.082 | E018 |
| v1.131.3 | container start | — | passed | 0.321 | E019 |
| v1.131.3 | migration | — | passed | 3.515 | E020 |
| v1.131.3 | API readiness | — | passed | 0.588 | E021 |
| v1.131.3 | database asset rows | — | passed | 0.103 | E022 |
| v1.131.3 | authentication | — | passed | 0.228 | E023 |
| v1.131.3 | read asset | asset-1 | passed | 0.158 | E024 |
| v1.131.3 | original SHA-256 | asset-1 | passed | 0.155 | E025 |
| v1.137.0 | image pull | — | passed | 22.325 | E026 |
| v1.137.0 | dependencies | — | passed | 8.550 | E027 |
| v1.137.0 | container start | — | passed | 0.340 | E028 |
| v1.137.0 | migration | — | check failed | 3.601 | E029 |
| — | cleanup | — | passed | 10.370 | E030 |

## Path B — v1.131.3 → v1.132.3 → v1.137.0 — passed

| Version | Check | Asset | Result | Seconds | Evidence |
| --- | --- | --- | --- | ---: | --- |
| v1.131.3 | image pull | — | passed | 0.198 | E031 |
| v1.131.3 | dependencies | — | passed | 2.998 | E032 |
| v1.131.3 | archive preflight | — | passed | 0.106 | E033 |
| v1.131.3 | restore database | — | passed | 0.268 | E034 |
| v1.131.3 | restored asset rows | — | passed | 0.103 | E035 |
| v1.131.3 | copy media | — | passed | 0.081 | E036 |
| v1.131.3 | container start | — | passed | 0.301 | E037 |
| v1.131.3 | migration | — | passed | 3.512 | E038 |
| v1.131.3 | API readiness | — | passed | 0.577 | E039 |
| v1.131.3 | database asset rows | — | passed | 0.103 | E040 |
| v1.131.3 | authentication | — | passed | 0.233 | E041 |
| v1.131.3 | read asset | asset-1 | passed | 0.161 | E042 |
| v1.131.3 | original SHA-256 | asset-1 | passed | 0.156 | E043 |
| v1.132.3 | image pull | — | passed | 24.034 | E044 |
| v1.132.3 | dependencies | — | passed | 6.920 | E045 |
| v1.132.3 | container start | — | passed | 0.317 | E046 |
| v1.132.3 | migration | — | passed | 3.512 | E047 |
| v1.132.3 | API readiness | — | passed | 0.310 | E048 |
| v1.132.3 | database asset rows | — | passed | 0.106 | E049 |
| v1.132.3 | authentication | — | passed | 0.224 | E050 |
| v1.132.3 | read asset | asset-1 | passed | 0.158 | E051 |
| v1.132.3 | original SHA-256 | asset-1 | passed | 0.156 | E052 |
| v1.137.0 | image pull | — | passed | 0.188 | E053 |
| v1.137.0 | dependencies | — | passed | 0.900 | E054 |
| v1.137.0 | container start | — | passed | 0.316 | E055 |
| v1.137.0 | migration | — | passed | 3.549 | E056 |
| v1.137.0 | API readiness | — | passed | 0.314 | E057 |
| v1.137.0 | database asset rows | — | passed | 0.105 | E058 |
| v1.137.0 | authentication | — | passed | 0.229 | E059 |
| v1.137.0 | read asset | asset-1 | passed | 0.160 | E060 |
| v1.137.0 | original SHA-256 | asset-1 | passed | 0.161 | E061 |
| — | cleanup | — | passed | 10.404 | E062 |

## Database asset rows

Counts come from the entire database asset table. Originals are checked separately below.

| Path | Restored | Version | Observed | Net change |
| --- | ---: | --- | ---: | ---: |
| Path A | 1 | v1.131.3 | 1 | 0 |
| Path A | 1 | v1.137.0 | — | — |
| Path B | 1 | v1.131.3 | 1 | 0 |
| Path B | 1 | v1.132.3 | 1 | 0 |
| Path B | 1 | v1.137.0 | 1 | 0 |

## Original-file coverage

The denominator is the number of configured assets for each version.

| Path | Version | Requested | SHA-256 attempted | SHA-256 matched | Matched share |
| --- | --- | ---: | ---: | ---: | ---: |
| Path A | v1.131.3 | 1 | 1 | 1 | 100.0% |
| Path A | v1.137.0 | 1 | 0 | 0 | 0.0% |
| Path B | v1.131.3 | 1 | 1 | 1 | 100.0% |
| Path B | v1.132.3 | 1 | 1 | 1 | 100.0% |
| Path B | v1.137.0 | 1 | 1 | 1 | 100.0% |

## Evidence

- **E001** `docker-ready` — A supported Docker Compose plugin and a Linux x86_64 daemon responded.
- **E002** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E003** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E004** `container-started` — Compose started the requested Immich container.
- **E005** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E006** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E007** `authenticated` — Immich login returned an access token inside the project network.
- **E008** `sample-uploaded` — Immich returned a new asset ID for the generated PNG.
- **E009** `asset-read` — The authenticated API returned the requested asset.
- **E010** `sha256-match` — The streamed original matched the expected SHA-256.
- **E011** `sample-exported` — The custom-format database dump and media tree were exported from the stopped instance.
- **E012** `cleanup-verified` — No containers, networks or volumes with both project labels remain.
- **E013** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E014** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E015** `archive-readable` — The source pg_restore listed the archive and found the expected asset data entry.
- **E016** `database-restored` — pg_restore committed the archive into the fresh database.
- **E017** `asset-count-baseline` — The restored database contains 1 asset rows.
- **E018** `media-copied` — The source media was read into a separate project volume.
- **E019** `container-started` — Compose started the requested Immich container.
- **E020** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E021** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E022** `asset-count-matched` — Database asset row count matched the restore baseline (1).
- **E023** `authenticated` — Immich login returned an access token inside the project network.
- **E024** `asset-read` — The authenticated API returned the requested asset.
- **E025** `sha256-match` — The streamed original matched the expected SHA-256.
- **E026** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E027** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E028** `container-started` — Compose started the requested Immich container.
- **E029** `invalid-upgrade-path` — Migrations failed: Error: Invalid upgrade path
- **E030** `cleanup-verified` — No containers, networks or volumes with both project labels remain.
- **E031** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E032** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E033** `archive-readable` — The source pg_restore listed the archive and found the expected asset data entry.
- **E034** `database-restored` — pg_restore committed the archive into the fresh database.
- **E035** `asset-count-baseline` — The restored database contains 1 asset rows.
- **E036** `media-copied` — The source media was read into a separate project volume.
- **E037** `container-started` — Compose started the requested Immich container.
- **E038** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E039** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E040** `asset-count-matched` — Database asset row count matched the restore baseline (1).
- **E041** `authenticated` — Immich login returned an access token inside the project network.
- **E042** `asset-read` — The authenticated API returned the requested asset.
- **E043** `sha256-match` — The streamed original matched the expected SHA-256.
- **E044** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E045** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E046** `container-started` — Compose started the requested Immich container.
- **E047** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E048** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E049** `asset-count-matched` — Database asset row count matched the restore baseline (1).
- **E050** `authenticated` — Immich login returned an access token inside the project network.
- **E051** `asset-read` — The authenticated API returned the requested asset.
- **E052** `sha256-match` — The streamed original matched the expected SHA-256.
- **E053** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E054** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E055** `container-started` — Compose started the requested Immich container.
- **E056** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E057** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E058** `asset-count-matched` — Database asset row count matched the restore baseline (1).
- **E059** `authenticated` — Immich login returned an access token inside the project network.
- **E060** `asset-read` — The authenticated API returned the requested asset.
- **E061** `sha256-match` — The streamed original matched the expected SHA-256.
- **E062** `cleanup-verified` — No containers, networks or volumes with both project labels remain.

## Analysis

- **built-in** — Immich reported the documented TypeORM upgrade path error. migration E029. v1.131.3 → v1.132.3 → v1.137.0 [Immich documentation](https://docs.immich.app/errors/#typeorm-upgrade)

## Scope

Passed rows identify the operations actually verified. Asset checks cover the requested assets and versions. Machine learning, external libraries, background jobs and production traffic are outside scope.
