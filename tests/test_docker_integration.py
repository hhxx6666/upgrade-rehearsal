import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def _parse_sample_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("export ") and "=" in line:
            key, value = line[len("export "):].split("=", 1)
            values[key.strip()] = value.strip()
    return values


@pytest.mark.docker
def test_real_demo(tmp_path):
    result = subprocess.run([sys.executable, "-m", "upgrade_rehearsal", "demo", "--report-dir", str(tmp_path)],
                            capture_output=True, text=True, timeout=2400, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    direct, staged = report["paths"]
    assert [direct["status"], staged["status"]] == ["check failed", "passed"]
    evidence = {item["id"]: item["code"] for item in report["evidence"]}
    assert evidence[direct["first_failure"]["evidence_id"]] == "invalid-upgrade-path"
    assert [stage["status"] for stage in staged["final_originals"]] == ["passed", "passed"]
    assert {stage["name"] for stage in report["setup"] if stage["name"].startswith("upload ")} == {
        "upload synthetic image/png", "upload synthetic video/mp4",
    }
    assert direct["asset_coverage"]["v1.137.0"] == {
        "requested": 2, "attempted": 0, "matched": 0, "matched_fraction": 0,
    }
    assert staged["asset_coverage"]["v1.137.0"] == {
        "requested": 2, "attempted": 2, "matched": 2, "matched_fraction": 1,
    }
    assert direct["restored_asset_rows"] == staged["restored_asset_rows"] == 2
    assert direct["asset_counts"] == {"v1.131.3": 2}
    assert staged["asset_counts"] == {"v1.131.3": 2, "v1.132.3": 2, "v1.137.0": 2}
    for path in (direct, staged):
        baseline = [stage for stage in path["stages"] if stage["version"] == "v1.131.3"]
        assert baseline[-1]["name"] == "original SHA-256" and baseline[-1]["status"] == "passed"
        assert evidence[path["stages"][-1]["evidence_id"]] == "cleanup-verified"


@pytest.mark.docker
def test_real_custom_registry_v1_137_to_v1_140(tmp_path):
    registry = REPO_ROOT / "examples" / "custom-registry.yaml"
    backup_dir = tmp_path / "sample-v137"
    seed_report_dir = tmp_path / "seed-report"
    run_report_dir = tmp_path / "custom-v137-to-v140"

    seeded = subprocess.run(
        [
            sys.executable, "-m", "upgrade_rehearsal", "seed",
            "--registry", str(registry),
            "--output", str(backup_dir),
            "--report-dir", str(seed_report_dir),
        ],
        capture_output=True, text=True, timeout=1200, check=False,
    )
    assert seeded.returncode == 0, seeded.stdout + seeded.stderr

    env = {**os.environ, **_parse_sample_env(backup_dir / "sample.env")}
    rehearsed = subprocess.run(
        [
            sys.executable, "-m", "upgrade_rehearsal", "run",
            "--registry", str(registry),
            "--config", str(backup_dir / "rehearsal.yaml"),
            "--report-dir", str(run_report_dir),
        ],
        env=env, capture_output=True, text=True, timeout=1800, check=False,
    )
    assert rehearsed.returncode == 0, rehearsed.stdout + rehearsed.stderr
    report = json.loads((run_report_dir / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "passed"
    assert len(report["paths"]) == 1
    path = report["paths"][0]
    assert path["versions"] == ["v1.137.0", "v1.140.0"]
    assert path["status"] == "passed"
    assert path["restored_asset_rows"] == 2
    assert path["asset_counts"] == {"v1.137.0": 2, "v1.140.0": 2}
    assert path["asset_coverage"]["v1.140.0"] == {
        "requested": 2, "attempted": 2, "matched": 2, "matched_fraction": 1,
    }
    evidence = {item["id"]: item["code"] for item in report["evidence"]}
    assert evidence[path["stages"][-1]["evidence_id"]] == "cleanup-verified"
