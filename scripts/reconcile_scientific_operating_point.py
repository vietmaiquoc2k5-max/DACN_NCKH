"""Refuse unapproved Test reruns while retaining the diagnostic rate validator."""
import math
from typing import Any, Dict

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.scientific_diagnostics import require_exposure


def diagnostic_far(info: Dict[str, Any]) -> float:
    """Refuse missing exposure or a missing event rate in historical comparisons."""
    require_exposure(float(info.get("test_hours") or 0))
    rate = info.get("far_per_hour")
    if type(rate) not in (float, int) or not math.isfinite(rate) or rate < 0:
        raise ValueError("Missing or invalid event rate")
    return float(rate)


def main() -> None:
    """Reject direct access to Test until an independently locked OP exists."""
    raise PermissionError("LOCKED_OP_RECEIPT_REQUIRED")


if __name__ == "__main__":
    main()
