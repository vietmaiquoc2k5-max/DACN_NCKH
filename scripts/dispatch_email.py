"""Opt-in SMTP delivery for a single approved FireWatch event outside inference."""
from __future__ import annotations

import argparse
from contextlib import closing
from email.message import EmailMessage
import hashlib
import logging
import os
from pathlib import Path
import re
import smtplib
import sqlite3
import ssl
import time


def message(db: Path, event_id: int, snapshots: Path, sender: str, recipient: str) -> EmailMessage:
    """Load a confirmed non-demo snapshot from the configured directory only."""
    if any(not re.fullmatch(r"[A-Za-z0-9._+%-]+@[A-Za-z0-9.-]+", a) for a in (sender, recipient)):
        raise ValueError("Expected a single mailbox")
    with closing(sqlite3.connect(db.resolve(strict=True).as_uri()+"?mode=ro", uri=True)) as source:
        row = source.execute(
            "SELECT camera_name,label,confidence,image_path,event_confirmed_at FROM alert_logs "
            "WHERE id=? AND event_state='CONFIRMED' AND is_demo=0 AND event_confirmed_at IS NOT NULL",
            (event_id,),
        ).fetchone()
    if not row:
        raise ValueError("No eligible event")
    camera, label, confidence, filename, confirmed = row
    path = Path(filename)
    if not path.is_absolute():
        path = snapshots / path if len(path.parts) == 1 else snapshots.parent / path
    if path.resolve(strict=True).parent != snapshots.resolve(strict=True) or path.stat().st_size > 5_000_000:
        raise ValueError("Snapshot outside allowed scope")
    data = path.read_bytes()
    if not (data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9")):
        raise ValueError("Expected a JPEG snapshot")
    mail = EmailMessage()
    mail["From"], mail["To"] = sender, recipient
    mail["Subject"] = f"FireWatch #{event_id} · {camera} · {label}"
    mail.set_content(f"Camera {camera}\n{label} · {confidence:.1%}\n{confirmed}")
    mail.add_attachment(data, maintype="image", subtype="jpeg", filename="event.jpg")
    return mail


def dispatch(mail: EmailMessage, ledger: Path, *, authorized: bool = False) -> str:
    """Reserve once. Retry explicit transient rejections only, never ambiguous sends."""
    if not authorized or os.getenv("FIREWATCH_SMTP_ENABLED") != "1":
        raise PermissionError("SMTP delivery disabled")
    host, user, password = (os.environ["FIREWATCH_SMTP_"+k] for k in ("HOST", "USER", "PASSWORD"))
    key = hashlib.sha256(str([str(mail[k]) for k in ("From", "To", "Subject")] +
                             [mail.get_body().get_content()]).encode()).hexdigest()
    with closing(sqlite3.connect(ledger, isolation_level=None)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS email_delivery (id TEXT PRIMARY KEY, state TEXT)")
        if not conn.execute("INSERT OR IGNORE INTO email_delivery VALUES(?, 'IN_FLIGHT')", (key,)).rowcount:
            return "DUPLICATE"
        status = "UNKNOWN"
        for attempt in range(3):
            try:
                with smtplib.SMTP_SSL(host, 465, timeout=8, context=ssl.create_default_context()) as client:
                    client.login(user, password)
                    refused = client.send_message(mail)
                    status = "REFUSED" if refused else "SMTP_ACCEPTED"
                break
            except smtplib.SMTPResponseException as exc:
                if status == "SMTP_ACCEPTED":
                    break
                if 400 <= exc.smtp_code < 500 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                status = "REFUSED"
                break
            except OSError:
                break
        conn.execute("UPDATE email_delivery SET state=? WHERE id=?", (status, key))
        return status


def main() -> None:
    """Preview by default. Require explicit opt-in and separate delivery state."""
    parser = argparse.ArgumentParser()
    for option in ("db", "snapshots", "ledger"):
        parser.add_argument("--"+option, type=Path, required=True)
    parser.add_argument("--event", type=int, required=True)
    parser.add_argument("--send", action="store_true")
    args = parser.parse_args()
    if args.ledger.resolve() == args.db.resolve():
        parser.error("Use a separate ledger")
    mail = message(args.db, args.event, args.snapshots, os.environ["FIREWATCH_SMTP_FROM"],
                   os.environ["FIREWATCH_SMTP_TO"])
    status = dispatch(mail, args.ledger, authorized=True) if args.send else "PREVIEW_ONLY"
    logging.info("Email event %d %s", args.event, status)
    if status in ("UNKNOWN", "REFUSED"):
        raise SystemExit(1)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
