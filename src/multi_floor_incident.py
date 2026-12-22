"""Immutable views over FireWatch incident IDs. No route or evacuation decisions."""
from dataclasses import dataclass, replace
from threading import RLock
from time import time
from uuid import uuid4, uuid5, NAMESPACE_URL

UNKNOWN = "UNKNOWN_FLOOR"
POLICY = "vi-1"
REAL, DEMO = "REAL_SOURCE", "VIDEO_TEST"
STATES = {"UNREAD": "AI_CONFIRMED", "RECEIVED": "AI_CONFIRMED",
          "ACKNOWLEDGED": "HUMAN_CONFIRMED", "DISMISSED": "FALSE_ALARM"}
TERMINAL = {"FALSE_ALARM", "CLOSED"}


def floor_id(name):
    # Legacy station schema has no building or floor keys.
    return str(uuid5(NAMESPACE_URL, "firewatch/floor/" + name)) if name and name != UNKNOWN else UNKNOWN


@dataclass(frozen=True)
class Case:
    id: int
    camera: str
    floor: str
    area: str
    mode: str
    state: str
    confirmed_at: str

    @property
    def floor_id(self):
        return floor_id(self.floor)


@dataclass(frozen=True)
class Camera:
    id: str
    area: str
    floor: str
    source: str
    mode: str
    connected: bool
    ai: str
    state: str
    updated: float

    @property
    def floor_id(self):
        return floor_id(self.floor)

    @classmethod
    def read(cls, data):
        online = bool(data.get("is_connected"))
        age = data.get("last_successful_inference_age_seconds")
        ai = data.get("ai_health", "UNKNOWN")
        if not online:
            state = "OFFLINE"
        elif age is not None and age > 10:
            state = "STALE"
        elif age is None or ai != "AI_HEALTHY" or not data.get("capture_healthy"):
            state = "UNKNOWN"
        elif data.get("alert_level") in ("SUSPECT", "FIRE"):
            # A confirmed case must have an incident ID.
            state = "SUSPECTED"
        else:
            state = "MONITORING"
        return cls(data["cam_id"], data["name"], data["floor"] or UNKNOWN, data["source_type"],
                   DEMO if data["source_type"] == DEMO else REAL, online, ai, state, time() - (age or 0))


@dataclass(frozen=True)
class Snapshot:
    id: str
    revision: int
    cases: tuple
    cameras: tuple
    timestamp: float
    source: str = "alert_logs+workers"
    policy: str = POLICY

    @property
    def status(self):
        return "STALE" if time() - self.timestamp > 10 else "CURRENT"

    def select(self, mode):
        return replace(self, cases=tuple(c for c in self.cases if c.mode == mode),
                       cameras=tuple(c for c in self.cameras if c.mode == mode))

    @property
    def ids(self):
        return tuple(c.id for c in self.cases)

    @property
    def confirmed(self):
        return tuple(sorted({c.floor for c in self.cases if c.floor != UNKNOWN}))

    @property
    def unlocated(self):
        return tuple(c.id for c in self.cases if c.floor == UNKNOWN)

    @property
    def offline(self):
        return tuple(c.id for c in self.cameras if not c.connected)

    @property
    def suspected(self):
        return {c.floor for c in self.cameras if c.state == "SUSPECTED"} - set(self.confirmed) - {UNKNOWN}

    @property
    def unknown(self):
        return {c.floor for c in self.cameras if c.state in ("UNKNOWN", "STALE", "OFFLINE")} - {UNKNOWN}


class Building:
    def __init__(self):
        self.lock = RLock()
        self._cases = {}
        self._states = {}
        self._revision = 0
        self._cameras = ()

    def snapshot(self, cameras=None):
        with self.lock:
            if cameras is not None:
                self._cameras = tuple(cameras)
            return Snapshot(uuid4().hex, self._revision,
                            tuple(sorted(self._cases.values(), key=lambda c: c.id)), self._cameras, time())

    def add(self, event):
        key = event.get("incident_id") or event["id"]
        with self.lock:
            if key in self._cases or self._states.get(key) in TERMINAL:
                return None
            state = self._states.get(key, STATES.get(event["status"]))
            if state in TERMINAL or not state:
                self._states[key] = "FALSE_ALARM"
                return None
            self._cases[key] = Case(key, event["camera_name"], event.get("detection_floor") or UNKNOWN,
                                    event.get("detection_area") or "", DEMO if event["is_demo"] else REAL,
                                    state, event.get("event_confirmed_at") or "")
            self._revision += 1
            return self.snapshot()

    def transition(self, key, status):
        state = STATES.get(status, status)
        with self.lock:
            if self._states.get(key) in TERMINAL or state not in TERMINAL | {"HUMAN_CONFIRMED"}:
                return False
            self._states[key] = state
            case = self._cases.get(key)
            if not case or case.state == state:
                return False
            if state in TERMINAL:
                del self._cases[key]
            else:
                self._cases[key] = replace(case, state=state)
            self._revision += 1
            return True
