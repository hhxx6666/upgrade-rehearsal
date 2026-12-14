# Immich v1.137.0 → v1.140.0 — archived rehearsal report

This directory holds the report produced by a real Docker rehearsal on GitHub Actions, not a hand-edited sample.

| Field | Value |
| --- | --- |
| Repository | `hhxx6666/upgrade-rehearsal` |
| Commit | `7ca59c8` (release 0.4.0) |
| Workflow | *Unit tests and optional Docker rehearsal*, `workflow_dispatch` with `docker_test: custom_registry` |
| Run | https://github.com/hhxx6666/upgrade-rehearsal/actions/runs/49212406828 |
| Artifact | `immich-rehearsal-reports` |
| Registry | `examples/custom-registry.yaml` — official GHCR and release-Compose digests pinned for both versions |
| Result | **passed** |

Both files are the artifact as produced by the run:

- `report.md` — the human-readable log, including Docker preflight, every image pull, dependency, archive and restore step with its evidence id.
- `report.json` — the same run as machine-readable data.

To reproduce with your own Docker host:

```sh
upgrade-rehearsal seed --registry examples/custom-registry.yaml --output sample-v137
. ./sample-v137/sample.env
upgrade-rehearsal run --registry examples/custom-registry.yaml --config sample-v137/rehearsal.yaml
```

The run needs roughly 2 GB of image pulls (Immich server, Postgres with VectorChord, Valkey) and a working Docker daemon; the rehearsal itself takes a few minutes after the pull.
