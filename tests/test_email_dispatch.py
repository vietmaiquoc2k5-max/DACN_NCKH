"""Exercise the separate email command with no external connection."""
import smtplib
import sqlite3
from unittest.mock import MagicMock

import pytest

from scripts.dispatch_email import dispatch, message


@pytest.fixture
def mail(tmp_path):
    with sqlite3.connect(tmp_path / "db") as db:
        db.execute("CREATE TABLE alert_logs (id,camera_name,label,confidence,image_path,event_confirmed_at,event_state,is_demo)")
        db.execute("INSERT INTO alert_logs VALUES (1,'CAM-01','FIRE',.9,'alerts/a.jpg','fixture','CONFIRMED',0)")
    root = tmp_path / "alerts"
    root.mkdir()
    (root / "a.jpg").write_bytes(b"\xff\xd8\xff\xd9")
    return message(tmp_path / "db", 1, root, "sender@example.invalid", "to@example.invalid")


def test_disabled_and_demo(mail, tmp_path, monkeypatch):
    monkeypatch.delenv("FIREWATCH_SMTP_ENABLED", raising=False)
    with pytest.raises(PermissionError):
        dispatch(mail, tmp_path / "ledger", authorized=True)
    with sqlite3.connect(tmp_path / "db") as db:
        db.execute("UPDATE alert_logs SET is_demo=1")
    with pytest.raises(ValueError):
        message(tmp_path / "db", 1, tmp_path / "alerts", "a@example.invalid", "b@example.invalid")


@pytest.mark.parametrize("error,status,count", [
    (smtplib.SMTPDataError(451, b"later"), "SMTP_ACCEPTED", 2),
    (smtplib.SMTPDataError(550, b"no"), "REFUSED", 1),
    (TimeoutError(), "UNKNOWN", 1),
])
def test_delivery(mail, tmp_path, monkeypatch, error, status, count):
    for name in ("ENABLED", "HOST", "USER", "PASSWORD"):
        monkeypatch.setenv("FIREWATCH_SMTP_"+name, "1")
    client = MagicMock()
    monkeypatch.setattr(smtplib, "SMTP_SSL", client)
    monkeypatch.setattr("scripts.dispatch_email.time.sleep", lambda _: None)
    send = client.return_value.__enter__.return_value.send_message
    send.side_effect = [error, {}]
    ledger = tmp_path / "ledger"
    with pytest.raises(PermissionError):
        dispatch(mail, ledger)
    assert dispatch(mail, ledger, authorized=True) == status
    assert dispatch(mail, ledger, authorized=True) == "DUPLICATE"
    assert send.call_count == count
    assert len(list(mail.iter_attachments())) == 1
    assert client.call_args.kwargs["timeout"] == 8
