"""Isolation and denominator checks for historical Week 4 diagnostic reports."""
import math
from pathlib import Path
from tempfile import mkdtemp


def require_exposure(hours: float) -> float:
    """Refuse report generation when event FAR and its interval are undefined."""
    if not math.isfinite(hours) or hours <= 0:
        raise ValueError("FAR undefined: positive finite exposure required")
    return hours


def diagnostic_directory(root: Path) -> Path:
    """Reserve a unique directory outside the canonical scientific evidence."""
    base = root / "runs" / "diagnostics"
    base.mkdir(parents=True, exist_ok=True)
    return Path(mkdtemp(prefix="week4_", dir=base))
