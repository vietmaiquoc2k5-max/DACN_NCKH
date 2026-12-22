from contextlib import closing
from io import BytesIO
import sqlite3
from zipfile import ZipFile

from openpyxl import load_workbook
import pytest

from src.web_access import Accounts, PAGES, ROLES, local_peer
from src.station_backup import snapshot, restore_copy
from src.incident_reports import excel_report, pdf_report, summary


def test_bootstrap_permissions_expiry_and_disabled_user(tmp_path):
    store = Accounts(tmp_path / "auth.db")
    assert local_peer("127.0.0.1") and local_peer("::1") and not local_peer(None)
    assert not local_peer("0.0.0.0")
    assert store.role(None, True) == "admin" and not store.role(None, False)
    secret = "temporary-password"
    with pytest.raises(PermissionError):
        store.save(None, False, "first", secret, "admin")
    store.save(None, True, "first", secret, "admin")
    assert not store.role(None, True)
    token = store.login("FIRST", secret)
    assert store.role(token, True) == "admin"
    assert not store.role((*token[:2], 0), True)
    with pytest.raises(ValueError):
        store.save(token, True, "first", "", "admin", False, editing=True)
    store.save(token, True, "second", secret, "manager")
    limited = store.login("second", secret)
    assert store.role(limited, False) == "manager"
    assert ROLES == {"admin": "Admin", "manager": "Quản lý"}
    assert PAGES["manager"] == ("Tổng quan", "Giám sát camera", "Cảnh báo & lịch sử")
    with pytest.raises(PermissionError):
        store.save(limited, False, "third", secret, "admin")
    store.save(token, True, "second", "", "manager", False, editing=True)
    assert not store.role(limited, True) and not store.login("second", secret)
    assert secret not in repr(store.history())


@pytest.mark.parametrize("retired", ["viewer", "operator"])
def test_retired_role_requires_explicit_reassignment(tmp_path, retired):
    store = Accounts(tmp_path / "users.db")
    password = "temporary-password"
    store.save(None, True, "owner", password, "admin")
    owner = store.login("owner", password)
    with pytest.raises(ValueError):
        store.save(owner, True, "legacy", password, retired)
    store.save(owner, True, "legacy", password, "manager")
    old_session = store.login("legacy", password)
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE fw_users SET role=? WHERE name='legacy'", (retired,))
    assert not store.role(old_session, True)
    assert not store.login("legacy", password)
    store.save(owner, True, "legacy", "", "manager", editing=True)
    assert not store.role(old_session, True)
    assert store.role(store.login("legacy", password), False) == "manager"


def test_login_throttling(tmp_path):
    store = Accounts(tmp_path / "auth.db")
    store.save(None, True, "first", "temporary-password", "admin")
    for _ in range(5):
        assert store.login("first", "wrong") is None
    assert store.login("first", "temporary-password") is None


def test_online_snapshot_wal_and_isolated_restore(tmp_path):
    db = tmp_path / "source.db"
    root = tmp_path / "alerts"
    clips = root / "clips" / db.name
    clips.mkdir(parents=True)
    pic = root / "alert_CAM01.jpg"
    pic.write_bytes(b"image")
    (clips / "1.webm").write_bytes(b"video")
    unrelated = tmp_path / "alert_other.jpg"
    unrelated.write_bytes(b"private")
    with closing(sqlite3.connect(db)) as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("CREATE TABLE alert_logs(id integer primary key,image_path text)")
        con.execute("CREATE TABLE incident_followup(incident integer,clip text)")
        con.execute("INSERT INTO incident_followup VALUES(1,'ready')")
        con.executemany("INSERT INTO alert_logs VALUES(?,?)", [(1, str(pic)), (2, str(unrelated))])
        con.commit()
        archive, manifest = snapshot(db, root, tmp_path / "backups")
        assert manifest["files"] == 2 and manifest["missing"] == ["image:2"]
        assert con.execute("SELECT image_path FROM alert_logs WHERE id=1").fetchone()[0] == str(pic)
    with ZipFile(archive) as package:
        assert "alerts/alert_other.jpg" not in package.namelist()
    destination = tmp_path / "restore"
    restore_copy(archive, destination)
    assert (destination / "alerts/clips/alerts.db/1.webm").read_bytes() == b"video"
    assert (destination / "alerts/alert_CAM01.jpg").read_bytes() == b"image"
    with closing(sqlite3.connect(destination / "alerts.db")) as con:
        assert con.execute("SELECT image_path FROM alert_logs WHERE id=1").fetchone()[0] == "alerts/alert_CAM01.jpg"
    with pytest.raises(FileExistsError):
        restore_copy(archive, destination)


def test_report_integrity():
    events = [dict(id=i, incident_id=1, timestamp="2026-01-01 01:00:00", camera_name="CAM-01",
                   label="KHÓI", confidence=.98, status="UNREAD", operator_note="=2+3 <kiểm tra>")
              for i in range(1, 55)]
    assert summary(events).startswith("1 hồ sơ   /   54 bản ghi")
    book = load_workbook(BytesIO(excel_report(events, "Khu vực A")))
    assert book.active.max_row == 58
    assert book.active["H5"].data_type == "s"
    assert book.active["H5"].value == "=2+3 <kiểm tra>"
    assert book.active["F5"].value == .98
    pdf = pdf_report(events, "Khói & lửa")
    assert pdf.startswith(b"%PDF-") and pdf.count(b"/Type /Page") >= 3

