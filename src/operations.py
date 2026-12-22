"""Read-only diagnostics and opt-in maintenance for the web station."""
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time

try:
    import psutil
except ImportError:
    psutil = None

GIB = 1024 ** 3


def save_startup(manager, cameras):
    with closing(sqlite3.connect(manager.event_db.db_path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS station_startup(camera TEXT PRIMARY KEY)")
        db.execute("DELETE FROM station_startup")
        db.executemany("INSERT INTO station_startup VALUES(?)", [(cid,) for cid in set(cameras)])


def startup_cameras(manager):
    """Explicit allow-list only, once at station creation, never per browser session."""
    requested = {x.strip() for x in os.getenv("FIREWATCH_START_CAMERAS", "").split(",") if x.strip()}
    if getattr(manager, "event_db", None):
        with closing(sqlite3.connect(manager.event_db.db_path)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='station_startup'").fetchone():
                requested.update(row[0] for row in db.execute("SELECT camera FROM station_startup"))
    return [cid for cid, worker in manager.workers.items()
            if cid in requested and worker.config.enabled
            and worker.config.source_type in ("WEBCAM", "IP_CAMERA", "DROIDCAM")
            and (worker.config.source_type == "WEBCAM" or str(worker.config.source or "").strip())]


def retention_days():
    try:
        return max(0, int(os.getenv("FIREWATCH_CLIP_DAYS", "0")))
    except ValueError:
        return 0


def storage(folder):
    folder = Path(folder)
    while not folder.exists() and folder.parent != folder:
        folder = folder.parent
    usage = shutil.disk_usage(folder)
    return usage.free / GIB, usage.free < min(5 * GIB, usage.total * .10)


def expired_clips(monitor, days, *, remove=False):
    """Only committed, resolved incident clips owned by this database are eligible."""
    if days < 1:
        return 0, 0
    cutoff = time.time() - days * 86400
    count = size = 0
    folder = monitor.folder
    if not folder.is_dir() or folder.is_symlink() or folder.resolve() != folder.absolute():
        return 0, 0
    with closing(sqlite3.connect(monitor.db, timeout=2)) as db:
        rows = db.execute("""SELECT f.incident FROM incident_followup f
            JOIN alert_logs a ON a.id=f.incident WHERE f.clip='ready'
            AND a.recorded_at<? AND a.status IN ('ACKNOWLEDGED','DISMISSED')
            AND NOT EXISTS (SELECT 1 FROM alert_logs other
                WHERE other.incident_id=a.id AND other.status='UNREAD')""", (cutoff,)).fetchall()
        for (key,) in rows:
            path = folder / f"{int(key)}.webm"
            if path.is_symlink() or not path.is_file():
                continue
            stat = path.stat()
            if stat.st_mtime >= cutoff:
                continue
            if remove:
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    changed = db.execute("""UPDATE incident_followup SET clip='expired'
                        WHERE incident=? AND clip='ready' AND EXISTS (
                        SELECT 1 FROM alert_logs WHERE id=? AND status IN ('ACKNOWLEDGED','DISMISSED'))""",
                        (key, key))
                    if not changed.rowcount:
                        continue
                    path.unlink()
            count += 1
            size += stat.st_size
    return count, size


def resources(folder):
    free, low = storage(folder)
    data = {"free": free, "low": low, "cpu": None, "memory": None, "gpu": None}
    if psutil:
        data.update(cpu=psutil.cpu_percent(interval=.1), memory=psutil.virtual_memory().percent)
    exe = (Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/nvidia-smi.exe"
           if sys.platform == "win32" else shutil.which("nvidia-smi"))
    if exe:
        try:
            info = subprocess.run([str(exe), "--query-gpu=utilization.gpu,temperature.gpu",
                                   "--format=csv,noheader,nounits"], check=True, timeout=2,
                                  capture_output=True, text=True,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            load, temperature = map(float, info.stdout.splitlines()[0].split(","))
            data["gpu"] = f"{load:.0f}% · {temperature:.1f} °C"
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            pass
    return data


def inspect_station(manager):
    """Passive checks only. Never connect, send messages or play audio."""
    report = {}
    try:
        with closing(sqlite3.connect(manager.event_db.db_path, timeout=2)) as db:
            report["SQLite"] = db.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok"
    except sqlite3.Error:
        report["SQLite"] = False
    report["Đã nạp mô hình"] = bool(manager.detector.get_model_info()["loaded"])
    report["Tệp âm báo"] = Path(manager.alert_manager.sound_path).is_file()
    report["Dung lượng lưu video"] = not storage(manager.incidents.folder)[1]
    tg = manager.telegram_alerts
    report["Telegram đã kiểm tra và đang chạy"] = bool(
        tg.configured and tg.service_credentials_tested and tg.thread and tg.thread.is_alive())
    for snapshot in manager.get_all_snapshots():
        cid = snapshot["cam_id"]
        worker = manager.workers[cid]
        if worker.config.enabled and worker.config.source_type not in ("VIDEO_TEST", "UNASSIGNED"):
            report[f"{cid} · Hình ảnh và AI"] = bool(
                snapshot["capture_healthy"] and snapshot["ai_health"] == "AI_HEALTHY"
                and cid not in manager.incidents.faults)
    return report

