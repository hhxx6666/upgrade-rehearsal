# UpgradeRehearsal

Mode **demo** · Result **passed**

- **Path A** · First failed check migration (E034) · Final originals not run
- **Path B** · First failed check none · Final originals asset-1 passed, asset-2 passed

## Setup

| Version | Check | Asset | Result | Seconds | Evidence |
| --- | --- | --- | --- | ---: | --- |
| — | Docker preflight | — | passed | 0.225 | E001 |
| v1.131.3 | image pull | — | passed | 28.563 | E002 |
| v1.131.3 | dependencies | — | passed | 14.636 | E003 |
| v1.131.3 | container start | — | passed | 0.364 | E004 |
| v1.131.3 | migration | — | passed | 4.725 | E005 |
| v1.131.3 | API readiness | — | passed | 0.625 | E006 |
| v1.131.3 | create synthetic account | — | passed | 0.479 | E007 |
| v1.131.3 | upload synthetic image/png | asset-1 | passed | 0.229 | E008 |
| v1.131.3 | read asset | asset-1 | passed | 0.166 | E009 |
| v1.131.3 | original SHA-256 | asset-1 | passed | 0.166 | E010 |
| v1.131.3 | upload synthetic video/mp4 | asset-2 | passed | 0.182 | E011 |
| v1.131.3 | read asset | asset-2 | passed | 0.161 | E012 |
| v1.131.3 | original SHA-256 | asset-2 | passed | 0.158 | E013 |
| v1.131.3 | export synthetic backup | — | passed | 0.746 | E014 |
| — | cleanup | — | passed | 10.719 | E015 |

## Path A — v1.131.3 → v1.137.0 — check failed

| Version | Check | Asset | Result | Seconds | Evidence |
| --- | --- | --- | --- | ---: | --- |
| v1.131.3 | image pull | — | passed | 0.211 | E016 |
| v1.131.3 | dependencies | — | passed | 2.104 | E017 |
| v1.131.3 | archive preflight | — | passed | 0.106 | E018 |
| v1.131.3 | restore database | — | passed | 0.303 | E019 |
| v1.131.3 | restored asset rows | — | passed | 0.107 | E020 |
| v1.131.3 | copy media | — | passed | 0.086 | E021 |
| v1.131.3 | container start | — | passed | 0.654 | E022 |
| v1.131.3 | migration | — | passed | 3.540 | E023 |
| v1.131.3 | API readiness | — | passed | 0.604 | E024 |
| v1.131.3 | database asset rows | — | passed | 0.105 | E025 |
| v1.131.3 | authentication | — | passed | 0.248 | E026 |
| v1.131.3 | read asset | asset-1 | passed | 0.169 | E027 |
| v1.131.3 | original SHA-256 | asset-1 | passed | 0.164 | E028 |
| v1.131.3 | read asset | asset-2 | passed | 0.158 | E029 |
| v1.131.3 | original SHA-256 | asset-2 | passed | 0.163 | E030 |
| v1.137.0 | image pull | — | passed | 31.550 | E031 |
| v1.137.0 | dependencies | — | passed | 10.920 | E032 |
| v1.137.0 | container start | — | passed | 0.705 | E033 |
| v1.137.0 | migration | — | check failed | 3.591 | E034 |
| — | cleanup | — | passed | 10.404 | E035 |

## Path B — v1.131.3 → v1.132.3 → v1.137.0 — passed

