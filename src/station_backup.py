"""Online SQLite snapshots and optional local incident evidence, never model files."""
from contextlib import closing
from datetime import datetime
import json
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED


def validate(db):
    if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite không vượt qua kiểm tra toàn vẹn.")
    db.execute("SELECT id, image_path FROM alert_logs LIMIT 1")


def snapshot(database, alerts_dir, destination, evidence=True):
    source = Path(database).resolve(strict=True)
    root = Path(alerts_dir).resolve()
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    name = datetime.now().strftime("FireWatch_%Y%m%d_%H%M%S_%f.zip")
    result = destination / name
    with TemporaryDirectory(dir=destination) as folder:
        db_file = Path(folder) / "alerts.db"
        archive = Path(folder) / "pending.zip"
        files = {}
        missing = []
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src, closing(sqlite3.connect(db_file)) as db:
            src.backup(db, pages=256, sleep=.05)
            validate(db)
            db.execute("PRAGMA journal_mode=DELETE")
            if evidence:
                for key, raw in db.execute("SELECT id,image_path FROM alert_logs WHERE image_path IS NOT NULL AND image_path<>''"):
                    path = Path(raw)
                    if (path.is_file() and not path.is_symlink() and path.resolve().parent == root
                            and re.fullmatch(r"alert_[\w.-]+\.jpg", path.name)):
                        files["alerts/" + path.name] = path
                        db.execute("UPDATE alert_logs SET image_path=? WHERE id=?", ("alerts/" + path.name, key))
                    else:
                        missing.append(f"image:{key}")
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='incident_followup'").fetchone():
                    for (key,) in db.execute("SELECT incident FROM incident_followup WHERE clip='ready'"):
                        path = root / "clips" / source.name / f"{key}.webm"
                        if path.is_file() and path.resolve() == path:
                            files[f"alerts/clips/alerts.db/{key}.webm"] = path
                        else:
                            missing.append(f"clip:{key}")
                db.commit()
            total = db.execute("SELECT count(*) FROM alert_logs").fetchone()[0]
        info = {"version": 1, "events": total, "evidence_requested": evidence,
                "files": len(files), "missing": missing}
        with ZipFile(archive, "x", compression=ZIP_DEFLATED) as out:
            out.write(db_file, "alerts.db")
            for member, path in files.items():
                out.write(path, member, compress_type=ZIP_STORED)
            out.writestr("manifest.json", json.dumps(info))
        with ZipFile(archive) as check:
            if check.testzip():
                raise ValueError("Không xác minh được tệp ZIP.")
        archive.rename(result)
    return result, info


def restore_copy(archive, target):
    """Extract a trusted local snapshot into a new directory, never replace the running station."""
    import shutil
    target = Path(target)
    if target.exists():
        raise FileExistsError("Chọn thư mục mới để tránh ghi đè dữ liệu.")
    with ZipFile(archive) as package, TemporaryDirectory(dir=target.parent) as tmp:
        manifest = json.loads(package.read("manifest.json"))
        if manifest.get("version") != 1:
            raise ValueError("Phiên bản bản sao không được hỗ trợ.")
        staging = Path(tmp) / "station"
        staging.mkdir()
        for member in package.namelist():
            if member == "manifest.json":
                continue
            if not re.fullmatch(r"alerts\.db|alerts/alert_[\w.-]+\.jpg|alerts/clips/alerts\.db/\d+\.webm", member):
                raise ValueError("Tệp ngoài phạm vi bản sao.")
            path = staging / member
            path.parent.mkdir(parents=True, exist_ok=True)
            with package.open(member) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst)
        with closing(sqlite3.connect((staging / "alerts.db").resolve().as_uri() + "?mode=ro", uri=True)) as db:
            validate(db)
            if db.execute("SELECT count(*) FROM alert_logs").fetchone()[0] != manifest["events"]:
                raise ValueError("Số sự kiện không khớp bản sao.")
        try:
            staging.rename(target)
        except PermissionError:
            # Some Windows filesystems allow creating files but deny moving directories.
            # copytree requires a new destination and cannot overwrite an existing station.
            shutil.copytree(staging, target)
    return manifest

