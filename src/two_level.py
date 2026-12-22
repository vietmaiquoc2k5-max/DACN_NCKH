"""Station-owned scheduler and durable requests for supplementary FireWatch alerts."""
from contextlib import closing
import logging
import hashlib
import sqlite3
import threading
import time

from .two_level_store import TwoLevelStore
from .voice_audio import prepare
from .voice_policy import WORDS
from .voice_dispatcher import _DEVICE

LOG = logging.getLogger(__name__)
DDL = """
CREATE TABLE IF NOT EXISTS fw_approvals(
 id INTEGER PRIMARY KEY, actor TEXT, approved REAL, document BLOB, sha256 TEXT, assets TEXT);
CREATE TABLE IF NOT EXISTS fw_cases(
 incident INTEGER PRIMARY KEY, mode TEXT NOT NULL, telegram INTEGER NOT NULL,
 closed REAL, closed_by TEXT);
CREATE TABLE IF NOT EXISTS fw_outbox(
 incident INTEGER, channel TEXT, status TEXT DEFAULT 'READY', changed REAL,
 detail TEXT DEFAULT '', PRIMARY KEY(incident,channel));
CREATE INDEX IF NOT EXISTS fw_ready ON fw_outbox(status,channel);
CREATE TRIGGER IF NOT EXISTS fw_decision AFTER UPDATE ON two_level_incidents
WHEN OLD.state='PENDING' AND EXISTS(SELECT 1 FROM fw_cases WHERE incident=NEW.incident_id)
BEGIN
 UPDATE alert_logs SET
 status=CASE WHEN NEW.state='FALSE_ALARM' THEN 'DISMISSED'
             WHEN NEW.escalation_source='HUMAN' THEN 'ACKNOWLEDGED'
             WHEN NEW.received_by IS NOT NULL THEN 'RECEIVED' ELSE status END,
 received_by=NEW.received_by, received_at=datetime(NEW.received_at,'unixepoch'),
 dismissal_reason=NEW.reason,
 dismissed_at=CASE WHEN NEW.state='FALSE_ALARM' THEN datetime(NEW.decision_at,'unixepoch') END,
 acknowledged_at=CASE WHEN NEW.escalation_source='HUMAN' THEN datetime(NEW.decision_at,'unixepoch') END,
 action_taken=coalesce(NEW.escalation_source,CASE WHEN NEW.state='PENDING' THEN 'RECEIVED' ELSE NEW.state END)
 WHERE incident_id=NEW.incident_id;
 INSERT INTO fw_outbox(incident,channel,changed)
 SELECT NEW.incident_id,channel,NEW.decision_at FROM
 (SELECT 'audio' channel UNION ALL SELECT 'telegram' UNION ALL SELECT 'push')
 WHERE NEW.state='ESCALATED';
END;
"""
SELECT = """SELECT a.*,s.state,s.created,s.deadline,s.escalation_source,c.mode,c.telegram,c.closed
 FROM fw_cases c JOIN two_level_incidents s ON c.incident=s.incident_id
 JOIN alert_logs a ON a.id=c.incident """


class StationClock:
    def __init__(self):
        self.offset = time.time() - time.monotonic()

    def __call__(self):
        return self.offset + time.monotonic()


