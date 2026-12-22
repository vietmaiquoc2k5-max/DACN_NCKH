"""Station-owned local voice queue. No imports of Streamlit, camera capture or Telegram."""
from collections import deque
from dataclasses import dataclass, field, replace
import logging
import sqlite3
import threading
import time
from uuid import uuid4

from .config import VoiceSettings
from .multi_floor_incident import Building, Camera, REAL, DEMO, Snapshot
from .voice_audio import LocalAudioBackend, MockAudioBackend, digest, prepare, MANIFEST
from .voice_policy import Message, WORDS, announcement, live_message, two_level_message
from .voice_store import VoiceStore

LOG = logging.getLogger(__name__)
_DEVICE = threading.Lock()


@dataclass
class Job:
    snapshot: Snapshot
    message: Message
    floors: tuple
    mode: str
    priority: int
    actor: str
    auth: str
    destination: str
    confirmed_at: str = ""
    id: str = field(default_factory=lambda: uuid4().hex)
    created: float = field(default_factory=time.time)
    queued: float = 0
    ready: float = 0
    started: float = None
    ended: float = None
    asset_hash: str = ""
    error: str = ""
    status: str = "QUEUED"
    cancel: threading.Event = field(default_factory=threading.Event)

    @property
    def key(self):
        return (self.snapshot.ids, self.snapshot.revision, self.message.kind, self.floors,
                self.message.parts, self.destination, self.mode, self.snapshot.policy)

    def interrupt(self, reason):
        self.error = reason
        self.cancel.set()


