"""Collect a sanitized Telegram delivery receipt from persisted SQLite records."""

from __future__ import annotations

import argparse
import json
import logging
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.verify_telegram_receipt import (  # noqa: E402
    SCHEMA_VERSION,
    parse_aware_iso8601,
    sha256_file,
    verify_receipt,
)

LOGGER = logging.getLogger("firewatch.telegram_receipt_collector")


def _git_head_sha() -> Optional[str]:
    """Return current Git HEAD SHA if available, without failing outside git."""
    try:
        return subprocess.check_output(
            ["git", "-C", str(PROJECT_ROOT), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def _compute_latency(start_iso: Optional[str], end_iso: Optional[str]) -> Optional[float]:
    """Compute elapsed seconds between two timezone-aware ISO 8601 timestamps."""
    if not start_iso or not end_iso:
        return None
    start_dt = parse_aware_iso8601(start_iso, "start_timestamp")
    end_dt = parse_aware_iso8601(end_iso, "end_timestamp")
    if start_dt is None or end_dt is None:
        return None
    return round((end_dt - start_dt).total_seconds(), 6)


def collect_receipt_from_db(
    db_path: Path,
    *,
    event_id: Optional[int] = None,
    delivery_id: Optional[str] = None,
    run_id: str,
    source_sha: Optional[str] = None,
    checkpoint_sha256: Optional[str] = None,
    event_origin: str = "APPROVED_VIDEO_PLAYBACK",
    phone_received_timestamp_utc: Optional[str] = None,
    photo_received: Optional[bool] = None,
    photo_evidence_path: Optional[Path] = None,
    recording_evidence_path: Optional[Path] = None,
    timestamp_evidence_source: Optional[str] = None,
    clock_offset_ms: Optional[float] = None,
    timing_uncertainty_ms: Optional[float] = None,
    reviewer_confirmation: bool = False,
) -> dict[str, Any]:
    """Extract persisted event and delivery records from SQLite (read-only) into a receipt.

    Args:
        db_path: Path to SQLite database.
        event_id: Event ID to query.
        delivery_id: Delivery ID to query (optional if ``event_id`` is provided).
        run_id: Unique trial run identifier.
        source_sha: Git source commit SHA.
        checkpoint_sha256: SHA-256 of the active detector checkpoint.
        event_origin: Origin label (e.g., ``APPROVED_VIDEO_PLAYBACK`` or ``SYNTHETIC_INTEGRATION_TEST``).
        phone_received_timestamp_utc: Verified device arrival timestamp, or None.
        photo_received: Whether an actual photo (not just text) arrived on the device.
        photo_evidence_path: Optional path to redacted screenshot evidence.
        recording_evidence_path: Optional path to external/screen recording evidence.
        timestamp_evidence_source: Description of clock/recording evidence source.
        clock_offset_ms: Estimated host-to-phone clock offset in milliseconds.
        timing_uncertainty_ms: Conservative timing uncertainty in milliseconds.
        reviewer_confirmation: Whether a human reviewer confirmed the evidence.

    Returns:
        Receipt dictionary conforming to ``TELEGRAM_RECEIPT_SCHEMA.json``.

    Raises:
        ValueError: If database records are missing or identifiers are omitted.
    """
    if event_id is None and not delivery_id:
        raise ValueError("Either event_id or delivery_id must be provided")
    if not db_path.exists():
        raise ValueError(f"SQLite database not found: {db_path}")

    uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=5) as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(alert_deliveries)")}
        if not cols:
            raise ValueError("alert_deliveries table is missing")
        msg_col = "d.telegram_message_id" if "telegram_message_id" in cols else "NULL AS telegram_message_id"
        method_col = "d.delivery_method" if "delivery_method" in cols else "NULL AS delivery_method"
        where_clause = "d.delivery_id = ?" if delivery_id else "d.event_id = ? AND d.channel = 'telegram'"
        param: Any = delivery_id if delivery_id else int(event_id)  # type: ignore[arg-type]

        row = conn.execute(
            f"""
            SELECT d.delivery_id, d.event_id, d.status, d.queued_at, d.event_confirmed_at,
                   d.attempt_started_at, d.telegram_acknowledged_at, {msg_col}, {method_col},
                   l.camera_name, l.label, l.timestamp
            FROM alert_deliveries d
            LEFT JOIN alert_logs l ON l.id = d.event_id
            WHERE {where_clause}
            ORDER BY d.queued_at DESC LIMIT 1
            """,
            (param,),
        ).fetchone()

    if row is None:
        raise ValueError("Matching Telegram delivery record not found in SQLite")

    (
        db_delivery_id,
        db_event_id,
        db_status,
        queued_at,
        event_confirmed_at,
        attempt_started_at,
        acknowledged_at,
        telegram_message_id,
        delivery_method,
        camera_id,
        event_label,
        log_timestamp,
    ) = row

    confirmed_ts = event_confirmed_at or log_timestamp
    queue_lat = _compute_latency(confirmed_ts, queued_at)
    api_lat = _compute_latency(attempt_started_at, acknowledged_at)
    phone_lat = _compute_latency(confirmed_ts, phone_received_timestamp_utc)
    upper_bound: Optional[float] = None
    if phone_lat is not None:
        unc_s = (float(timing_uncertainty_ms) / 1000.0) if timing_uncertainty_ms is not None else 0.0
        upper_bound = round(phone_lat + unc_s, 6)

    photo_sha = sha256_file(photo_evidence_path) if photo_evidence_path and photo_evidence_path.exists() else None
    rec_sha = sha256_file(recording_evidence_path) if recording_evidence_path and recording_evidence_path.exists() else None

    receipt: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "source_sha": source_sha or _git_head_sha(),
        "checkpoint_sha256": checkpoint_sha256,
        "camera_id": camera_id,
        "event_id": int(db_event_id),
        "delivery_id": db_delivery_id,
        "delivery_status": db_status,
        "event_label": event_label,
        "event_origin": event_origin,
        "confirmed_timestamp_utc": confirmed_ts,
        "queued_timestamp_utc": queued_at,
        "attempt_started_timestamp_utc": attempt_started_at,
        "telegram_acknowledged_timestamp_utc": acknowledged_at,
        "phone_received_timestamp_utc": phone_received_timestamp_utc,
        "telegram_message_id": telegram_message_id,
        "delivery_method": delivery_method,
        "photo_received": photo_received,
        "photo_evidence_path": str(photo_evidence_path) if photo_evidence_path else None,
        "photo_evidence_sha256": photo_sha,
        "recording_evidence_path": str(recording_evidence_path) if recording_evidence_path else None,
        "recording_evidence_sha256": rec_sha,
        "timestamp_evidence_source": timestamp_evidence_source,
        "clock_offset_ms": clock_offset_ms,
        "timing_uncertainty_ms": timing_uncertainty_ms,
        "queue_latency_s": queue_lat,
        "api_latency_s": api_lat,
        "phone_delivery_latency_s": phone_lat,
        "phone_delivery_latency_upper_bound_s": upper_bound,
        "reviewer_confirmation": bool(reviewer_confirmation),
        "evidence_status": "USER_CONFIRMED" if (photo_received and not phone_received_timestamp_utc) else "PENDING",
        "acceptance_status": "BLOCKED",
    }

    verification = verify_receipt(receipt, db_path=db_path)
    receipt["evidence_status"] = verification.evidence_status
    receipt["acceptance_status"] = verification.acceptance_status
    return receipt


