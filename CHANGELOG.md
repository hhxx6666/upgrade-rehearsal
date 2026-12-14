# Changelog

## 0.4.0 - 2026-12-14

- Support optional declarative `media_mount` and `env` overrides per release in `registry.yaml` / external registries (validated in `spec.py` and rendered into per-release Compose overlays in `docker.py` with automatic `/data` tmpfs handling).
- Allow `upgrade-rehearsal seed --registry PATH` to generate synthetic source backups for any custom release registry.
- Replace placeholder digests in `examples/custom-registry.yaml` with official pinned GHCR & release Compose digests for `v1.137.0 -> v1.140.0` (`media_mount: /data`), and add `test_real_custom_registry_v1_137_to_v1_140` + `docker_test` input to the manual `workflow_dispatch` Docker CI job.

## 0.3.0

- Externalize pinned Immich release digests, overlays, asset table names, and upgrade paths into a declarative YAML/JSON release registry (`src/upgrade_rehearsal/registry.yaml`), supporting custom external registries via `registry:` in `rehearsal.yaml` or `--registry PATH`.
- Add `OPENAI_BASE_URL` support (with trailing slash and `/responses` normalization) for gateways and OpenAI-compatible Responses API endpoints.
- Harden CI with `permissions: { contents: read }`, `actions/checkout@v7`, Python 3.13, and `ruff check`; add a manual (`workflow_dispatch`) PyPI publish workflow with lint/test/version gates, `[project.urls]`, and a Version Path Issue Form.

## 0.2.0

- Preflight a supplied backup under a deadline: walk the media tree, open every regular file, and check the dump signature before restoring anything.
- Record the restored asset row count and compare it after each version starts; a changed count fails that path. Row counts cover the whole asset table, while API reads and hash checks cover only the configured assets.
- Rehearse two asset types, a PNG and an MP4, and stage the sample backups before publishing them. An injected media export failure keeps the previous artefacts and leaves the path retryable.
- Archive a verified Docker integration report with per-version coverage in [docs/docker-demo](docs/docker-demo/report.md).

Python 3.11 or newer is required, with Docker Compose v2 or v5 on a Linux x86_64 daemon for the rehearsal itself.
