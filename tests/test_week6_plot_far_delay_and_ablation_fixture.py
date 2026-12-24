"""Technical fixture tests for Week 6 synthetic K/N + day/night ablation and FAR-Delay plotting."""
from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

from scripts.week6.synthetic_event_ablation import run_fixture

ROOT = Path(__file__).resolve().parent.parent


def test_synthetic_ablation_runner_kn_and_day_night_strata():
    result = run_fixture()
    assert result["scope"] == "SYNTHETIC_ONLY"
    kn_by_pair = {(row["k"], row["n"]): row for row in result["kn"]}
    assert set(kn_by_pair) == {(2, 8), (3, 8), (4, 10)}
    # Temporal verification eliminates synthetic single-frame false alarm while preserving recall at k=2,3.
    assert kn_by_pair[(3, 8)]["baseline"]["far_per_hour"] == 300.0
    assert kn_by_pair[(3, 8)]["temporal"]["far_per_hour"] == 0.0
    assert kn_by_pair[(3, 8)]["temporal"]["event_recall"] == 1.0
    assert kn_by_pair[(3, 8)]["temporal"]["mean_delay_sec"] == 2.0
    # Day/night strata keep positive-only and negative-only metrics cleanly separated (no fabricated FAR/Recall).
    assert result["strata"]["day"]["temporal"]["far_per_hour"] is None
    assert result["strata"]["night"]["temporal"]["event_recall"] is None


def test_plot_far_delay_renders_measured_synthetic_points_and_blocks_overwrite(tmp_path):
    csv_path = tmp_path / "synthetic_ablation.csv"
    out_html = tmp_path / "far_delay.html"
    with csv_path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=["config_hash", "far", "delay"])
        writer.writeheader()
        writer.writerow({"config_hash": "syn_k2_n8", "far": "12.5", "delay": "1.0"})
        writer.writerow({"config_hash": "syn_k3_n8", "far": "0.0", "delay": "2.0"})

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/plot_far_delay.py"), "--csv", str(csv_path), "--output", str(out_html)],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "MEASURED_POINTS=2" in proc.stdout
    html = out_html.read_text(encoding="utf-8")
    assert out_html.is_file() and "Detection delay (s)" in html and "syn_k2_n8" in html

    # Must refuse to overwrite existing output artifact.
    proc_overwrite = subprocess.run(
        [sys.executable, str(ROOT / "scripts/plot_far_delay.py"), "--csv", str(csv_path), "--output", str(out_html)],
        capture_output=True, text=True, check=False,
    )
    assert proc_overwrite.returncode != 0


def test_plot_far_delay_marks_blocked_when_no_measured_rows(tmp_path):
    csv_path = tmp_path / "blocked_ablation.csv"
    out_html = tmp_path / "far_delay_blocked.html"
    with csv_path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=["config_hash", "far", "delay"])
        writer.writeheader()
        writer.writerow({"config_hash": "blocked_op", "far": "NOT_RUN", "delay": "NOT_RUN"})

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/plot_far_delay.py"), "--csv", str(csv_path), "--output", str(out_html)],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "MEASURED_POINTS=0" in proc.stdout
    assert "BLOCKED: no measured" in out_html.read_text(encoding="utf-8")