| Version | Check | Asset | Result | Seconds | Evidence |
| --- | --- | --- | --- | ---: | --- |
| v1.131.3 | image pull | — | passed | 0.216 | E036 |
| v1.131.3 | dependencies | — | passed | 3.209 | E037 |
| v1.131.3 | archive preflight | — | passed | 0.105 | E038 |
| v1.131.3 | restore database | — | passed | 0.278 | E039 |
| v1.131.3 | restored asset rows | — | passed | 0.109 | E040 |
| v1.131.3 | copy media | — | passed | 0.087 | E041 |
| v1.131.3 | container start | — | passed | 0.352 | E042 |
| v1.131.3 | migration | — | passed | 3.578 | E043 |
| v1.131.3 | API readiness | — | passed | 0.601 | E044 |
| v1.131.3 | database asset rows | — | passed | 0.106 | E045 |
| v1.131.3 | authentication | — | passed | 0.247 | E046 |
| v1.131.3 | read asset | asset-1 | passed | 0.166 | E047 |
| v1.131.3 | original SHA-256 | asset-1 | passed | 0.159 | E048 |
| v1.131.3 | read asset | asset-2 | passed | 0.164 | E049 |
| v1.131.3 | original SHA-256 | asset-2 | passed | 0.158 | E050 |
| v1.132.3 | image pull | — | passed | 31.092 | E051 |
| v1.132.3 | dependencies | — | passed | 7.103 | E052 |
| v1.132.3 | container start | — | passed | 0.514 | E053 |
| v1.132.3 | migration | — | passed | 4.736 | E054 |
| v1.132.3 | API readiness | — | passed | 0.331 | E055 |
| v1.132.3 | database asset rows | — | passed | 0.108 | E056 |
| v1.132.3 | authentication | — | passed | 0.238 | E057 |
| v1.132.3 | read asset | asset-1 | passed | 0.169 | E058 |
| v1.132.3 | original SHA-256 | asset-1 | passed | 0.167 | E059 |
| v1.132.3 | read asset | asset-2 | passed | 0.166 | E060 |
| v1.132.3 | original SHA-256 | asset-2 | passed | 0.164 | E061 |
| v1.137.0 | image pull | — | passed | 0.197 | E062 |
| v1.137.0 | dependencies | — | passed | 1.057 | E063 |
| v1.137.0 | container start | — | passed | 0.347 | E064 |
| v1.137.0 | migration | — | passed | 4.706 | E065 |
| v1.137.0 | API readiness | — | passed | 0.333 | E066 |
| v1.137.0 | database asset rows | — | passed | 0.108 | E067 |
| v1.137.0 | authentication | — | passed | 0.237 | E068 |
| v1.137.0 | read asset | asset-1 | passed | 0.174 | E069 |
| v1.137.0 | original SHA-256 | asset-1 | passed | 0.173 | E070 |
| v1.137.0 | read asset | asset-2 | passed | 0.169 | E071 |
| v1.137.0 | original SHA-256 | asset-2 | passed | 0.186 | E072 |
| — | cleanup | — | passed | 10.426 | E073 |

## Database asset rows

Counts come from the entire database asset table. Originals are checked separately below.

| Path | Restored | Version | Observed | Net change |
| --- | ---: | --- | ---: | ---: |
| Path A | 2 | v1.131.3 | 2 | 0 |
| Path A | 2 | v1.137.0 | — | — |
| Path B | 2 | v1.131.3 | 2 | 0 |
| Path B | 2 | v1.132.3 | 2 | 0 |
| Path B | 2 | v1.137.0 | 2 | 0 |

## Original-file coverage

The denominator is the number of configured assets for each version.

| Path | Version | Requested | SHA-256 attempted | SHA-256 matched | Matched share |
| --- | --- | ---: | ---: | ---: | ---: |
| Path A | v1.131.3 | 2 | 2 | 2 | 100.0% |
| Path A | v1.137.0 | 2 | 0 | 0 | 0.0% |
| Path B | v1.131.3 | 2 | 2 | 2 | 100.0% |
| Path B | v1.132.3 | 2 | 2 | 2 | 100.0% |
| Path B | v1.137.0 | 2 | 2 | 2 | 100.0% |

## Evidence

