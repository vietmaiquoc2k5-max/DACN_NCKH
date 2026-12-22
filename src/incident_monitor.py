"""Local supervision, evidence buffering and escalation scheduling for FireWatch."""
from collections import deque
from contextlib import closing
from dataclasses import dataclass, field
import logging
from pathlib import Path
from queue import Empty, Full, Queue
import sqlite3
import threading
import time

import cv2
import numpy as np

from src.operations import expired_clips, retention_days, storage

LOG = logging.getLogger(__name__)
FPS = 4
PRE, POST = 10, 20


def group_events(records):
    """Keep newest evidence first. Older records without an incident remain independent."""
    groups = {}
    for item in records:
        key = item.get("incident_id") or item["id"]
        group = groups.setdefault(key, dict(item, incident_id=key, sightings=0))
        group["sightings"] += 1
        group["first_seen"] = item.get("timestamp")
    return list(groups.values())


@dataclass
class Feed:
    samples: deque = field(default_factory=lambda: deque(maxlen=PRE * FPS + 2))
    recording: dict = field(default_factory=dict)
    since: dict = field(default_factory=dict)
    previous: object = None
    stamp: float = 0
    session: object = None

    def assess(self, snap, frame, now):
        faults = {}
        if not snap["capture_healthy"] or frame is None:
            faults["Mất tín hiệu hình ảnh"] = 5
            self.previous = None
        else:
            if snap["ai_health"] != "AI_HEALTHY":
                faults["AI không trả kết quả ổn định"] = 8
            gray = cv2.cvtColor(cv2.resize(frame, (96, 54)), cv2.COLOR_BGR2GRAY)
            if gray.std() < 5 or gray.mean() < 9 or gray.mean() > 246:
                faults["Hình quá tối, quá sáng hoặc ống kính có thể bị che"] = 10
            elif cv2.Laplacian(gray, cv2.CV_64F).var() < 10:
                faults["Hình có thể bị mờ"] = 15
            if self.previous is not None and np.array_equal(gray, self.previous):
                faults["Hình có thể bị đứng"] = 30
            self.previous = gray
        self.since = {name: self.since.get(name, now) for name in faults}
        return tuple(name for name, delay in faults.items() if now - self.since[name] >= delay)

    def sample(self, frame, stamp):
        if frame is None or stamp <= self.stamp:
            return
        self.stamp = stamp
        h, w = frame.shape[:2]
        if w > 640:
            frame = cv2.resize(frame, (640, max(2, round(h * 640 / w))))
        ok, data = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 78])
        if ok:
            sample = (stamp, data)
            self.samples.append(sample)
            for end, frames in self.recording.values():
                if stamp <= end:
                    frames.append(sample)

    def begin(self, key, now):
        frames = [item for item in self.samples if now - PRE <= item[0] <= now + POST]
        self.recording[key] = (now + POST, frames)


