"""Retired fixed-path reconciliation pipeline. Only pending review export is safe.

Historical aggregate reconstruction assumed exposure and reviewer agreement.
Use validate_week6_gate.py for the independent gate check.
"""
from pathlib import Path

if __package__:
    from .verify_and_snapshot_gt import create_candidate
else:
    from verify_and_snapshot_gt import create_candidate

ROOT = Path(__file__).resolve().parents[1]


def run_phase6_independent_ground_truth(output_dir: Path, receipt: Path | None = None) -> Path:
    """Prepare a private pending queue, including previously verified events."""
    source = ROOT / "data/ground_truth/events_v1.0_snapshot.jsonl"
    return create_candidate(source, output_dir, receipt)


if __name__ == "__main__":
    raise SystemExit("BLOCKED: legacy pipeline lacks authenticated review, gate and run lineage.")
