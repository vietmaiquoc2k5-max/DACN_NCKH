"""Static, operator-supplied evacuation plans. Camera detections cannot verify a route."""
from contextlib import closing
from io import BytesIO
import sqlite3


EXIT_GUIDE = ("Theo biển EXIT và hướng dẫn của lực lượng PCCC. Dùng thang bộ thoát hiểm, "
              "không dùng thang máy. Nếu gặp khói hoặc lửa chắn đường, tìm lối thoát khác.")
EMERGENCY = "Khi có cháy, báo động cho mọi người và gọi 114 từ nơi an toàn. Nêu địa chỉ, tầng và vị trí."
TRAPPED = ("Nếu bị kẹt, không mở cửa nóng hoặc có khói lùa vào. Đóng cửa ngăn khói, "
           "bịt khe cửa và ra hiệu từ cửa sổ hoặc ban công để cứu hộ tìm thấy bạn.")


def detection_text(label):
    return {"FIRE": "Phát hiện lửa", "SMOKE": "Phát hiện khói"}.get(
        str(label).upper(), "Phát hiện lửa hoặc khói")


def route_text(floor, route):
    if not floor:
        return "Chưa gán tầng cho camera. Xem biển EXIT tại chỗ."
    if not route:
        return f"{floor} chưa có hướng dẫn bằng chữ. Xem sơ đồ và biển EXIT tại chỗ."
    return (f"Phương án cho người ở {floor} · Chỉ đi nếu lối còn thông, không có khói hoặc lửa.\n"
            f"{route['directions']}\nĐiểm tập kết: {route['assembly']}")


def alert_mode(fire_ids, workers, sirens):
    real, demo = [], []
    for cid in fire_ids:
        worker = workers.get(cid)
        if worker:
            (demo if worker.config.source_type == "VIDEO_TEST" else real).append(cid)
    if real or any(not source.startswith("[KIỂM THỬ] ") for source in sirens.values()):
        return "live", real
    if demo or sirens:
        return "demo", demo
    return None, []


def validate_plan(raw):
    from PIL import Image, JpegImagePlugin, PngImagePlugin
    if not raw or len(raw) > 8 * 1024 * 1024:
        raise ValueError("Chọn ảnh PNG hoặc JPEG tối đa 8 MB.")
    # Use the format-specific readers to avoid YOLO's Image.open HEIF fallback.
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        reader = PngImagePlugin.PngImageFile
    elif raw.startswith(b"\xff\xd8\xff"):
        reader = JpegImagePlugin.JpegImageFile
    else:
        raise ValueError("Hãy chọn sơ đồ PNG hoặc JPEG hợp lệ.")
    try:
        with reader(BytesIO(raw)) as img:
            if img.width * img.height > 16000000 or getattr(img, "is_animated", False):
                raise ValueError("Dùng ảnh tĩnh tối đa 16 triệu điểm ảnh.")
            img.load()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Không đọc được sơ đồ. Hãy chọn ảnh PNG hoặc JPEG hợp lệ.") from exc


class FloorPlans:
    def __init__(self, db_path):
        self.db_path = db_path
        with closing(sqlite3.connect(db_path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS evacuation_plans (
                floor TEXT PRIMARY KEY, image BLOB NOT NULL, updated_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS evacuation_routes (
                floor TEXT PRIMARY KEY, directions TEXT NOT NULL, assembly TEXT NOT NULL,
                updated_at TEXT NOT NULL)""")

            db.execute("""CREATE TABLE IF NOT EXISTS evacuation_route_reviews (
                floor TEXT PRIMARY KEY, directions TEXT NOT NULL, assembly TEXT NOT NULL)""")

    def floors(self):
        with closing(sqlite3.connect(self.db_path)) as db:
            return [r[0] for r in db.execute(
                "SELECT floor FROM evacuation_plans UNION SELECT floor FROM evacuation_routes ORDER BY floor")]

    def route(self, floor, *, for_review=False):
        with closing(sqlite3.connect(self.db_path, timeout=0.25)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM evacuation_routes WHERE floor=?", (floor,)).fetchone()
            if row and not for_review and not db.execute(
                    "SELECT 1 FROM evacuation_route_reviews WHERE floor=? AND directions=? AND assembly=?",
                    (floor, row["directions"], row["assembly"])).fetchone():
                return None
            return dict(row) if row else None

    def set_route(self, floor, directions, assembly):
        floor, directions, assembly = (" ".join(s.split()) for s in (floor, directions, assembly))
        if not (0 < len(floor) <= 40 and 0 < len(directions) <= 240 and 0 < len(assembly) <= 70):
            raise ValueError("Cần có tên tầng, hướng thoát và điểm tập kết trong giới hạn ký tự.")
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("INSERT OR REPLACE INTO evacuation_routes VALUES (?,?,?,CURRENT_TIMESTAMP)",
                       (floor, directions, assembly))
            db.execute("INSERT OR REPLACE INTO evacuation_route_reviews VALUES (?,?,?)",
                       (floor, directions, assembly))

    def remove_route(self, floor):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("DELETE FROM evacuation_routes WHERE floor=?", (floor,))
            db.execute("DELETE FROM evacuation_route_reviews WHERE floor=?", (floor,))

    def read(self, floor):
        with closing(sqlite3.connect(self.db_path)) as db:
            return db.execute("SELECT image,updated_at FROM evacuation_plans WHERE floor=?", (floor,)).fetchone()

    def publish(self, floor, raw):
        floor = " ".join(floor.split())
        if not floor or len(floor) > 40:
            raise ValueError("Tên tầng phải có từ 1 đến 40 ký tự.")
        validate_plan(raw)
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("INSERT OR REPLACE INTO evacuation_plans VALUES (?, ?, CURRENT_TIMESTAMP)", (floor, raw))

    def withdraw(self, floor):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("DELETE FROM evacuation_plans WHERE floor=?", (floor,))
