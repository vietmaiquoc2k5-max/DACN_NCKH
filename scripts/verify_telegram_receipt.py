"""Validate FireWatch Telegram real-photo delivery receipts against strict timing and provenance rules."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

LOGGER = logging.getLogger("firewatch.telegram_receipt_verifier")

SCHEMA_VERSION = "1.0.0"
DEFAULT_THRESHOLD_S = 5.0
LATENCY_TOLERANCE_S = 0.005
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

REQUIRED_FIELDS = (
    "schema_version",
    "run_id",
    "source_sha",
    "checkpoint_sha256",
    "camera_id",
    "event_id",
    "delivery_id",
    "event_label",
    "event_origin",
    "confirmed_timestamp_utc",
    "queued_timestamp_utc",
    "attempt_started_timestamp_utc",
    "telegram_acknowledged_timestamp_utc",
    "phone_received_timestamp_utc",
    "telegram_message_id",
    "delivery_method",
    "photo_received",
    "photo_evidence_sha256",
    "recording_evidence_sha256",
    "timestamp_evidence_source",
    "clock_offset_ms",
    "timing_uncertainty_ms",
    "queue_latency_s",
    "api_latency_s",
    "phone_delivery_latency_s",
    "phone_delivery_latency_upper_bound_s",
    "reviewer_confirmation",
    "evidence_status",
    "acceptance_status",
)


@dataclass
class VerificationResult:
    """Structured result of verifying a single Telegram delivery receipt."""

    valid_structure: bool
    evidence_status: str
    acceptance_status: str
    errors: list[str] = field(default_factory=list)


def parse_aware_iso8601(value: Any, field_name: str) -> Optional[datetime]:
    """Parse a timezone-aware ISO 8601 timestamp or return None if value is None.

    Args:
        value: Timestamp string or None.
        field_name: Field name for clear error reporting.

    Returns:
        Parsed timezone-aware ``datetime`` or ``None``.

    Raises:
        ValueError: If ``value`` is non-null and not a valid timezone-aware ISO 8601 timestamp.
    """
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be an ISO 8601 string or null")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"{field_name} is not valid ISO 8601: {exc}") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware (naive timestamp rejected)")
    return parsed


def sha256_file(path: Path) -> str:
    """Compute lowercase hexadecimal SHA-256 digest for a file.

    Args:
        path: File path to hash.

    Returns:
        64-character lowercase SHA-256 hex string.
    """
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_evidence_file(
    path_value: Any,
    expected_sha: Any,
    label: str,
    evidence_root: Optional[Path],
    errors: list[str],
) -> None:
    """Verify optional evidence SHA-256 format and file contents if path is supplied."""
    if expected_sha is not None:
        if not isinstance(expected_sha, str) or not SHA256_RE.match(expected_sha):
            errors.append(f"{label}_sha256 must be a 64-char lowercase hex SHA-256")
    if path_value:
        candidate = Path(str(path_value))
        if not candidate.is_absolute() and evidence_root is not None:
            candidate = evidence_root / candidate
        if not candidate.exists() or not candidate.is_file():
            errors.append(f"{label} evidence file missing: {candidate}")
            return
        if expected_sha is None:
            errors.append(f"{label}_sha256 is required when {label} evidence path is provided")
            return
        actual_sha = sha256_file(candidate)
        if actual_sha != expected_sha:
            errors.append(f"{label} SHA-256 mismatch: expected {expected_sha}, got {actual_sha}")


def _cross_check_database(
    receipt: dict[str, Any],
    db_path: Path,
    errors: list[str],
) -> Optional[str]:
    """Verify event_id, camera_id, and delivery_id against read-only SQLite records."""
    if not db_path.exists():
        errors.append(f"SQLite database not found: {db_path}")
        return None
    uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=5) as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(alert_deliveries)")}
        if not cols:
            errors.append("alert_deliveries table is missing in SQLite database")
            return None
        row = conn.execute(
            "SELECT d.delivery_id, d.event_id, d.status, l.camera_name "
            "FROM alert_deliveries d LEFT JOIN alert_logs l ON l.id = d.event_id "
            "WHERE d.delivery_id = ?",
            (receipt.get("delivery_id"),),
        ).fetchone()
        if row is None:
            errors.append(f"delivery_id {receipt.get('delivery_id')!r} not found in SQLite database")
            return None
        db_delivery_id, db_event_id, db_status, db_camera = row
        if db_event_id != receipt.get("event_id"):
            errors.append(
                f"event_id mismatch: receipt={receipt.get('event_id')!r} vs db={db_event_id!r}"
            )
        if db_camera != receipt.get("camera_id"):
            errors.append(
                f"camera_id mismatch: receipt={receipt.get('camera_id')!r} vs db={db_camera!r}"
            )
        return str(db_status)


def verify_receipt(
    receipt: dict[str, Any],
    *,
    db_path: Optional[Path] = None,
    evidence_root: Optional[Path] = None,
    seen_run_ids: Optional[set[str]] = None,
    threshold_s: float = DEFAULT_THRESHOLD_S,
) -> VerificationResult:
    """Validate a Telegram delivery receipt and compute its authoritative verdict.

    Args:
        receipt: Parsed receipt dictionary.
        db_path: Optional SQLite path for read-only DB cross-checking.
        evidence_root: Optional base directory for relative evidence file paths.
        seen_run_ids: Optional set tracking duplicate trial ``run_id`` values.
        threshold_s: Maximum allowed phone delivery latency upper bound in seconds.

    Returns:
        ``VerificationResult`` containing structural validity, statuses, and error list.
    """
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return VerificationResult(False, "BLOCKED", "FAIL", ["Receipt payload must be a JSON object"])

    missing_keys = [key for key in REQUIRED_FIELDS if key not in receipt]
    if missing_keys:
        errors.append(f"Missing required schema keys: {', '.join(missing_keys)}")

    if receipt.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"Unsupported schema_version: {receipt.get('schema_version')!r}")

    run_id = receipt.get("run_id")
    if not isinstance(run_id, str) or not run_id.strip():
        errors.append("run_id must be a non-empty string")
    elif seen_run_ids is not None:
        if run_id in seen_run_ids:
            errors.append(f"Duplicate trial run_id detected: {run_id}")
        else:
            seen_run_ids.add(run_id)

    try:
        confirmed_dt = parse_aware_iso8601(receipt.get("confirmed_timestamp_utc"), "confirmed_timestamp_utc")
        queued_dt = parse_aware_iso8601(receipt.get("queued_timestamp_utc"), "queued_timestamp_utc")
        attempt_dt = parse_aware_iso8601(
            receipt.get("attempt_started_timestamp_utc"), "attempt_started_timestamp_utc"
        )
        ack_dt = parse_aware_iso8601(
            receipt.get("telegram_acknowledged_timestamp_utc"), "telegram_acknowledged_timestamp_utc"
        )
        phone_dt = parse_aware_iso8601(
            receipt.get("phone_received_timestamp_utc"), "phone_received_timestamp_utc"
        )
    except ValueError as exc:
        errors.append(str(exc))
        confirmed_dt = queued_dt = attempt_dt = ack_dt = phone_dt = None

    if confirmed_dt and queued_dt and queued_dt < confirmed_dt:
        errors.append("queued_timestamp_utc precedes confirmed_timestamp_utc")
    if queued_dt and attempt_dt and attempt_dt < queued_dt:
        errors.append("attempt_started_timestamp_utc precedes queued_timestamp_utc")

    for dur_field in (
        "queue_latency_s",
        "api_latency_s",
        "phone_delivery_latency_s",
        "phone_delivery_latency_upper_bound_s",
        "timing_uncertainty_ms",
    ):
        val = receipt.get(dur_field)
        if val is not None:
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                errors.append(f"{dur_field} must be numeric or null")
            elif val < 0:
                errors.append(f"{dur_field} cannot be negative ({val})")

    if confirmed_dt and queued_dt and isinstance(receipt.get("queue_latency_s"), (int, float)):
        expected_q = (queued_dt - confirmed_dt).total_seconds()
        if abs(expected_q - receipt["queue_latency_s"]) > LATENCY_TOLERANCE_S:
            errors.append(
                f"queue_latency_s ({receipt['queue_latency_s']}) does not match timestamps ({expected_q:.6f})"
            )

    if attempt_dt and ack_dt and isinstance(receipt.get("api_latency_s"), (int, float)):
        expected_api = (ack_dt - attempt_dt).total_seconds()
        if abs(expected_api - receipt["api_latency_s"]) > LATENCY_TOLERANCE_S:
            errors.append(
                f"api_latency_s ({receipt['api_latency_s']}) does not match timestamps ({expected_api:.6f})"
            )

    if confirmed_dt and phone_dt:
        expected_phone = (phone_dt - confirmed_dt).total_seconds()
        if expected_phone < 0:
            errors.append(f"phone_received_timestamp_utc precedes confirmed_timestamp_utc ({expected_phone:.6f}s)")
        elif isinstance(receipt.get("phone_delivery_latency_s"), (int, float)):
            if abs(expected_phone - receipt["phone_delivery_latency_s"]) > LATENCY_TOLERANCE_S:
                errors.append(
                    f"phone_delivery_latency_s ({receipt['phone_delivery_latency_s']}) "
                    f"does not match timestamps ({expected_phone:.6f})"
                )

    unc_ms = receipt.get("timing_uncertainty_ms")
    phone_lat = receipt.get("phone_delivery_latency_s")
    upper_bound = receipt.get("phone_delivery_latency_upper_bound_s")
    if isinstance(phone_lat, (int, float)) and isinstance(unc_ms, (int, float)) and isinstance(upper_bound, (int, float)):
        expected_upper = phone_lat + (unc_ms / 1000.0)
        if abs(expected_upper - upper_bound) > LATENCY_TOLERANCE_S:
            errors.append(
                f"phone_delivery_latency_upper_bound_s ({upper_bound}) does not match "
                f"latency + uncertainty ({expected_upper:.6f})"
            )

    _check_evidence_file(
        receipt.get("photo_evidence_path"),
        receipt.get("photo_evidence_sha256"),
        "photo",
        evidence_root,
        errors,
    )
    _check_evidence_file(
        receipt.get("recording_evidence_path"),
        receipt.get("recording_evidence_sha256"),
        "recording",
        evidence_root,
        errors,
    )

    db_status: Optional[str] = None
    if db_path is not None and receipt.get("delivery_id") is not None:
        db_status = _cross_check_database(receipt, db_path, errors)

    if errors:
        return VerificationResult(False, "BLOCKED", "FAIL", errors)

    delivery_method = receipt.get("delivery_method")
    photo_received = receipt.get("photo_received")
    raw_delivery_status = str(receipt.get("delivery_status") or db_status or "").upper()
    raw_evidence_status = str(receipt.get("evidence_status") or "").upper()

    if delivery_method == "sendMessage" or photo_received is False:
        return VerificationResult(True, raw_evidence_status or "TEXT_ONLY_FALLBACK", "FAIL", [])

    if raw_delivery_status == "AMBIGUOUS" or raw_evidence_status == "AMBIGUOUS":
        return VerificationResult(True, "AMBIGUOUS", "BLOCKED", [])

    if raw_delivery_status == "FAILED":
        return VerificationResult(True, raw_evidence_status or "DELIVERY_FAILED", "FAIL", [])

    if phone_dt is None or not isinstance(phone_lat, (int, float)):
        if raw_evidence_status == "USER_CONFIRMED":
            return VerificationResult(True, "USER_CONFIRMED", "USER_CONFIRMED", [])
        return VerificationResult(True, "API_ACKNOWLEDGED_ONLY" if ack_dt else "BLOCKED", "BLOCKED", [])

    if not receipt.get("reviewer_confirmation"):
        return VerificationResult(True, "PENDING_REVIEWER_CONFIRMATION", "BLOCKED", [])

    if not receipt.get("photo_evidence_sha256") and not receipt.get("recording_evidence_sha256"):
        return VerificationResult(True, "MISSING_DEVICE_EVIDENCE_HASH", "BLOCKED", [])

    if delivery_method != "sendPhoto" or photo_received is not True:
        return VerificationResult(True, "MISSING_PHOTO_DELIVERY", "FAIL", [])

    effective_upper = float(upper_bound) if isinstance(upper_bound, (int, float)) else float(phone_lat)
    if float(phone_lat) > threshold_s:
        return VerificationResult(True, "VERIFIED", "FAIL", [])
    if effective_upper > threshold_s:
        return VerificationResult(True, "INCONCLUSIVE_TIMING", "INCONCLUSIVE_TIMING", [])

    return VerificationResult(True, "VERIFIED", "PASS", [])


def main() -> int:
    """CLI entry point for validating one or more Telegram receipt JSON files."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, help="Path to a single Telegram receipt JSON")
    parser.add_argument("--receipts-dir", type=Path, help="Directory of receipt JSON files to verify")
    parser.add_argument("--db", type=Path, help="Optional SQLite DB path for read-only cross-checking")
    parser.add_argument("--evidence-root", type=Path, help="Optional base directory for relative evidence paths")
    parser.add_argument("--threshold-s", type=float, default=DEFAULT_THRESHOLD_S)
    parser.add_argument(
        "--allow-non-pass",
        action="store_true",
        help="Exit 0 when structurally valid even if acceptance_status is BLOCKED/USER_CONFIRMED",
    )
    args = parser.parse_args()

    paths: list[Path] = []
    if args.receipt:
        paths.append(args.receipt)
    if args.receipts_dir:
        paths.extend(sorted(args.receipts_dir.glob("*.json")))
    if not paths:
        parser.error("Specify --receipt <path> or --receipts-dir <dir>")
        return 2

    seen_run_ids: set[str] = set()
    overall_ok = True
    results = []
    for path in paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            LOGGER.error("Failed to read receipt %s: %s", path.name, type(exc).__name__)
            overall_ok = False
            results.append({"path": str(path), "valid_structure": False, "acceptance_status": "FAIL", "errors": [str(exc)]})
            continue
        res = verify_receipt(
            payload,
            db_path=args.db,
            evidence_root=args.evidence_root,
            seen_run_ids=seen_run_ids,
            threshold_s=args.threshold_s,
        )
        results.append(
            {
                "path": str(path),
                "valid_structure": res.valid_structure,
                "evidence_status": res.evidence_status,
                "acceptance_status": res.acceptance_status,
                "errors": res.errors,
            }
        )
        if not res.valid_structure:
            overall_ok = False
        elif res.acceptance_status != "PASS" and not args.allow_non_pass:
            overall_ok = False

    print(json.dumps(results if len(results) > 1 else results[0], indent=2))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

