import os
import wave
import math
import struct
import threading
import time
import cv2
import sys
import sqlite3
import csv
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone

# Import sound modules conditionally
IS_WINDOWS = sys.platform == "win32"
if IS_WINDOWS:
    import winsound

try:
    import pygame
except ImportError:
    pygame = None


@dataclass
class LiveIncident:
    key: int
    label: str
    last_seen: float
    floor: str = ""
    siren_until: float = 0.0
    mode: str = ""
    confirmed: float = 0
    telegram: bool = False


class AlertManager:
    def __init__(self, sound_path="alarm.wav", db_path="alerts.db", alerts_dir="alerts"):
        self.sound_path = sound_path
        self.db_path = db_path
        self.alerts_dir = alerts_dir
        self.alarm_playing = False
        self.on_transition = None
        self.voice_active = False
        self.demo_cancel = None
        self.resume_alarm = False
        self.mute_alarm = False
        self.acknowledged_cameras = set()
        self.alarm_silenced_by_ack = False

        # Lock for DB operations across threads
        self.db_lock = threading.RLock()
        self.sounding_incidents = set()
        self.live_incidents = {}
        self.alarm_sources = {}
        self.next_provisional = 0
        self.last_alarm_ms = {}
        self.group_floor = {}
        self.audio_lock = threading.RLock()
        self.audio_generation = 0

        # In-app notifications memory queue for live popups
        self.active_notifications = []
        self.notification_callback = None  # func(notification_dict)

        # Initialize pygame mixer for audio playing
        if pygame:
            try:
                pygame.mixer.init()
            except Exception as e:
                print(f"Error initializing pygame mixer: {e}")

        # Ensure default alarm sound exists and directories/DB are set up
        self.ensure_alarm_sound()
        self.ensure_alerts_dir()
        self.init_db()

    def ensure_alerts_dir(self):
        """Ensure local directory for alert snapshots exists."""
        if not os.path.exists(self.alerts_dir):
            os.makedirs(self.alerts_dir, exist_ok=True)

    def init_db(self):
        """Initializes the SQLite database for storing in-app alert history, camera info, and operator notes."""
        with self.db_lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS alert_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        camera_name TEXT DEFAULT 'CAM-01',
                        label TEXT NOT NULL,
                        confidence REAL NOT NULL,
                        alert_level TEXT DEFAULT 'FIRE',
                        image_path TEXT,
                        status TEXT DEFAULT 'UNREAD',
                        event_state TEXT DEFAULT 'CONFIRMED',
                        acknowledged_at TEXT,
                        dismissed_at TEXT,
                        dismissal_reason TEXT,
                        action_taken TEXT DEFAULT 'Chưa xử lý',
                        operator_note TEXT DEFAULT '',
                        is_demo INTEGER DEFAULT 0,
                        event_confirmed_at TEXT
                    )
                """)
                # Safe migrations for existing database files
                migrations = [
                    "ALTER TABLE alert_logs ADD COLUMN action_taken TEXT DEFAULT 'Chưa xử lý'",
                    "ALTER TABLE alert_logs ADD COLUMN operator_note TEXT DEFAULT ''",
                    "ALTER TABLE alert_logs ADD COLUMN camera_name TEXT DEFAULT 'CAM-01'",
                    "ALTER TABLE alert_logs ADD COLUMN alert_level TEXT DEFAULT 'FIRE'",
                    "ALTER TABLE alert_logs ADD COLUMN is_demo INTEGER DEFAULT 0",
                    "ALTER TABLE alert_logs ADD COLUMN event_confirmed_at TEXT",
                    "ALTER TABLE alert_logs ADD COLUMN event_state TEXT DEFAULT 'CONFIRMED'",
                    "ALTER TABLE alert_logs ADD COLUMN acknowledged_at TEXT",
                    "ALTER TABLE alert_logs ADD COLUMN dismissed_at TEXT",
                    "ALTER TABLE alert_logs ADD COLUMN dismissal_reason TEXT",
                    "ALTER TABLE alert_logs ADD COLUMN incident_id INTEGER",
                    "ALTER TABLE alert_logs ADD COLUMN recorded_at REAL",
                    "ALTER TABLE alert_logs ADD COLUMN received_at TEXT",
                    "ALTER TABLE alert_logs ADD COLUMN received_by TEXT",
                    "ALTER TABLE alert_logs ADD COLUMN zone_name TEXT",
                    "ALTER TABLE alert_logs ADD COLUMN detection_floor TEXT",
                    "ALTER TABLE alert_logs ADD COLUMN detection_area TEXT",
                ]
                for sql in migrations:
                    try:
                        cursor.execute(sql)
                    except Exception:
                        pass

                cursor.execute("CREATE INDEX IF NOT EXISTS idx_incident ON alert_logs(incident_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_camera_event ON alert_logs(camera_name,is_demo,id)")
                conn.commit()
                conn.close()
            except Exception as e:
                print(f"Lỗi khi khởi tạo CSDL SQLite: {e}")

    def ensure_alarm_sound(self):
        """Generates a default alarm sound file if it doesn't exist."""
        if not os.path.exists(self.sound_path):
            print(f"Creating default alarm sound: {self.sound_path}")
            try:
                sample_rate = 44100
                duration = 1.5  # seconds
                num_samples = int(sample_rate * duration)

                with wave.open(self.sound_path, "w") as wav_file:
                    wav_file.setnchannels(1)  # Mono
                    wav_file.setsampwidth(2)  # 16-bit
                    wav_file.setframerate(sample_rate)

                    for i in range(num_samples):
                        t = i / sample_rate
                        freq = 950 if int(t * 4) % 2 == 0 else 650
                        val = int(16384 * math.sin(2 * math.pi * freq * t))
                        data = struct.pack("<h", val)
                        wav_file.writeframesraw(data)
            except Exception as e:
                print(f"Failed to generate default alarm sound: {e}")

    def update_config(self, mute_alarm):
        """Update settings from GUI."""
        self.mute_alarm = mute_alarm
        if self.mute_alarm:
            if getattr(self, "two_level", None):
                self.two_level.silence()
                self.two_level.manager.voice.silence()
            self.silence_current()
        else:
            self.alarm_silenced_by_ack = False

    def reset_alarm_acknowledgment(self, camera_name=None):
        """Khôi phục trạng thái sẵn sàng phát còi báo động cho camera hoặc toàn hệ thống."""
        if camera_name is not None:
            self.acknowledged_cameras.discard(str(camera_name))
        else:
            self.acknowledged_cameras.clear()
            self.alarm_silenced_by_ack = False

    def begin_camera_session(self, camera):
        with self.audio_lock:
            self.group_floor[camera] = time.time()
            self.live_incidents.pop(camera, None)

    def operator_tone(self):
        if self.mute_alarm:
            return
        if IS_WINDOWS:
            winsound.Beep(1250, 150)
        elif pygame:
            import array
            rate, _, channels = pygame.mixer.get_init()
            pygame.mixer.Sound(buffer=array.array("h", (int(6000*math.sin(7854*i/rate))
                               for i in range(rate//7) for _ in range(channels)))).play()

    def trigger_live(self, camera, label, audible=True, captured_at=None, floor="", policy=None, telegram=False,
                     video=False, immediate=False):
        """Local first response. Never touch SQLite, image files or the network here."""
        with self.audio_lock:
            now = time.monotonic()
            current = self.live_incidents.get(camera)
            if self.demo_cancel is not None:
                self.demo_cancel.set()
            if (current and (current.mode == "VIDEO") == video and (policy or current.label == label)
                    and current.floor == floor and now - current.last_seen <= 120):
                current.last_seen = now
                return current
            self.next_provisional -= 1
            current = LiveIncident(self.next_provisional, label, now, floor)
            self.live_incidents[camera] = current
            if policy:
                current.mode = "VIDEO" if video else policy.mode
                current.confirmed = policy.clock()
                current.telegram = telegram
                if audible and not immediate:
                    policy.bell.set()
                return current
            if audible and not self.mute_alarm:
                self._sound(current.key, camera)
                current.siren_until = time.monotonic() + 5.0
                timer = threading.Timer(5.0, self._finish_siren, args=(current,))
                timer.daemon = True
                timer.start()
                if captured_at is not None:
                    self.last_alarm_ms[camera] = round((now - captured_at) * 1000, 1)
            return current

    def _finish_siren(self, ticket):
        # The provisional key may have been replaced by SQLite while sounding.
        with self.audio_lock:
            self.silence_incident(ticket.key)

    def _sound(self, key, camera):
        if key is not None:
            self.sounding_incidents.add(key)
            self.alarm_sources[key] = camera
        self.acknowledged_cameras.discard(camera)
        self.alarm_silenced_by_ack = False
        self.play_alarm(camera_name=camera)

    def _bind_incident(self, ticket, key):
        with self.audio_lock:
            if ticket.key in self.sounding_incidents:
                self.sounding_incidents.remove(ticket.key)
                self.sounding_incidents.add(key)
                self.alarm_sources[key] = self.alarm_sources.pop(ticket.key)
            ticket.key = key

    def silence_incident(self, key):
        with self.audio_lock:
            if key not in self.sounding_incidents:
                return False
            self.sounding_incidents.remove(key)
            self.alarm_sources.pop(key, None)
            if not self.sounding_incidents:
                self.silence_current()
            return True

    def active_sirens(self):
        with self.audio_lock:
            return dict(self.alarm_sources)

    def play_demo(self, event_id, camera):
        with self.audio_lock:
            if self.mute_alarm:
                return
            self._sound(event_id, f"[KIỂM THỬ] {camera}")
            timer = threading.Timer(5, self.silence_incident, args=(event_id,))
            timer.daemon = True
            timer.start()

    def stop_demos(self):
        for key, source in self.active_sirens().items():
            if source.startswith("[KIỂM THỬ] "):
                self.silence_incident(key)

    def start_incident_alarm(self, event):
        """Re-arm on a new incident, including a new fire on a previously muted camera."""
        with self.db_lock:
            key = event.get("incident_id") or event.get("id")
            if event.get("is_demo"):
                return
            if key:
                try:
                    with closing(sqlite3.connect(self.db_path)) as db:
                        row = db.execute("SELECT status FROM alert_logs WHERE id=?", (key,)).fetchone()
                    if row and row[0] != "UNREAD":
                        return
                except sqlite3.Error:
                    # A storage fault must not block local audio.
                    pass
            with self.audio_lock:
                self._sound(key, event["camera_name"])

    def silence_current(self):
        with self.audio_lock:
            self.sounding_incidents.clear()
            self.alarm_sources.clear()
            self.alarm_silenced_by_ack = True
            self.stop_alarm()

    def begin_voice(self, demo_cancel):
        with self.audio_lock:
            self.voice_active = True
            self.demo_cancel = demo_cancel
            if demo_cancel is not None and any(not s.startswith("[KIỂM THỬ] ") for s in self.alarm_sources.values()):
                demo_cancel.set()
            resume = self.alarm_playing
            if resume:
                self.stop_alarm()
            self.resume_alarm = resume

    def end_voice(self):
        with self.audio_lock:
            self.voice_active = False
            self.demo_cancel = None
            if self.resume_alarm:
                self.resume_alarm = False
                self.play_alarm()

    def play_alarm(self, camera_name=None):
        """Starts playing the alarm sound in a loop if not muted and not already acknowledged."""
        if self.mute_alarm:
            self.stop_alarm()
            return

        if camera_name is not None and str(camera_name) in self.acknowledged_cameras:
            return

        if self.alarm_silenced_by_ack:
            return

        with self.audio_lock:
            if self.voice_active:
                self.resume_alarm = True
                return
            if not self.alarm_playing:
                self.audio_generation += 1
                self.alarm_playing = True
                threading.Thread(target=self._play_loop, args=(self.audio_generation,), daemon=True).start()

    def _play_loop(self, generation):
        """Internal audio playback loop."""
        play_path = self.sound_path
        is_temp_file = False
        temp_path = None
        try:
            if not os.path.exists(self.sound_path):
                self.ensure_alarm_sound()

            try:
                if os.path.exists(self.sound_path):
                    with open(self.sound_path, "rb") as f:
                        header = f.read(4)
                    if len(header) >= 4 and not header.startswith(b"RIFF"):
                        import uuid
                        import shutil

                        temp_path = f"temp_alarm_{uuid.uuid4().hex[:8]}.mp3"
                        shutil.copyfile(self.sound_path, temp_path)
                        play_path = temp_path
                        is_temp_file = True
            except Exception as ex:
                print(f"Error detecting file headers: {ex}")

            if pygame and pygame.mixer and pygame.mixer.get_init():
                try:
                    with self.audio_lock:
                        if generation != self.audio_generation:
                            return
                        pygame.mixer.music.load(play_path)
                        pygame.mixer.music.play(-1)
                    while generation == self.audio_generation and self.alarm_playing and not self.mute_alarm and not self.alarm_silenced_by_ack:
                        time.sleep(0.1)
                except Exception as ex_pyg:
                    print(f"Pygame playback error, falling back to winsound: {ex_pyg}")
                    if IS_WINDOWS:
                        self._play_windows(play_path, generation)
                        while generation == self.audio_generation and self.alarm_playing and not self.mute_alarm and not self.alarm_silenced_by_ack:
                            time.sleep(0.1)
            elif IS_WINDOWS:
                self._play_windows(play_path, generation)
                while generation == self.audio_generation and self.alarm_playing and not self.mute_alarm and not self.alarm_silenced_by_ack:
                    time.sleep(0.1)
        except Exception as e:
            print(f"Error in alarm audio loop: {e}")
        finally:
            with self.audio_lock:
                if generation == self.audio_generation:
                    self.stop_alarm()

            if is_temp_file and temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass

    def _play_windows(self, path, generation):
        with self.audio_lock:
            if generation == self.audio_generation:
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)

    def stop_alarm(self):
        """Retire the previous playback before another incident starts."""
        with self.audio_lock:
            self.audio_generation += 1
            self.alarm_playing = False
            self.resume_alarm = False
            self._stop_devices()

    def _stop_devices(self):
        try:
            if pygame and pygame.mixer and pygame.mixer.get_init():
                pygame.mixer.music.stop()
                try:
                    pygame.mixer.music.unload()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if IS_WINDOWS:
                winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass

    def save_alert_event(
        self,
        frame,
        label="FIRE",
        confidence=0.0,
        camera_name="CAM-01",
        alert_level="FIRE",
        is_demo=0,
        event_confirmed_at=None,
        ticket=None,
        zone_name=None,
        detection_floor=None,
        detection_area=None,
    ):
        """Saves alert snapshot image to disk and inserts alert record into SQLite DB."""
        self.ensure_alerts_dir()
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        confirmed_at = event_confirmed_at or datetime.now(timezone.utc).isoformat(timespec="microseconds")
        file_timestamp = time.strftime("%Y%m%d_%H%M%S") + f"_{time.time_ns()}"
        safe_cam = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in str(camera_name))
        image_filename = f"alert_{safe_cam}_{file_timestamp}_{int(float(confidence)*100)}.jpg"
        filepath = os.path.join(self.alerts_dir, image_filename)

        # Save snapshot
        if frame is not None:
            try:
                if not cv2.imwrite(filepath, frame):
                    filepath = ""
            except Exception as e:
                print(f"Lỗi khi lưu ảnh cảnh báo: {e}")
                filepath = ""
        else:
            filepath = ""

        # Insert record into database
        alert_id = incident_id = None
        state, action, note = "UNREAD", "Chưa xử lý", ""
        with self.db_lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO alert_logs (
                        timestamp, camera_name, label, confidence, alert_level,
                        image_path, status, event_state, action_taken, operator_note, is_demo, event_confirmed_at, zone_name,
                        detection_floor, detection_area
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'UNREAD', 'CONFIRMED', 'Chưa xử lý', '', ?, ?, ?, ?, ?)
                """,
                    (
                        timestamp,
                        str(camera_name),
                        str(label),
                        float(confidence),
                        str(alert_level),
                        filepath,
                        int(bool(is_demo)),
                        confirmed_at,
                        zone_name,
                        detection_floor,
                        detection_area,
                    ),
                )
                alert_id = cursor.lastrowid
                recorded = time.time()
                # Only group consecutive events from the same source and severity.
                previous = cursor.execute("""
                    SELECT incident_id,label,alert_level,status,recorded_at,detection_floor FROM alert_logs
                    WHERE camera_name=? AND is_demo=? AND id<? ORDER BY id DESC LIMIT 1
                """, (str(camera_name), int(bool(is_demo)), alert_id)).fetchone()
                incident_id = alert_id
                if ticket is not None:
                    incident_id = ticket.key if ticket.key > 0 else alert_id
                    # The verifier uses FIRE as the confirmed level for both labels.
                    if ticket.mode and alert_level == "FIRE" and label in ("FIRE", "SMOKE"):
                        if ticket.key > 0 and cursor.execute("""
                                SELECT 1 FROM two_level_incidents s JOIN alert_logs a ON a.id=s.incident_id
                                WHERE s.incident_id=? AND s.state='FALSE_ALARM' AND a.label!=?
                            """, (ticket.key, label)).fetchone():
                            incident_id = alert_id
                            ticket.confirmed = self.two_level.clock()
                        # A brief loss of detection can reset the in-memory ticket.
                        elif (ticket.key < 0 and previous and previous[1:3] == (label, "FIRE")
                              and previous[4] and 0 <= recorded - previous[4] <= 10
                              and (previous[5] or "") == (detection_floor or "")
                              and cursor.execute("""
                                SELECT 1 FROM fw_cases c JOIN two_level_incidents s ON s.incident_id=c.incident
                                JOIN alert_logs a ON a.id=c.incident
                                WHERE c.incident=? AND c.closed IS NULL AND c.mode=? AND s.state='ESCALATED'
                                AND COALESCE(a.detection_area,'')=? AND COALESCE(a.zone_name,'')=?
                              """, (previous[0], ticket.mode, detection_area or "", zone_name or "")).fetchone()):
                            incident_id = previous[0]
                elif (previous and previous[0] and previous[1:3] == (str(label), str(alert_level))
                        and previous[3] in ("UNREAD", "RECEIVED")
                        and previous[4] is not None
                        and (previous[5] or "") == (detection_floor or "")
                        and previous[4] >= self.group_floor.get(str(camera_name), 0)
                        and 0 <= recorded - previous[4] <= 120):
                    incident_id = previous[0]
                cursor.execute("UPDATE alert_logs SET incident_id=?,recorded_at=? WHERE id=?",
                               (incident_id, recorded, alert_id))
                if ticket and ticket.mode and incident_id == alert_id:
                    self.two_level.register(conn, incident_id, ticket)
                if ticket and ticket.mode:
                    if alert_level == "SUSPECT":
                        cursor.execute("UPDATE alert_logs SET event_state='SUSPECT' WHERE id=?", (alert_id,))
                    elif alert_level == "FIRE" and label in ("FIRE", "SMOKE"):
                        self.two_level.confirm_detection(conn, incident_id, alert_id, label)
                if incident_id != alert_id:
                    fields = ("status,action_taken,operator_note,received_at,received_by,"
                              "acknowledged_at,dismissed_at,dismissal_reason")
                    parent = cursor.execute(f"SELECT {fields} FROM alert_logs WHERE id=?", (incident_id,)).fetchone()
                    if parent:
                        state, action, note = parent[:3]
                        cursor.execute(f"UPDATE alert_logs SET ({fields})=(?,?,?,?,?,?,?,?) WHERE id=?",
                                       (*parent, alert_id))
                conn.commit()
                conn.close()
                if ticket is not None and ticket.key != incident_id:
                    self._bind_incident(ticket, incident_id)
            except Exception as e:
                alert_id = incident_id = None
                print(f"Lỗi khi lưu cảnh báo vào CSDL: {e}")

        noti_item = {
            "id": alert_id,
            "incident_id": incident_id,
            "timestamp": timestamp,
            "event_confirmed_at": confirmed_at,
            "camera_name": str(camera_name),
            "detection_floor": detection_floor,
            "detection_area": detection_area,
            "label": str(label),
            "confidence": float(confidence),
            "alert_level": str(alert_level),
            "image_path": filepath,
            "status": state,
            "action_taken": action,
            "operator_note": note,
            "is_demo": int(bool(is_demo)),
        }

        self.active_notifications.append(noti_item)
        if len(self.active_notifications) > 100:
            self.active_notifications.pop(0)

        if self.notification_callback:
            try:
                self.notification_callback(noti_item)
            except Exception as e:
                print(f"Error in notification callback: {e}")

        return noti_item

    def update_alert_action(
        self, alert_id, action_taken="Đã xác nhận", operator_note="", status="ACKNOWLEDGED",
        *, actor="", keep_audio=False,
    ):
        """Apply a single operator transition to all sightings of one incident."""
        cam_name = None
        with self.db_lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("BEGIN IMMEDIATE")
                cursor.execute("SELECT camera_name,COALESCE(incident_id,id),status,operator_note FROM alert_logs WHERE id = ?", (alert_id,))
                row = cursor.fetchone()
                if not row:
                    conn.close()
                    return False
                cam_name, incident_id, old_status, old_note = row
                if getattr(self, "two_level", None) and cursor.execute(
                        "SELECT 1 FROM fw_cases WHERE incident=?", (incident_id,)).fetchone():
                    conn.close()
                    return False
                normalized_status = str(status).upper()
                if (old_status not in ("UNREAD", "RECEIVED")
                        or normalized_status not in ("RECEIVED", "ACKNOWLEDGED", "DISMISSED")
                        or old_status == normalized_status):
                    conn.close()
                    return False
                operator_note = operator_note or old_note or ""
                now_utc = datetime.now(timezone.utc).isoformat(timespec="microseconds")
                cursor.execute(
                    """UPDATE alert_logs
                    SET action_taken=?, operator_note=?, status=?,
                        received_at=COALESCE(received_at,?),
                        received_by=COALESCE(received_by,?),
                        acknowledged_at=CASE WHEN ?='ACKNOWLEDGED' THEN ? ELSE acknowledged_at END,
                        dismissed_at=CASE WHEN ?='DISMISSED' THEN ? ELSE dismissed_at END,
                        dismissal_reason=CASE WHEN ?='DISMISSED' THEN ? ELSE dismissal_reason END
                    WHERE COALESCE(incident_id,id)=?""",
                    (action_taken, operator_note, normalized_status, now_utc, actor,
                     normalized_status, now_utc, normalized_status, now_utc,
                     normalized_status, operator_note, incident_id),
                )
                updated = cursor.rowcount > 0
                conn.commit()
                conn.close()
                for item in self.active_notifications:
                    if (item.get("incident_id") or item.get("id")) == incident_id:
                        item["action_taken"] = action_taken
                        item["operator_note"] = operator_note
                        item["status"] = status
                if updated and self.on_transition:
                    self.on_transition(incident_id, normalized_status)
                if updated and (normalized_status == "DISMISSED" or
                                (normalized_status == "ACKNOWLEDGED" and not keep_audio)):
                    with self.audio_lock:
                        current = self.live_incidents.get(cam_name)
                        if current and current.key == incident_id:
                            self.live_incidents.pop(cam_name)
                        self.acknowledged_cameras.add(cam_name)
                        if not self.silence_incident(incident_id) and not self.sounding_incidents:
                            self.silence_current()
                return updated
            except Exception as e:
                print(f"Lỗi cập nhật nhật ký xử lý vụ việc #{alert_id}: {e}")
                return False

    def acknowledge_all_pending(
        self, action_taken="Đã xác nhận cháy thật", operator_note="Xác nhận từ Trung tâm cảnh báo"
    ):
        """Đánh dấu tất cả cảnh báo đang chờ xử lý là ACKNOWLEDGED và ngắt ngay âm báo còi hú."""
        with self.db_lock:
            if getattr(self, "two_level", None) and self.two_level.active():
                return False
            self.silence_current()
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT DISTINCT camera_name,COALESCE(incident_id,id) FROM alert_logs WHERE status = 'UNREAD'"
                )
                affected = cursor.fetchall()
                for row in affected:
                    if row and row[0]:
                        self.acknowledged_cameras.add(str(row[0]))

                cursor.execute(
                    """
                    UPDATE alert_logs
                    SET status = 'ACKNOWLEDGED',
                        action_taken = ?,
                        operator_note = CASE WHEN operator_note = '' OR operator_note IS NULL THEN ? ELSE operator_note END
                    WHERE status = 'UNREAD'
                    """,
                    (action_taken, operator_note),
                )
                conn.commit()
                conn.close()
                if self.on_transition:
                    for _, key in affected:
                        self.on_transition(key, "ACKNOWLEDGED")
                for item in self.active_notifications:
                    if item.get("status") != "ACKNOWLEDGED":
                        item["status"] = "ACKNOWLEDGED"
                        item["action_taken"] = action_taken
                        if not item.get("operator_note"):
                            item["operator_note"] = operator_note
                return True
            except Exception as e:
                print(f"Lỗi xác nhận toàn bộ cảnh báo chờ xử lý: {e}")
                return False

    def get_all_alerts(
        self,
        limit=200,
        search_query="",
        camera_filter="",
        label_filter="",
        status_filter="",
        start_date="",
        end_date="",
        include_demo=True,
        event_id=None,
        demo_only=False,
    ):
        """Retrieves alert history from SQLite database with rich filtering."""
        results = []
        with self.db_lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()

                conditions = []
                params = []

                if event_id is not None:
                    conditions.append("id = ?")
                    params.append(int(event_id))

                if search_query:
                    conditions.append(
                        "(label LIKE ? OR timestamp LIKE ? OR action_taken LIKE ? OR camera_name LIKE ? OR operator_note LIKE ?)"
                    )
                    q = f"%{search_query}%"
                    params.extend([q, q, q, q, q])

                if camera_filter and camera_filter != "Tất cả":
                    conditions.append("camera_name = ?")
                    params.append(camera_filter)

                if label_filter and label_filter != "Tất cả":
                    conditions.append("UPPER(label) LIKE ?")
                    params.append(f"%{label_filter.upper()}%")

                if status_filter == "OPEN":
                    conditions.append("status IN ('UNREAD','RECEIVED')")
                elif status_filter and str(status_filter).upper() in ("UNREAD", "RECEIVED", "ACKNOWLEDGED", "DISMISSED"):
                    conditions.append("status = ?")
                    params.append(str(status_filter).upper())
                elif status_filter and status_filter != "Tất cả":
                    if status_filter == "Đã xác nhận":
                        conditions.append("status = 'ACKNOWLEDGED'")
                    elif status_filter == "Chưa xác nhận":
                        conditions.append("status = 'UNREAD'")
                    else:
                        conditions.append("action_taken = ?")
                        params.append(status_filter)

                if start_date:
                    conditions.append(" substr(timestamp, 1, 10) >= ? ")
                    params.append(str(start_date)[:10])

                if end_date:
                    conditions.append(" substr(timestamp, 1, 10) <= ? ")
                    params.append(str(end_date)[:10])

                if demo_only:
                    conditions.append("is_demo = 1")
                elif not include_demo:
                    conditions.append("COALESCE(is_demo, 0) = 0")

                where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
                sql = f"""
                    SELECT id, timestamp, COALESCE(camera_name, 'CAM-01'), label, confidence,
                           COALESCE(alert_level, 'FIRE'), image_path, status,
                           COALESCE(action_taken, 'Chưa xử lý'), COALESCE(operator_note, ''),
                           COALESCE(is_demo, 0), event_state, event_confirmed_at,
                           acknowledged_at, dismissed_at, dismissal_reason, COALESCE(incident_id,id), received_at, received_by, zone_name,
                           detection_floor, detection_area
                    FROM alert_logs
                    {where_clause}
                    ORDER BY id DESC LIMIT ?
                """
                params.append(limit)
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
                conn.close()
                for row in rows:
                    label_str = str(row[3])
                    is_demo_flag = int(row[10]) if row[10] is not None else 0
                    if "MÔ PHỎNG" in label_str.upper() or "TEST" in label_str.upper() or "DEMO" in label_str.upper():
                        is_demo_flag = 1
                    results.append(
                        {
                            "id": row[0],
                            "timestamp": row[1],
                            "camera_name": row[2] or "CAM-01",
                            "label": label_str,
                            "confidence": float(row[4]),
                            "alert_level": row[5] or "FIRE",
                            "image_path": row[6] or "",
                            "status": row[7] or "UNREAD",
                            "action_taken": row[8] or "Chưa xử lý",
                            "operator_note": row[9] or "",
                            "is_demo": is_demo_flag,
                            "event_state": row[11] or "CONFIRMED",
                            "event_confirmed_at": row[12],
                            "acknowledged_at": row[13],
                            "dismissed_at": row[14],
                            "dismissal_reason": row[15],
                            "incident_id": row[16],
                            "received_at": row[17],
                            "received_by": row[18],
                            "zone_name": row[19],
                            "detection_floor": row[20],
                            "detection_area": row[21],
                        }
                    )
            except Exception as e:
                print(f"Lỗi truy vấn CSDL lịch sử cảnh báo: {e}")
        return results

    def delete_alert(self, alert_id):
        """Deletes a specific alert record and its image file."""
        with self.db_lock:
            if getattr(self, "two_level", None) and any(
                    r["id"] == alert_id for r in self.two_level.active()):
                return False
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT image_path FROM alert_logs WHERE id = ?", (alert_id,))
                row = cursor.fetchone()
                if row and row[0] and os.path.exists(row[0]):
                    try:
                        os.remove(row[0])
                    except Exception:
                        pass
                cursor.execute("DELETE FROM alert_logs WHERE id = ?", (alert_id,))
                conn.commit()
                conn.close()
                self.active_notifications = [
                    x for x in self.active_notifications if x.get("id") != alert_id
                ]
                return True
            except Exception as e:
                print(f"Lỗi khi xóa bản ghi cảnh báo: {e}")
                return False

    def clear_all_alerts(self):
        """Clears all alert history and removes snapshot images."""
        with self.db_lock:
            if getattr(self, "two_level", None) and self.two_level.active():
                return False
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT image_path FROM alert_logs")
                rows = cursor.fetchall()
                for row in rows:
                    if row[0] and os.path.exists(row[0]):
                        try:
                            os.remove(row[0])
                        except Exception:
                            pass
                cursor.execute("DELETE FROM alert_logs")
                conn.commit()
                conn.close()
                self.active_notifications.clear()
                return True
            except Exception as e:
                print(f"Lỗi khi xóa toàn bộ lịch sử cảnh báo: {e}")
                return False

    def export_csv(self, filepath, alerts_list=None):
        """Exports alert records including camera name and incident response notes to a CSV file."""
        alerts = alerts_list if alerts_list is not None else self.get_all_alerts(limit=5000)
        try:
            with open(filepath, mode="w", newline="", encoding="utf-8-sig") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(
                    [
                        "ID",
                        "Thời Gian",
                        "Camera",
                        "Loại Phát Hiện",
                        "Mức Cảnh Báo",
                        "Độ Tin Cậy (%)",
                        "Trạng Thái Xác Nhận",
                        "Kết Quả Xử Lý Ca Trực",
                        "Ghi Chú Chi Tiết",
                        "Đường Dẫn Ảnh",
                        "Phân Loại Dữ Liệu",
                    ]
                )
                for a in alerts:
                    writer.writerow(
                        [
                            a["id"],
                            a["timestamp"],
                            a.get("camera_name", "CAM-01"),
                            a["label"],
                            a.get("alert_level", "FIRE"),
                            f"{float(a['confidence']) * 100:.1f}%",
                            "Đã xác nhận" if a.get("status") == "ACKNOWLEDGED" else "Chưa xác nhận",
                            a.get("action_taken", "Chưa xử lý"),
                            a.get("operator_note", ""),
                            a.get("image_path", ""),
                            "Dữ liệu Demo/Test" if a.get("is_demo") else "Dữ liệu Thực tế",
                        ]
                    )
            return True, f"Đã xuất {len(alerts)} bản ghi ra file: {filepath}"
        except Exception as e:
            return False, f"Lỗi khi xuất file CSV: {e}"