def save_clip(path, samples):
    """Resample using actual capture times. Never stretch a short recording to 30 seconds."""
    if not samples:
        raise ValueError("No captured frames")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".part.webm")
    first = cv2.imdecode(samples[0][1], cv2.IMREAD_COLOR)
    size = (first.shape[1] // 2 * 2, first.shape[0] // 2 * 2)
    writer = cv2.VideoWriter(str(temp), cv2.VideoWriter_fourcc(*"VP80"), FPS, size)
    try:
        if not writer.isOpened():
            raise RuntimeError("OpenCV VP8 encoder unavailable")
        i = 0
        for n in range(round((samples[-1][0] - samples[0][0]) * FPS) + 1):
            t = samples[0][0] + n / FPS
            while i + 1 < len(samples) and samples[i + 1][0] <= t:
                i += 1
            if t - samples[i][0] > 1:
                frame = np.zeros_like(first)
                cv2.putText(frame, "NO SIGNAL", (8, size[1] // 2), cv2.FONT_HERSHEY_SIMPLEX,
                            0.6, (255, 255, 255), 1)
            else:
                frame = cv2.imdecode(samples[i][1], cv2.IMREAD_COLOR)
            writer.write(cv2.resize(frame, size))
    finally:
        writer.release()
    if temp.stat().st_size < 100:
        raise OSError("Empty video")
    temp.replace(path)


class IncidentMonitor:
    def __init__(self, manager):
        self.manager = manager
        self.db = manager.event_db.db_path
        self.folder = Path(manager.alert_manager.alerts_dir) / "clips" / Path(self.db).name
        self.feeds = {}
        self.faults = {}
        self.notices = {}
        self.stalls = {}
        self.last_restart = {}
        self.disk_warning = ""
        self.last_cleanup = None
        self.pending_clips = set()
        self.jobs = Queue(maxsize=32)
        self.events = Queue(maxsize=24)
        self.alert_error = ""
        self.writes = Queue(maxsize=16)
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.threads = []
        self.delay = manager.telegram_alerts.escalation_delay
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS incident_followup (
                incident INTEGER PRIMARY KEY, due REAL, clip TEXT, forwarded INTEGER DEFAULT 0)""")
            pending = db.execute("SELECT 1 FROM incident_followup WHERE due IS NOT NULL AND forwarded=0 LIMIT 1").fetchone()
        if pending and self.delay:
            self.start()

    def start(self):
        with self.lock:
            if self.threads or self.stop.is_set():
                return
            for target in (self._writer, self._run, self._maintenance, self._process_events):
                thread = threading.Thread(target=target, daemon=True, name="firewatch-" + target.__name__)
                self.threads.append(thread)
                thread.start()

    def close(self):
        if self.stop.is_set():
            return
        # Workers have stopped producing events. Drain accepted events before closing delivery.
        if self.threads:
            self.events.put(None)
            self.threads[3].join()
        self.stop.set()
        if self.threads:
            self.threads[2].join(timeout=12)
            self.threads[1].join(timeout=5)
            self.writes.put(None)
            self.threads[0].join(timeout=15)

    def submit(self, callback, *args):
        self.start()
        if getattr(self, "two_level", None):
            self.two_level.start()
        # Apply backpressure only after the immediate audio decision, never drop confirmed events.
        self.events.put((callback, args))

    def try_notice(self, callback, *args):
        self.start()
        try:
            self.events.put_nowait((callback, args))
            return True
        except Full:
            return False

    def _process_events(self):
        while True:
            job = self.events.get()
            try:
                if job is None:
                    return
                callback, args = job
                callback(*args)
            except Exception:
                self.alert_error = "Lỗi xử lý cảnh báo nền. Kiểm tra ổ lưu, cơ sở dữ liệu và nhật ký."
                LOG.exception("Alert processing failed")
            finally:
                self.events.task_done()

    def event(self, worker, event, *, detected=None, session=None, config=None):
        key = event["id"]
        now = detected if detected is not None else time.monotonic()
        voice = getattr(self.manager, "voice", None)
        managed = getattr(self, "two_level", None)
        if voice and not managed:
            try:
                voice.observe(event, now)
            except Exception:
                LOG.exception("Voice coordination unavailable for %s", key)
        config = config or worker.config
        session = session if session is not None else worker.thread
        forward = (not managed and self.delay and config.telegram_enabled and not event["is_demo"]
                   and self.manager.telegram_alerts.enabled)
        due = (time.time() - (time.monotonic() - now) + self.delay
               if forward and self.manager.telegram_alerts.escalation_chat else None)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("INSERT OR IGNORE INTO incident_followup(incident,due,clip) VALUES(?,?,'pending')", (key, due))
        try:
            self.pending_clips.add(key)
            self.jobs.put_nowait((config.cam_id, session, key, now))
        except Full:
            self._clip_status(key, "failed")

    def is_recording(self, key):
        return key in self.pending_clips

    def _clip_status(self, key, state):
        self.pending_clips.discard(key)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE incident_followup SET clip=? WHERE incident=?", (state, key))

    def detail(self, key):
        with closing(sqlite3.connect(self.db)) as db:
            return db.execute("""SELECT f.clip,f.due,d.status FROM incident_followup f
                LEFT JOIN alert_deliveries d ON d.event_id=f.incident AND d.channel='escalation'
                WHERE f.incident=?""", (key,)).fetchone()

    def escalate(self, now):
        dispatcher = self.manager.telegram_alerts
        if not (self.delay and dispatcher.escalation_chat and dispatcher.configured
                and dispatcher.service_credentials_tested):
            return
        with closing(sqlite3.connect(self.db)) as db, db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT a.* FROM incident_followup f JOIN alert_logs a ON a.id=f.incident
                WHERE f.forwarded=0 AND f.due<=? AND a.is_demo=0 AND a.status='UNREAD'
                ORDER BY f.due""", (now,)).fetchall()
            for row in rows:
                worker = self.manager.workers.get(row["camera_name"])
                if worker and worker.config.telegram_enabled:
                    dispatcher.enqueue(dict(row), escalation=True)
                    db.execute("""UPDATE incident_followup SET forwarded=1 WHERE incident=? AND EXISTS
                        (SELECT 1 FROM alert_deliveries WHERE event_id=? AND channel='escalation')""",
                               (row["id"], row["id"]))
                    db.commit()

    def _flush(self, feed, now):
        for key, (end, samples) in list(feed.recording.items()):
            if now >= end:
                del feed.recording[key]
                try:
                    self.writes.put_nowait((key, samples))
                except Full:
                    self._clip_status(key, "failed")

    def _writer(self):
        while True:
            job = self.writes.get()
            if job is None:
                return
            key, samples = job
            try:
                save_clip(self.folder / f"{key}.webm", samples)
                self._clip_status(key, "ready")
            except Exception:
                LOG.exception("Cannot save incident clip %s", key)
                try:
                    self._clip_status(key, "failed")
                except sqlite3.Error:
                    LOG.exception("Cannot update clip state")

    def tick(self, now):
        faults = {}
        while True:
            try:
                cid, session, key, stamp = self.jobs.get_nowait()
            except Empty:
                break
            feed = self.feeds.setdefault(cid, Feed(session=session))
            if feed.session is session:
                feed.begin(key, stamp)
            else:
                self._clip_status(key, "failed")
        for cid, worker in self.manager.workers.copy().items():
            if not worker.running and worker.status not in ("ERROR", "RECONNECTING"):
                continue
            if worker.paused:
                continue
            feed = self.feeds.get(cid)
            if not feed or feed.session is not worker.thread:
                if feed:
                    self._flush(feed, float("inf"))
                feed = self.feeds[cid] = Feed(session=worker.thread)
            snap = worker.get_snapshot()
            with worker.lock:
                frame, stamp = worker.latest_raw_bgr, worker.latest_capture_monotonic
            if worker.config.source_type != "VIDEO_TEST":
                problems = feed.assess(snap, frame, now)
                if problems:
                    faults[cid] = problems
            if snap["capture_healthy"]:
                feed.sample(frame, stamp)
            self._flush(feed, now)
        for cid, feed in list(self.feeds.items()):
            worker = self.manager.workers.get(cid)
            if not worker or (not worker.running and worker.status not in ("ERROR", "RECONNECTING")):
                self._flush(feed, float("inf"))
                del self.feeds[cid]
            elif worker.paused:
                self._flush(feed, now)
        if faults != self.faults:
            for cid in self.faults.keys() | faults.keys():
                if faults.get(cid) != self.faults.get(cid):
                    self.manager.add_log(f"{cid} · " + ", ".join(faults.get(cid, ("Hết cảnh báo kỹ thuật",))))
            self.faults = faults

    def notify_faults(self, now):
        """One notification per change. Require stable recovery, not just manual stop."""
        for cid in self.faults.keys() | self.notices.keys():
            worker = self.manager.workers.get(cid)
            if (not worker or worker.config.source_type == "VIDEO_TEST" or not worker.config.telegram_enabled
                    or worker.paused or (not worker.running and worker.status not in ("ERROR", "RECONNECTING"))):
                self.notices.pop(cid, None)
                continue
            old, sent_at = self.notices.get(cid, ((), -float("inf")))
            reasons = self.faults.get(cid, ())
            # A camera or AI outage must not wait behind a lens-quality advisory.
            critical = ("Mất tín hiệu hình ảnh", "AI không trả kết quả ổn định")
            urgent = any(reason in reasons and reason not in old for reason in critical)
            if reasons == old or (not urgent and now - sent_at < 60):
                continue
            if not reasons:
                snap = worker.get_snapshot()
                if not snap["capture_healthy"] or snap["ai_health"] != "AI_HEALTHY":
                    continue
            if self.manager.telegram_alerts.enqueue_equipment(cid, reasons):
                self.notices[cid] = (reasons, now)

    def recover_ai(self, now):
        for cid, worker in self.manager.workers.copy().items():
            if (not worker.running or worker.paused or not worker.config.auto_reconnect
                    or worker.config.source_type == "VIDEO_TEST"):
                self.stalls.pop(cid, None)
                continue
            snap = worker.get_snapshot()
            if snap["ai_health"] != "AI_STALLED" or not snap["capture_healthy"]:
                self.stalls.pop(cid, None)
                continue
            if (now - self.stalls.setdefault(cid, now) < 60
                    or now - self.last_restart.get(cid, -float("inf")) < 600
                    or self.pending_clips):
                continue
            with worker.lifecycle_lock:
                if (self.stop.is_set() or worker.stop_event.is_set() or not worker.running
                        or worker.paused or worker.get_snapshot()["ai_health"] != "AI_STALLED"):
                    continue
                self.last_restart[cid] = now
                self.stalls.pop(cid, None)
                self.manager.add_log(f"{cid} · AI không phản hồi 60 giây, khởi động lại luồng.")
                worker.reconnect()

    def _maintenance(self):
        next_check = next_cleanup = 0
        while not self.stop.wait(2):
            now = time.monotonic()
            try:
                self.notify_faults(now)
                self.recover_ai(now)
            except Exception:
                LOG.exception("Camera maintenance failed")
            try:
                if now >= next_check:
                    next_check = now + 60
                    free, low = storage(self.folder)
                    self.disk_warning = f"Ổ lưu video chỉ còn {free:.1f} GB trống." if low else ""
                if now >= next_cleanup and retention_days():
                    next_cleanup = now + 3600
                    self.last_cleanup = expired_clips(self, retention_days(), remove=True)
                    if self.last_cleanup[0]:
                        self.manager.add_log(f"Đã dọn {self.last_cleanup[0]} video hết hạn.")
            except (OSError, sqlite3.Error):
                self.disk_warning = "Không kiểm tra hoặc dọn được ổ lưu video."
                LOG.exception("Clip maintenance failed")

    def _run(self):
        check = 0
        while not self.stop.is_set():
            now = time.monotonic()
            try:
                self.tick(now)
                if now >= check:
                    check = now + 2
                    self.escalate(time.time())
            except Exception:
                LOG.exception("Incident supervision error")
            self.stop.wait(max(.01, 1 / FPS - (time.monotonic() - now)))
        self.tick(time.monotonic())
        for feed in self.feeds.values():
            self._flush(feed, float("inf"))

