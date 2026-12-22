"""Local web accounts. No default credentials and no changes to API bearer tokens."""
from contextlib import closing
from ipaddress import ip_address
import re
import secrets
import threading
import sqlite3
import time

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

ROLES = {"admin": "Admin", "manager": "Quản lý"}
OPERATIONS = ("Tổng quan", "Giám sát camera", "Cảnh báo & lịch sử")
PAGES = {
    "admin": OPERATIONS + ("Quản lý camera", "Kết nối Telegram", "Cài đặt hệ thống", "Quản trị trạm"),
    "manager": OPERATIONS,
}
HASHER = PasswordHasher()
SESSION_SECONDS = 8 * 3600


def local_peer(address):
    try:
        return address == "localhost" or ip_address(address).is_loopback
    except ValueError:
        return False


class Accounts:
    def __init__(self, path):
        self.path = path
        self._sessions = {}
        self._session_lock = threading.Lock()
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS fw_users(
                    name TEXT PRIMARY KEY, credential TEXT NOT NULL, role TEXT NOT NULL,
                    enabled INTEGER NOT NULL, revision INTEGER NOT NULL DEFAULT 1,
                    attempts INTEGER NOT NULL DEFAULT 0, blocked_until REAL NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS fw_audit(
                    id INTEGER PRIMARY KEY, stamp TEXT DEFAULT CURRENT_TIMESTAMP,
                    actor TEXT NOT NULL, action TEXT NOT NULL, subject TEXT NOT NULL);
            """)

    def users(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT name,role,enabled FROM fw_users ORDER BY name").fetchall()

    def audit(self, actor, action, subject):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO fw_audit(actor,action,subject) VALUES(?,?,?)", (actor, action, str(subject)))

    def history(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT stamp,actor,action,subject FROM fw_audit ORDER BY id DESC LIMIT 100").fetchall()

    def role(self, session, local):
        with closing(sqlite3.connect(self.path)) as db:
            if not session:
                if local and not db.execute("SELECT 1 FROM fw_users LIMIT 1").fetchone():
                    return "admin"
                return None
            if not isinstance(session, tuple) or len(session) != 4 or not isinstance(session[3], str):
                return None
            name, revision, expires, key = session
            with self._session_lock:
                if self._sessions.get(key) != session:
                    return None
            if time.time() >= expires:
                return None
            row = db.execute("SELECT role FROM fw_users WHERE name=? AND revision=? AND enabled=1",
                             (name, revision)).fetchone()
            return row[0] if row and row[0] in ROLES else None

    def save(self, session, local, name, password, role, enabled=True, *, editing=False):
        name = name.strip().lower()
        if role not in ROLES:
            raise ValueError("Chỉ hỗ trợ vai trò Admin và Quản lý.")
        if not re.fullmatch(r"[a-z0-9_.-]{3,48}", name):
            raise ValueError("Tên đăng nhập cần 3–48 ký tự gồm chữ không dấu, số, dấu chấm, gạch ngang hoặc gạch dưới.")
        if (not editing or password) and not 12 <= len(password) <= 256:
            raise ValueError("Mật khẩu cần từ 12 đến 256 ký tự.")
        if not session and (role != "admin" or not enabled or editing):
            raise PermissionError("Cần tạo quản trị viên đầu tiên.")
        if session and session[0] == name and (role != "admin" or not enabled):
            raise ValueError("Không thể khóa hoặc hạ quyền tài khoản đang sử dụng.")
        credential = HASHER.hash(password) if password else None
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if self.role(session, local) != "admin":
                raise PermissionError("Phiên quản trị không còn hiệu lực.")
            if editing:
                result = db.execute("""UPDATE fw_users SET credential=coalesce(?,credential),role=?,enabled=?,
                    revision=revision+1,attempts=0,blocked_until=0 WHERE name=?""",
                    (credential, role, int(enabled), name))
                if not result.rowcount:
                    raise ValueError("Tài khoản không tồn tại.")
            else:
                try:
                    db.execute("INSERT INTO fw_users(name,credential,role,enabled) VALUES(?,?,?,?)",
                               (name, credential, role, int(enabled)))
                except sqlite3.IntegrityError as exc:
                    raise ValueError("Tên đăng nhập đã được sử dụng.") from exc
            db.execute("INSERT INTO fw_audit(actor,action,subject) VALUES(?,?,?)",
                       (session[0] if session else name, "Cập nhật tài khoản" if editing else "Tạo tài khoản", name))

    def login(self, name, password):
        name = name.strip().lower()
        with closing(sqlite3.connect(self.path)) as db, db:
            row = db.execute("""SELECT credential,revision,blocked_until,role FROM fw_users
                WHERE name=? AND enabled=1""", (name,)).fetchone()
            now = time.time()
            if not row or row[3] not in ROLES or row[2] > now or len(password) > 256:
                return None
            try:
                HASHER.verify(row[0], password)
            except VerificationError:
                db.execute("""UPDATE fw_users SET blocked_until=CASE WHEN attempts>=4 THEN ? ELSE 0 END,
                    attempts=(attempts+1)%5 WHERE name=? AND revision=?""", (now + 60, name, row[1]))
                return None
            db.execute("UPDATE fw_users SET attempts=0,blocked_until=0 WHERE name=? AND revision=?", (name, row[1]))
            db.execute("INSERT INTO fw_audit(actor,action,subject) VALUES(?,?,?)", (name, "Đăng nhập", "Web"))
            session = (name, row[1], now + SESSION_SECONDS, secrets.token_urlsafe(32))
            with self._session_lock:
                self._sessions = {k: s for k, s in self._sessions.items() if s[2] > now}
                self._sessions[session[3]] = session
            return session

    def logout(self, session):
        if session and len(session) == 4:
            with self._session_lock:
                self._sessions.pop(session[3], None)