class VoiceDispatcher:
    def __init__(self, manager):
        self.manager = manager
        self.building = Building()
        self.store = VoiceStore(manager.event_db.db_path)
        self.backend = LocalAudioBackend()
        self.settings = VoiceSettings()
        self._live_ids = set()
        self.condition = threading.Condition()
        self.commands = threading.Lock()
        self.pending = []
        self.retired = deque(maxlen=128)
        self.recent = deque(maxlen=128)
        self.current = self.thread = None
        self.closed = self.drill = False
        self.error = self.db_error = ""
        self.assets = "UNCHECKED"
        self.armed_at = self.drill_at = 0
        self.siren_until = 0.0
        self._previewed = set()
        self.ready = False
        try:
            for row in self.store.restore():
                self.building.add(row)
            self.ready = True
        except sqlite3.Error as exc:
            self._db_failure(exc)

    def _db_failure(self, exc):
        self.db_error = "SQLITE_" + type(exc).__name__
        LOG.error("voice storage failure %s", self.db_error)

    def snapshot(self):
        cameras = []
        for worker in self.manager.workers.values():
            cameras.append(Camera.read(worker.get_snapshot()))
        return self.building.snapshot(cameras)

    def enable_fixture(self, backend):
        """In-process synthetic benchmark only. Cannot arm the default audio device."""
        if type(backend) is not MockAudioBackend or self.thread or self.settings.enabled:
            raise ValueError("MOCK_ONLY")
        self.backend = backend
        self.settings = VoiceSettings(enabled=True, approved=True, auto_operational_playback=True)
        self.drill = True

    def depth(self):
        with self.condition:
            return len(self.pending)

    def status(self):
        with self.condition:
            j = self.current
            return dict(playing=j.message.text if j else "", mode=j.mode if j else "",
                        kind=j.message.kind if j else "", status=j.status if j else "IDLE",
                        elapsed=round(time.time() - j.started, 1) if j and j.started else 0,
                        queue=[(q.priority, q.mode, q.message.text) for q in self.pending],
                        device=self.backend.destination, health=self.backend.health,
                        assets=self.assets, error=self.error, database=self.db_error, drill=self.drill)

    def _retire(self, job, reason):
        self.pending.remove(job)
        job.status = reason
        job.ended = time.time()
        if len(self.retired) == self.retired.maxlen:
            self.db_error = "AUDIT_OVERFLOW"
            LOG.error("voice audit overflow %s", self.retired[0].id)
        self.retired.append(job)
        self.condition.notify_all()

    def _cancel(self, mode, reason):
        for j in self.pending[:]:
            if j.mode == mode:
                self._retire(j, reason)
        if self.current and self.current.mode == mode:
            self.current.interrupt(reason)

    def transition(self, key, status):
        with self.condition:
            if self.building.transition(key, status) and status in ("DISMISSED", "CLOSED"):
                self._live_ids.discard(key)
                refresh = set()
                for j in self.pending[:]:
                    if key in j.snapshot.ids:
                        if j.auth == "policy":
                            refresh.add(j.mode)
                        self._retire(j, "CANCELLED")
                if self.current and key in self.current.snapshot.ids:
                    if self.current.auth == "policy":
                        refresh.add(self.current.mode)
                    self.current.interrupt("CANCELLED")
                for mode in refresh:
                    view = self._live_view(self.building.snapshot(), mode)
                    if view.ids and not self.closed and (mode == REAL or self.drill):
                        self._schedule(view, mode, view.confirmed, 1 if mode == REAL else 5, "system", "policy")

    def _live_view(self, snap, mode):
        selected = snap.select(mode)
        return replace(selected, cases=tuple(c for c in selected.cases if c.id in self._live_ids))

    def observe(self, event, detected):
        """Called only after commit by IncidentMonitor. No database/device work here."""
        with self.condition:
            if event["is_demo"] and not isinstance(self.backend, MockAudioBackend):
                return
            snap = self.building.add(event)
            if not snap:
                return
            mode = DEMO if event["is_demo"] else REAL
            view = snap.select(mode)
            if mode == REAL:
                self.siren_until = max(self.siren_until, event.get("siren_until", 0.0))
                self.drill = False
                self._cancel(DEMO, "PREEMPTED")
            if len(view.confirmed) > 1:
                event["building_summary"] = ("Diễn tập" if mode == DEMO else "Cảnh báo AI") + (
                    " đa tầng · " + ", ".join(view.confirmed[:6]) +
                    " · Hồ sơ " + ", ".join("#" + str(i) for i in view.ids[-8:]))
            if not self.ready or not self.settings.enabled or self.closed:
                return
            if mode == DEMO and (not self.drill or snap.select(REAL).ids or detected < self.drill_at):
                return
            if mode == REAL and (not self.settings.auto_operational_playback or detected < self.armed_at):
                return
            if time.monotonic() - detected > 30:
                self.error = "STALE_EVENT"
                return
            self._live_ids.add(event.get("incident_id") or event["id"])
            view = self._live_view(snap, mode)
            priority = 5 if mode == DEMO else 1
            if mode == REAL and self.current and self.current.mode == REAL and self.current.priority != 0:
                priority = 2
            self._schedule(view, mode, view.confirmed, priority, "system", "policy",
                           confirmed_at=event.get("event_confirmed_at", ""))

    def _schedule(self, view, mode, floors, priority, actor, auth, action="auto", confirmed_at=""):
        if action == "preview":
            message = Message("PREVIEW", ("test_audio", *two_level_message(floors).parts))
        elif mode == REAL:
            message = live_message(floors, bool(view.unlocated), priority == 2)
        else:
            message = announcement(mode, floors, bool(view.unlocated), action)
        job = Job(view, message, () if action == "preview" else floors, mode, priority, actor, auth,
                  self.backend.destination, confirmed_at)
        now = time.monotonic()
        opts = self.settings
        if priority != 0 and any(q.key == job.key for q in self.pending + ([self.current] if self.current else [])):
            return "DUPLICATE"
        for key, stamp in self.recent:
            if priority != 0 and key == job.key and now - stamp < opts.repeat_interval_seconds:
                return "COOLDOWN"
        job.ready = now
        if priority == 0:
            self._cancel(REAL, "PREEMPTED")
            self._cancel(DEMO, "PREEMPTED")
        elif action == "auto":
            # Replace waiting updates by the newest complete view, preserving the first deadline.
            job.ready += opts.debounce_ms / 1000
            for q in self.pending[:]:
                if q.mode == mode and q.auth == "policy":
                    job.ready = min(job.ready, q.ready)
                    self._retire(q, "CANCELLED")
            if self.recent and priority in (2, 5):
                job.ready = max(job.ready, self.recent[-1][1] + opts.cooldown_seconds)
        if mode == REAL and priority != 0:
            job.ready = max(job.ready, self.siren_until)
        if len(self.pending) >= opts.queue_capacity:
            lowest = self.pending[-1]
            if lowest.priority <= priority:
                self.error = "QUEUE_FULL"
                return self.error
            self._retire(lowest, "PREEMPTED")
        job.queued = time.time()
        self.pending.append(job)
        self.pending.sort(key=lambda j: (j.priority, j.queued))
        if not self.thread:
            self.thread = threading.Thread(target=self._run, name="FireWatch-voice", daemon=True)
            self.thread.start()
        self.condition.notify_all()
        return "QUEUED"

    def _authorize(self, session, action):
        accounts = getattr(self.manager, "web_accounts", None)
        if accounts is None:
            raise PermissionError("Cần phiên đăng nhập của trạm.")
        role = accounts.role(session, False)
        if not role or (role != "admin" and not (self.settings.allow_manager and action in ("manual", "stop"))):
            accounts.audit(session[0] if role else "anonymous", "voice.denied", action)
            raise PermissionError("Không có quyền điều khiển loa.")
        accounts.audit(session[0], "voice.request", action)
        return session[0], role

    def control(self, session, action, *, settings=None, floors=(), case=None):
        if action not in ("configure", "test", "preview", "start", "stop", "manual", "override", "finish"):
            raise ValueError("ACTION")
        with self.commands:
            actor, role = self._authorize(session, action)
            if self.closed or not self.ready:
                raise RuntimeError("VOICE_UNAVAILABLE")
            if action == "configure":
                if type(settings) is not VoiceSettings:
                    raise ValueError("SETTINGS")
                if settings.approved and not self.settings.approved and actor not in self._previewed:
                    raise ValueError("Admin cần nghe hết mẫu trước khi duyệt.")
                if settings.enabled:
                    prepare(tuple(WORDS))
                    self.assets = "HASH_OK"
                self.manager.web_accounts.audit(actor, "voice.settings", str(settings) + " " + MANIFEST)
                if getattr(self.manager, "two_level", None):
                    self.manager.settings.mute_audio = not settings.enabled
                    self.manager.alert_manager.update_config(not settings.enabled)
                if getattr(self.manager, "two_level", None) and self.manager.two_level.mode == "LIVE":
                    self.manager.two_level.configure(session, "ALERT")
            if action == "finish":
                self.store.finish_case(int(case), actor)
                self.transition(int(case), "CLOSED")
                self.manager.web_accounts.audit(actor, "voice.finish", int(case))
                return "CLOSED"
            with self.condition:
                result = self._command(actor, role, action, settings, floors)
            self.manager.web_accounts.audit(actor, "voice." + action, result)
            return result

    def _command(self, actor, role, action, settings, floors):
        if action == "configure":
            self._cancel(DEMO, "CANCELLED")
            self._cancel(REAL, "CANCELLED")
            self.settings = settings
            self.manager.settings.voice_evacuation = settings
            self.drill = False
            self._live_ids.clear()
            self.armed_at = time.monotonic()
            return "CONFIGURED"
        if action == "stop":
            self.drill = False
            self._cancel(DEMO, "CANCELLED")
            self._live_ids.difference_update(self.building.snapshot().select(DEMO).ids)
            return "STOPPED"
        if self.manager.settings.mute_audio or self.manager.alert_manager.mute_alarm:
            raise ValueError("Âm thanh đang tắt. Bật loa trước khi phát.")
        if action == "start" and not isinstance(self.backend, MockAudioBackend):
            raise PermissionError("Video chỉ được ghi lịch sử.")
        if not self.settings.enabled and action != "preview":
            raise ValueError("Hãy bật loa trước.")
        snap = self.building.snapshot()
        real = snap.select(REAL)
        if action in ("manual", "override"):
            if not self.settings.approved or not real.ids:
                raise PermissionError("Cần mẫu đã duyệt và hồ sơ vận hành đang mở.")
            return self._schedule(real, REAL, real.confirmed, 0 if action == "override" else 3,
                                  actor, role, action)
        if real.ids or self.manager.alert_manager.active_sirens():
            raise ValueError("Đang có cảnh báo. Đã chặn phát thử.")
        if action in ("preview", "test") and (self.drill or self.current or self.pending):
            raise ValueError("Loa đang có tác vụ.")
        if action == "start":
            if not self.settings.approved:
                raise PermissionError("Cần duyệt mẫu diễn tập.")
            if not set(floors) <= {c.floor for c in self.manager.camera_configs if c.floor}:
                raise ValueError("Tầng không hợp lệ.")
            self._live_ids.difference_update(snap.select(DEMO).ids)
            self.drill = True
            self.drill_at = time.monotonic()
            if not floors:
                return "ARMED_VIDEO_TEST"
        empty = snap.select("MANUAL")
        return self._schedule(empty, DEMO, tuple(sorted(set(floors))), 6 if action == "test" else 5,
                              actor, role, action)

    def _save(self, job):
        try:
            self.store.save(job)
        except sqlite3.Error as exc:
            self._db_failure(exc)

    def _run(self):
        while True:
            with self.condition:
                if self.retired:
                    job = self.retired.popleft()
                elif self.closed:
                    return
                elif not self.pending:
                    self.condition.wait()
                    continue
                else:
                    delay = self.pending[0].ready - time.monotonic()
                    if delay > 0:
                        self.condition.wait(delay)
                        continue
                    job = self.current = self.pending.pop(0)
                    self.recent.append((job.key, time.monotonic()))
            if job.status != "QUEUED":
                self._save(job)
                continue
            try:
                self._play(job)
                if job.message.kind == "PREVIEW" and job.status == "COMPLETED":
                    with self.condition:
                        self._previewed.add(job.actor)
            except Exception as exc:
                self.error = job.error = type(exc).__name__
                self.backend.health = job.status = "FAILED"
                LOG.warning("voice failure id=%s code=%s", job.id, job.error)
            finally:
                job.ended = time.time()
                self._save(job)
                with self.condition:
                    self.current = None
                    self.condition.notify_all()

    def _play(self, job):
        def started():
            job.started = time.time()
            job.status = "PLAYING"
            self._save(job)

        if time.time() - job.queued > 60:
            job.status = "EXPIRED"
            return
        try:
            wav = prepare(job.message.parts)
        except (OSError, ValueError):
            self.assets = "INVALID"
            raise
        job.asset_hash = digest(wav)
        self._save(job)
        if not _DEVICE.acquire(timeout=.25):
            raise RuntimeError("BUSY")
        alarm = self.manager.alert_manager
        try:
            self.backend.initialize()
            if not job.cancel.is_set():
                alarm.begin_voice(job.cancel if job.mode == DEMO else None)
                try:
                    self.backend.play(wav, job.cancel, self.settings.playback_timeout_seconds, started)
                finally:
                    alarm.end_voice()
            if job.cancel.is_set():
                job.status = job.error or "PREEMPTED"
            else:
                job.status = "COMPLETED" if job.started else "UNKNOWN"
        finally:
            _DEVICE.release()

    def silence(self):
        with self.condition:
            for mode in (DEMO, REAL):
                self._cancel(mode, "CANCELLED")

    def close(self):
        with self.condition:
            self.closed = True
            for mode in (DEMO, REAL):
                self._cancel(mode, "CANCELLED")
            self.condition.notify_all()
        if self.thread:
            self.thread.join(timeout=5)
            if self.thread.is_alive():
                self.error = "SHUTDOWN_TIMEOUT"
                return
        self.backend.close()
