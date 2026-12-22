"""Two-level incident state store.

Times are UTC Unix seconds. Callers must authenticate and authorize operators before
calling decide; this module records the resulting identity, not credentials.
"""
import sqlite3
import time
from contextlib import closing


class TwoLevelStore:
    def __init__(self, path, clock=time.time):
        self.path = path
        self.clock = clock
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS two_level_incidents (
                    incident_id INTEGER PRIMARY KEY,
                    created REAL NOT NULL, deadline REAL NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('PENDING','FALSE_ALARM','ESCALATED')),
                    escalation_source TEXT, received_by TEXT, received_at REAL,
                    decision_by TEXT, decision_at REAL, reason TEXT
                );
                CREATE TABLE IF NOT EXISTS two_level_audit (
                    id INTEGER PRIMARY KEY, incident_id INTEGER NOT NULL,
                    timestamp REAL NOT NULL, actor TEXT NOT NULL,
                    action TEXT NOT NULL, reason TEXT NOT NULL DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS two_level_due ON two_level_incidents(state, deadline);
            """)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _audit(db, key, now, actor, action, reason=''):
        db.execute('INSERT INTO two_level_audit(incident_id,timestamp,actor,action,reason) VALUES(?,?,?,?,?)',
                   (key, now, actor, action, reason))

    def create(self, key):
        with closing(self._connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            created = self.create_in(db, key, self.clock())
            db.commit()
            return created

    def create_in(self, db, key, now):
        """Join the transaction that creates the parent alert."""
        result = db.execute("""INSERT OR IGNORE INTO two_level_incidents
            (incident_id,created,deadline,state) VALUES(?,?,?,'PENDING')""", (key, now, now + 10))
        if result.rowcount:
            self._audit(db, key, now, 'system', 'CREATED')
        return bool(result.rowcount)

    def decide(self, key, action, actor, reason=''):
        if action not in ('RECEIVED', 'CONFIRM', 'FALSE_ALARM') or not actor or not actor.strip():
            raise ValueError('Invalid action or actor')
        if action == 'FALSE_ALARM' and not reason.strip():
            raise ValueError('False alarm requires a reason')
        with closing(self._connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            now = self.clock()
            row = db.execute('SELECT * FROM two_level_incidents WHERE incident_id=?', (key,)).fetchone()
            if row is None:
                raise KeyError(key)
            if row['state'] == 'PENDING' and now >= row['deadline']:
                self._escalate(db, key, now, 'AUTO', 'system')
                db.commit()
                return 'ESCALATED'
            if row['state'] != 'PENDING':
                db.commit()
                return row['state']
            if action == 'RECEIVED':
                db.execute('UPDATE two_level_incidents SET received_by=?, received_at=? WHERE incident_id=?',
                           (actor, now, key))
                self._audit(db, key, now, actor, action)
            elif action == 'CONFIRM':
                self._escalate(db, key, now, 'HUMAN', actor)
            else:
                db.execute("UPDATE two_level_incidents SET state='FALSE_ALARM', decision_by=?, decision_at=?, reason=? WHERE incident_id=?",
                           (actor, now, reason.strip(), key))
                self._audit(db, key, now, actor, action, reason.strip())
            db.commit()
            return 'ESCALATED' if action == 'CONFIRM' else ('FALSE_ALARM' if action == 'FALSE_ALARM' else 'PENDING')

    def _escalate(self, db, key, now, source, actor):
        db.execute("UPDATE two_level_incidents SET state='ESCALATED', escalation_source=?, decision_by=?, decision_at=? WHERE incident_id=? AND state='PENDING'",
                   (source, actor, now, key))
        self._audit(db, key, now, actor, 'ESCALATED_' + source)

    def escalate_due(self):
        with closing(self._connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            now = self.clock()
            keys = [r[0] for r in db.execute("SELECT incident_id FROM two_level_incidents WHERE state='PENDING' AND deadline<=? ORDER BY deadline,incident_id", (now,))]
            for key in keys:
                self._escalate(db, key, now, 'AUTO', 'system')
            db.commit()
            return keys

    def get(self, key):
        with closing(self._connect()) as db:
            row = db.execute('SELECT * FROM two_level_incidents WHERE incident_id=?', (key,)).fetchone()
            return dict(row) if row else None