class TwoLevel:
    def __init__(self, manager):
        self.manager = manager
        self.clock = StationClock()
        self.store = TwoLevelStore(manager.event_db.db_path, self.clock)
        self._mode = "ALERT"
        self.error = ""
        self.stop = threading.Event()
        self.bell = threading.Event()
        self.audio_lock = threading.Lock()
        self.audio_cancel = threading.Event()
        self.playing = {}
        self.silenced_until = {}
        self.threads = []
        with closing(self.store._connect()) as db:
            db.executescript(DDL)
            db.execute("""UPDATE fw_outbox SET status=CASE WHEN channel='audio' THEN 'UNKNOWN'
                        ELSE 'READY' END,detail='INTERRUPTED' WHERE status='SENDING'""")
            # A backwards jump across restart cannot extend a ten-second window indefinitely.
            now = self.clock()
            db.execute("""UPDATE two_level_incidents SET deadline=? WHERE state='PENDING'
                        AND created>? AND incident_id IN (SELECT incident FROM fw_cases)""", (now, now))
            pending = db.execute("""SELECT 1 FROM two_level_incidents WHERE state='PENDING'
                                  UNION ALL SELECT 1 FROM fw_outbox WHERE status='READY' LIMIT 1""").fetchone()
        self.lock = threading.Lock()
        if pending:
            self.start()

    @property
    def mode(self):
        settings = self.manager.voice.settings
        if self._mode == "LIVE" and not (settings.enabled and settings.approved and settings.auto_operational_playback):
            return "ALERT"
        return self._mode

    def start(self):
        with self.lock:
            if self.threads or self.stop.is_set():
                return
            for name, fn in (("timer", self.tick), ("audio", self.audio), ("network", self.network),
                             ("operator", self.notify)):
                t = threading.Thread(target=self.loop, args=(name, fn), daemon=True, name="fw-"+name)
                self.threads.append(t)
                t.start()

    def loop(self, name, fn):
        while not self.stop.is_set():
            try:
                fn()
            except Exception as exc:
                self.error = name + "/" + type(exc).__name__
                LOG.exception("Two-level %s", name)
                self.stop.wait(.5)

    def close(self):
        self.stop.set()
        self.silence()
        self.bell.set()
        for t in self.threads:
            t.join(3)

    def silence(self, camera=None):
        """Stop playback and suppress already detected incidents, including late DB writes."""
        with self.audio_lock:
            self.silenced_until[camera] = self.clock()
            if camera is None:
                self.bell.clear()
                self.playing.clear()
            else:
                self.playing = {k: cid for k, cid in self.playing.items() if cid != camera}
            if not self.playing:
                self.audio_cancel.set()

    def _audible(self, row):
        return row["created"] > max(self.silenced_until.get(None, 0),
                                    self.silenced_until.get(row["camera_name"], 0))

    def stop_audio(self, session):
        actor = self.authorize(session)
        self.silence()
        self.manager.voice.silence()
        self.manager.alert_manager.silence_current()
        self.manager.web_accounts.audit(actor, "two_level.silence", "current")

    def authorize(self, session, admin=False):
        accounts = getattr(self.manager, "web_accounts", None)
        role = accounts.role(session, False) if accounts else None
        if role != "admin" and (admin or role != "manager"):
            if accounts:
                accounts.audit(session[0] if role else "anonymous", "two_level.denied", "admin" if admin else "decision")
            raise PermissionError("Cần đăng nhập với quyền phù hợp.")
        return session[0]

    def configure(self, session, mode, evidence=b""):
        actor = self.authorize(session, True)
        if mode not in ("DRILL", "ALERT", "LIVE"):
            raise ValueError("MODE")
        reference = ""
        if mode == "LIVE":
            from .voice_audio import MANIFEST
            opts = self.manager.voice.settings
            if not (opts.enabled and opts.approved and opts.auto_operational_playback
                    and isinstance(evidence, bytes) and 0 < len(evidence) <= 8*1024**2 and evidence.strip()):
                raise PermissionError("Cần duyệt loa tự động và hồ sơ nghiệm thu.")
            prepare(tuple(WORDS))
            reference = hashlib.sha256(evidence).hexdigest()
            with closing(self.store._connect()) as db:
                db.execute("""INSERT INTO fw_approvals(actor,approved,document,sha256,assets)
                              VALUES(?,?,?,?,?)""", (actor, self.clock(), evidence, reference, MANIFEST))
        self.manager.web_accounts.audit(actor, "two_level.mode", mode + " " + reference)
        self._mode = mode
        self.start()

    def register(self, db, key, ticket):
        db.execute("INSERT INTO fw_cases(incident,mode,telegram) VALUES(?,?,?)",
                   (key, ticket.mode, ticket.telegram))
        self.store.create_in(db, key, ticket.confirmed)

    def confirm_detection(self, db, key, sighting, label):
        """Promote under the same write lock as the verified frame and outbox."""
        if not db.execute("SELECT 1 FROM two_level_incidents WHERE incident_id=? AND state='PENDING'",
                          (key,)).fetchone():
            return
        if key != sighting:
            db.execute("""UPDATE alert_logs AS parent SET (label,confidence,image_path,alert_level,event_state,event_confirmed_at)=
                (SELECT label,confidence,COALESCE(NULLIF(image_path,''),parent.image_path),alert_level,event_state,event_confirmed_at
                 FROM alert_logs WHERE id=?) WHERE id=?""", (sighting, key))
        now = self.clock()
        self.store._escalate(db, key, now, "AUTO", "system")
        self.store._audit(db, key, now, "system", f"{label}_VERIFIED")

    def notify(self):
        if self.bell.wait(.25) and not self.stop.is_set():
            self.bell.clear()
            if not self.manager.settings.mute_audio:
                self.manager.alert_manager.operator_tone()

    def tick(self):
        if self.stop.wait(.05):
            return
        with closing(self.store._connect()) as db:
            due = db.execute("""SELECT 1 FROM two_level_incidents WHERE state='PENDING'
                                AND deadline<=? LIMIT 1""", (self.clock(),)).fetchone()
        if due:
            self.store.escalate_due()

    def decide(self, session, key, action, reason=""):
        actor = self.authorize(session)
        with closing(self.store._connect()) as db:
            if not db.execute("SELECT 1 FROM fw_cases WHERE incident=? AND closed IS NULL", (key,)).fetchone():
                raise KeyError(key)
        if action == "FALSE_ALARM" and (not isinstance(reason, str) or not reason.strip() or len(reason) > 500):
            raise ValueError("Nhập lý do báo giả từ 1 đến 500 ký tự.")
        return self.store.decide(key, action, actor, reason)

    def finish(self, session, key):
        actor = self.authorize(session, True)
        with closing(self.store._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            now = self.clock()
            if not db.execute("""UPDATE fw_cases SET closed=?,closed_by=? WHERE incident=? AND closed IS NULL
                  AND incident IN (SELECT incident_id FROM two_level_incidents WHERE state='ESCALATED')""",
                              (now, actor, key)).rowcount:
                raise ValueError("Hồ sơ không còn mở ở cấp 2.")
            self.store._audit(db, key, now, actor, "CLOSED")
            db.execute("UPDATE fw_outbox SET status='CANCELLED' WHERE incident=? AND status='READY' AND channel='audio'", (key,))
            db.commit()
        with self.audio_lock:
            if self.playing.pop(key, None) is not None and not self.playing:
                self.audio_cancel.set()

    def active(self):
        with closing(self.store._connect()) as db:
            return [dict(r) for r in db.execute(SELECT + """WHERE c.closed IS NULL AND s.state!='FALSE_ALARM'
                ORDER BY s.deadline""")]

    def outcomes(self):
        with closing(self.store._connect()) as db:
            return [dict(r) for r in db.execute("""SELECT o.incident,o.channel,
                COALESCE(t.status,o.status) AS status,COALESCE(t.error_category,o.detail) AS detail
                FROM fw_outbox o LEFT JOIN alert_deliveries t
                ON o.channel='telegram' AND t.channel='telegram' AND t.event_id=o.incident
                ORDER BY o.changed DESC LIMIT 30""")]

    def claim(self, audio):
        with closing(self.store._connect()) as db:
            where = " WHERE o.status='READY' AND (o.channel='audio')=? ORDER BY o.changed"
            query = SELECT.replace("a.*", "o.channel,a.*") + " JOIN fw_outbox o ON o.incident=c.incident"
            if not db.execute("SELECT 1 FROM fw_outbox o" + where + " LIMIT 1", (audio,)).fetchone():
                return []
            db.execute("BEGIN IMMEDIATE")
            rows = [dict(r) for r in db.execute(query + where + " LIMIT 64", (audio,))]
            batch = []
            for row in rows:
                if batch and (not audio or row["mode"] != batch[0]["mode"]):
                    break
                age = self.clock() - row["deadline"]
                state = "EXPIRED" if age > 60 or age < -11 else "SENDING"
                if row["mode"] == "LIVE" and self.mode != "LIVE":
                    state = "HELD"
                if state == "SENDING":
                    batch.append(row)
                db.execute("UPDATE fw_outbox SET status=?,changed=? WHERE incident=? AND channel=?",
                           (state, self.clock(), row["id"], row["channel"]))
            db.commit()
            return batch

    def deliver(self, audio, callback):
        rows = self.claim(audio)
        if not rows:
            self.stop.wait(.05)
            return
        state, detail = "UNKNOWN", ""
        try:
            state, detail = callback(rows)
        except Exception as exc:
            detail = self.error = type(exc).__name__
            LOG.exception("Delivery outcome unknown")
        with closing(self.store._connect()) as db:
            db.executemany("UPDATE fw_outbox SET status=?,changed=?,detail=? WHERE incident=? AND channel=?",
                           [(state, self.clock(), detail, r["id"], r["channel"]) for r in rows])

    def network(self):
        self.deliver(False, self.send)

    def send(self, rows):
        event = rows[0]
        if event["mode"] == "DRILL" or (event["mode"] != "LIVE" and event["channel"] != "telegram"):
            return "SIMULATED", ""
        camera = event["camera_name"]
        floors = dict.fromkeys(r["detection_floor"] or "Chưa xác định tầng" for r in self.active()
                               if r["mode"] == event["mode"] and r["state"] == "ESCALATED")
        event["building_summary"] = "Cấp 2 · " + ", ".join(floors)
        if event["channel"] == "telegram":
            worker = self.manager.workers.get(camera)
            if not event["telegram"] or not worker or not worker.config.telegram_enabled:
                return "DISABLED", ""
            ok = self.manager.telegram_alerts.enqueue(event)
            sql = "SELECT status FROM alert_deliveries WHERE event_id=? AND channel='telegram'"
        else:
            ok = self.manager.notification_manager.enqueue_event(event, camera)
            sql = "SELECT status FROM notification_jobs WHERE event_id=? AND provider='webpush'"
        with closing(self.store._connect()) as db:
            result = db.execute(sql, (event["id"],)).fetchone()
        return (result[0] if result else "QUEUED" if ok else "UNAVAILABLE"), "handoff"

    def audio(self):
        self.deliver(True, self.play)

    def play(self, rows):
        from .voice_policy import two_level_message
        voice = self.manager.voice
        alarm = self.manager.alert_manager
        live = rows[0]["mode"] == "LIVE"
        if live and not (voice.settings.enabled and voice.settings.approved and voice.settings.auto_operational_playback):
            return "HELD", "VOICE_APPROVAL"
        limit = time.monotonic() + 65
        while not _DEVICE.acquire(timeout=.1):
            if self.stop.is_set() or time.monotonic() >= limit:
                return "FAILED", "DEVICE_BUSY"
        try:
            if self.stop.is_set() or (live and self.mode != "LIVE"):
                return "HELD", "STOPPED"
            with closing(self.store._connect()) as db:
                active = [dict(r) for r in db.execute(SELECT + """
                    JOIN fw_outbox o ON o.incident=c.incident AND o.channel='audio'
                    WHERE c.closed IS NULL AND s.state='ESCALATED' AND c.mode=?
                    AND o.status!='READY' ORDER BY a.id""", (rows[0]["mode"],))]
            with self.audio_lock:
                active = [r for r in active if self._audible(r)]
                ids = {r["id"] for r in rows}
                self.playing = {r["id"]: r["camera_name"] for r in active if r["id"] in ids}
                if self.stop.is_set() or not self.playing:
                    return "CANCELLED", ""
                cancel = self.audio_cancel = threading.Event()
            message = two_level_message([r["detection_floor"] for r in active], bool(rows[0]["is_demo"]))
            if alarm.mute_alarm or self.manager.settings.mute_audio:
                return "MUTED", message.text
            voice.backend.initialize()
            alarm.begin_voice(None)
            try:
                siren_error = ""
                try:
                    with open(alarm.sound_path, "rb") as f:
                        voice.backend.play(f.read(), cancel, 8, lambda: None, limit_ms=5000)
                except (OSError, ValueError) as exc:
                    siren_error = self.error = "SIREN_" + type(exc).__name__
                if not cancel.is_set():
                    voice.backend.play(prepare(message.parts), cancel, 60, lambda: None)
            finally:
                alarm.end_voice()
            if cancel.is_set():
                return "CANCELLED", "STOPPED"
            if siren_error:
                return "PARTIAL", siren_error
            return ("UNKNOWN" if self.stop.is_set() else "COMPLETED"), message.text
        finally:
            with self.audio_lock:
                self.playing.clear()
            _DEVICE.release()
