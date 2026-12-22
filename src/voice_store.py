"""Append-only announcement identities and terminal playback outcomes."""
from contextlib import closing
import json
import sqlite3
import time

from .multi_floor_incident import floor_id

DDL = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS voice_announcements(
    id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL, revision INTEGER NOT NULL,
    incident_ids TEXT NOT NULL, floor_ids TEXT NOT NULL, floors TEXT NOT NULL,
    content TEXT NOT NULL, kind TEXT NOT NULL, template_version TEXT NOT NULL,
    asset_hash TEXT, destination TEXT NOT NULL, priority INTEGER NOT NULL,
    mode TEXT NOT NULL, confirmed_at TEXT, snapshot_at REAL, created REAL,
    queued REAL, started REAL, ended REAL, status TEXT NOT NULL, error TEXT,
    actor TEXT NOT NULL, authorization TEXT NOT NULL, policy TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS voice_created ON voice_announcements(created DESC);
CREATE INDEX IF NOT EXISTS voice_mode ON voice_announcements(mode,created DESC);
CREATE TABLE IF NOT EXISTS voice_case_closure(
    incident INTEGER PRIMARY KEY REFERENCES alert_logs(id), actor TEXT NOT NULL, closed REAL NOT NULL);
COMMIT;
"""


class VoiceStore:
    def __init__(self, path):
        self.path = path

    def connect(self):
        db = sqlite3.connect(self.path, timeout=.25)
        db.execute("PRAGMA foreign_keys=ON")
        db.row_factory = sqlite3.Row
        return db

    def restore(self):
        with closing(self.connect()) as db, db:
            db.executescript(DDL)
            db.execute("""UPDATE voice_announcements SET status='UNKNOWN',error='INTERRUPTED'
                          WHERE status IN ('QUEUED','PLAYING')""")
            db.execute("CREATE TEMP TABLE excluded_cases(id INTEGER PRIMARY KEY)")
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='fw_cases'").fetchone():
                db.execute("INSERT INTO excluded_cases SELECT incident FROM fw_cases")
            return [dict(r) for r in db.execute("""
                SELECT id,incident_id,status,camera_name,detection_floor,detection_area,
                       is_demo,event_confirmed_at FROM alert_logs
                WHERE id=incident_id AND alert_level='FIRE' AND COALESCE(is_demo,0)=0
                  AND status IN ('UNREAD','RECEIVED','ACKNOWLEDGED')
                  AND id NOT IN (SELECT id FROM excluded_cases)
                  AND id NOT IN (SELECT incident FROM voice_case_closure) ORDER BY id""")]

    def finish_case(self, key, actor):
        with closing(self.connect()) as db, db:
            result = db.execute("""INSERT INTO voice_case_closure(incident,actor,closed)
                SELECT id,?,? FROM alert_logs WHERE id=? AND id=incident_id AND status='ACKNOWLEDGED'""",
                                (actor, time.time(), key))
            if not result.rowcount:
                raise ValueError("Chỉ kết thúc hồ sơ đã được người trực xác nhận.")

    def save(self, job):
        s = job.snapshot
        with closing(self.connect()) as db, db:
            db.execute("""INSERT INTO voice_announcements VALUES(
                ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET status=excluded.status,error=excluded.error,
                asset_hash=excluded.asset_hash,started=excluded.started,ended=excluded.ended""",
                       (job.id, s.id, s.revision, json.dumps(s.ids),
                        json.dumps(sorted({c.floor_id for c in s.cases} | {floor_id(f) for f in job.floors})),
                        json.dumps(job.floors, ensure_ascii=False), job.message.text,
                        job.message.kind, job.message.version, job.asset_hash, job.destination,
                        job.priority, job.mode, job.confirmed_at, s.timestamp, job.created, job.queued,
                        job.started, job.ended, job.status, job.error, job.actor, job.auth, s.policy))

    def history(self, page=0, **filters):
        conditions, args = [], []
        for field, value in filters.items():
            if value in (None, ""):
                continue
            if field in ("status", "actor", "kind", "mode"):
                conditions.append(field + "=?")
            elif field in ("incident_ids", "floors"):
                conditions.append("EXISTS(SELECT 1 FROM json_each(" + field + ") WHERE value=?)")
            elif field in ("since", "until"):
                conditions.append("created>=?" if field == "since" else "created<?")
            else:
                raise ValueError("filter")
            args.append(value)
        where = " AND ".join(conditions) or "1"
        with closing(self.connect()) as db:
            return [dict(r) for r in db.execute(
                "SELECT * FROM voice_announcements WHERE " + where + " ORDER BY created DESC LIMIT 20 OFFSET ?",
                (*args, max(0, int(page)) * 20))]