- **E001** `docker-ready` — A supported Docker Compose plugin and a Linux x86_64 daemon responded.
- **E002** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E003** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E004** `container-started` — Compose started the requested Immich container.
- **E005** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E006** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E007** `authenticated` — Immich login returned an access token inside the project network.
- **E008** `sample-uploaded` — Immich returned a new asset ID for the synthetic image/png.
- **E009** `asset-read` — The authenticated API returned the requested asset.
- **E010** `sha256-match` — The streamed original matched the expected SHA-256.
- **E011** `sample-uploaded` — Immich returned a new asset ID for the synthetic video/mp4.
- **E012** `asset-read` — The authenticated API returned the requested asset.
- **E013** `sha256-match` — The streamed original matched the expected SHA-256.
- **E014** `sample-exported` — The custom-format database dump and media tree were exported from the stopped instance.
- **E015** `cleanup-verified` — No containers, networks or volumes with both project labels remain.
- **E016** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E017** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E018** `archive-readable` — The source pg_restore listed the archive and found the expected asset data entry.
- **E019** `database-restored` — pg_restore committed the archive into the fresh database.
- **E020** `asset-count-baseline` — The restored database contains 2 asset rows.
- **E021** `media-copied` — The source media was read into a separate project volume.
- **E022** `container-started` — Compose started the requested Immich container.
- **E023** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E024** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E025** `asset-count-matched` — Database asset row count matched the restore baseline (2).
- **E026** `authenticated` — Immich login returned an access token inside the project network.
- **E027** `asset-read` — The authenticated API returned the requested asset.
- **E028** `sha256-match` — The streamed original matched the expected SHA-256.
- **E029** `asset-read` — The authenticated API returned the requested asset.
- **E030** `sha256-match` — The streamed original matched the expected SHA-256.
- **E031** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E032** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E033** `container-started` — Compose started the requested Immich container.
- **E034** `invalid-upgrade-path` — Migrations failed: Error: Invalid upgrade path
- **E035** `cleanup-verified` — No containers, networks or volumes with both project labels remain.
- **E036** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E037** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E038** `archive-readable` — The source pg_restore listed the archive and found the expected asset data entry.
- **E039** `database-restored` — pg_restore committed the archive into the fresh database.
- **E040** `asset-count-baseline` — The restored database contains 2 asset rows.
- **E041** `media-copied` — The source media was read into a separate project volume.
- **E042** `container-started` — Compose started the requested Immich container.
- **E043** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E044** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E045** `asset-count-matched` — Database asset row count matched the restore baseline (2).
- **E046** `authenticated` — Immich login returned an access token inside the project network.
- **E047** `asset-read` — The authenticated API returned the requested asset.
- **E048** `sha256-match` — The streamed original matched the expected SHA-256.
- **E049** `asset-read` — The authenticated API returned the requested asset.
- **E050** `sha256-match` — The streamed original matched the expected SHA-256.
- **E051** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E052** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E053** `container-started` — Compose started the requested Immich container.
- **E054** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E055** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E056** `asset-count-matched` — Database asset row count matched the restore baseline (2).
- **E057** `authenticated` — Immich login returned an access token inside the project network.
- **E058** `asset-read` — The authenticated API returned the requested asset.
- **E059** `sha256-match` — The streamed original matched the expected SHA-256.
- **E060** `asset-read` — The authenticated API returned the requested asset.
- **E061** `sha256-match` — The streamed original matched the expected SHA-256.
- **E062** `images-pulled` — Compose pulled or confirmed the fixed release images.
- **E063** `dependencies-ready` — PostgreSQL accepted TCP probes and the cache replied PONG.
- **E064** `container-started` — Compose started the requested Immich container.
- **E065** `application-listening` — Immich logged that it is listening at the requested version after bootstrap.
- **E066** `api-ready` — The in-network ping returned pong and the version API matched the requested release.
- **E067** `asset-count-matched` — Database asset row count matched the restore baseline (2).
- **E068** `authenticated` — Immich login returned an access token inside the project network.
- **E069** `asset-read` — The authenticated API returned the requested asset.
- **E070** `sha256-match` — The streamed original matched the expected SHA-256.
- **E071** `asset-read` — The authenticated API returned the requested asset.
- **E072** `sha256-match` — The streamed original matched the expected SHA-256.
- **E073** `cleanup-verified` — No containers, networks or volumes with both project labels remain.

## Analysis

- **built-in** — Immich reported the documented TypeORM upgrade path error. migration E034. v1.131.3 → v1.132.3 → v1.137.0 [Immich documentation](https://docs.immich.app/errors/#typeorm-upgrade)

## Scope

Passed rows identify the operations actually verified. Asset checks cover the requested assets and versions. Machine learning, external libraries, background jobs and production traffic are outside scope.