def main() -> int:
    """CLI entry point to collect and optionally write a Telegram delivery receipt."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Path to SQLite alerts database")
    parser.add_argument("--event-id", type=int, help="Confirmed event ID")
    parser.add_argument("--delivery-id", help="Delivery UUID")
    parser.add_argument("--run-id", required=True, help="Unique trial identifier")
    parser.add_argument("--source-sha", help="Git commit SHA")
    parser.add_argument("--checkpoint-sha256", help="Detector checkpoint SHA-256")
    parser.add_argument("--event-origin", default="APPROVED_VIDEO_PLAYBACK")
    parser.add_argument("--phone-received-utc", help="Device receipt timestamp (aware ISO 8601)")
    parser.add_argument("--photo-received", choices=("true", "false"), help="Whether photo arrived on phone")
    parser.add_argument("--photo-evidence", type=Path, help="Path to redacted phone screenshot")
    parser.add_argument("--recording-evidence", type=Path, help="Path to synchronized recording")
    parser.add_argument("--timestamp-evidence-source", help="Clock/recording source description")
    parser.add_argument("--clock-offset-ms", type=float, help="Measured clock offset in ms")
    parser.add_argument("--timing-uncertainty-ms", type=float, help="Timing uncertainty in ms")
    parser.add_argument("--reviewer-confirmation", action="store_true")
    parser.add_argument("--output", type=Path, help="Output JSON path")
    args = parser.parse_args()

    photo_flag: Optional[bool] = None
    if args.photo_received == "true":
        photo_flag = True
    elif args.photo_received == "false":
        photo_flag = False

    receipt = collect_receipt_from_db(
        args.db,
        event_id=args.event_id,
        delivery_id=args.delivery_id,
        run_id=args.run_id,
        source_sha=args.source_sha,
        checkpoint_sha256=args.checkpoint_sha256,
        event_origin=args.event_origin,
        phone_received_timestamp_utc=args.phone_received_utc,
        photo_received=photo_flag,
        photo_evidence_path=args.photo_evidence,
        recording_evidence_path=args.recording_evidence,
        timestamp_evidence_source=args.timestamp_evidence_source,
        clock_offset_ms=args.clock_offset_ms,
        timing_uncertainty_ms=args.timing_uncertainty_ms,
        reviewer_confirmation=args.reviewer_confirmation,
    )

    serialized = json.dumps(receipt, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
        LOGGER.info("Wrote Telegram receipt %s (%s)", args.output.name, receipt["acceptance_status"])
    else:
        print(serialized)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

