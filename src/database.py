"""Module quản lý cơ sở dữ liệu SQLite cho lịch sử sự kiện cháy/khói (`src/database.py`).

Tái sử dụng và mở rộng `AlertManager` từ `alert_manager.py`, cung cấp các truy vấn thống kê,
bộ lọc đa chiều (ngày, camera, loại đối tượng, trạng thái xác nhận) và phân tách dữ liệu thật vs demo.
"""
import os
import sqlite3
from contextlib import closing
from typing import List, Dict, Any, Optional
from alert_manager import AlertManager


class EventDatabase:
    """Lớp truy xuất và thống kê dữ liệu sự kiện SQLite cho Web Dashboard."""

    def __init__(self, alert_manager: Optional[AlertManager] = None, db_path: str = "alerts.db"):
        self.alert_manager = alert_manager or AlertManager(db_path=db_path)
        self.db_path = self.alert_manager.db_path

    def record_event(
        self,
        frame,
        camera_name: str,
        label: str,
        confidence: float,
        alert_level: str = "FIRE",
        is_demo: int = 0,
        event_confirmed_at: Optional[str] = None,
        ticket=None,
        zone_name: Optional[str] = None,
        detection_floor: Optional[str] = None,
        detection_area: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Ghi nhận một sự kiện cảnh báo mới kèm ảnh chụp bằng chứng vào SQLite."""
        return self.alert_manager.save_alert_event(
            frame=frame,
            label=label,
            confidence=confidence,
            camera_name=camera_name,
            alert_level=alert_level,
            is_demo=is_demo,
            event_confirmed_at=event_confirmed_at,
            ticket=ticket,
            zone_name=zone_name,
            detection_floor=detection_floor,
            detection_area=detection_area,
        )

    def alarm_locations(self, event_ids):
        if not event_ids:
            return {}
        with closing(sqlite3.connect(self.db_path, timeout=0.25)) as db:
            db.row_factory = sqlite3.Row
            marks = ",".join("?" for _ in event_ids)
            rows = db.execute(f"""SELECT id,label,camera_name,detection_floor,detection_area,zone_name
                FROM alert_logs WHERE id IN ({marks})""", tuple(event_ids))
            return {row["id"]: dict(row) for row in rows}

    def latest_by_source(self):
        """Read both high-water marks in one snapshot without loading evidence."""
        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT id, camera_name, label, timestamp, COALESCE(is_demo, 0)
                FROM alert_logs WHERE id IN (
                    (SELECT MAX(id) FROM alert_logs WHERE COALESCE(is_demo, 0) = 0),
                    (SELECT MAX(id) FROM alert_logs WHERE is_demo = 1)
                )
            """)
            return {bool(demo): (eid, camera, label, stamp)
                    for eid, camera, label, stamp, demo in rows}

    def hourly_events(self, start, end):
        """Return only hourly totals, including delayed writes in the requested interval."""
        with closing(sqlite3.connect(self.db_path, timeout=0.5)) as conn:
            rows = conn.execute("""
                SELECT CAST(strftime('%s', COALESCE(NULLIF(event_confirmed_at,''),timestamp))
                            AS INTEGER) / 3600 AS bucket, label, COUNT(*)
                FROM alert_logs
                WHERE COALESCE(is_demo,0)=0 AND bucket >= ? AND bucket < ?
                GROUP BY bucket, label
            """, (start, end))
            counts = {"FIRE": [0] * (end - start), "SMOKE": [0] * (end - start)}
            for bucket, label, total in rows:
                label = str(label).upper()
                if "MÔ PHỎNG" in label or "TEST" in label or "DEMO" in label:
                    continue
                if "FIRE" in label or "LỬA" in label:
                    counts["FIRE"][bucket - start] += total
                elif "SMOKE" in label or "KHÓI" in label:
                    counts["SMOKE"][bucket - start] += total
            return counts

    def overview_snapshot(self):
        """Keep live reads off the evidence writer's lock. Only fetch three full cards."""
        with closing(sqlite3.connect(self.db_path, timeout=0.35)) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute("BEGIN")
            rows = conn.execute("""
                SELECT id, COALESCE(incident_id,id), status, label FROM alert_logs
                WHERE COALESCE(is_demo,0)=0 ORDER BY id DESC LIMIT 5000
            """)
            pending, recent = set(), {}
            for eid, incident, status, label in rows:
                label = str(label).upper()
                if "MÔ PHỎNG" in label or "TEST" in label or "DEMO" in label:
                    continue
                if status in ("UNREAD", "RECEIVED"):
                    pending.add(incident)
                if len(recent) < 3 or incident in recent:
                    recent.setdefault(incident, [eid, 0])[1] += 1
            cards = []
            for incident, (eid, sightings) in recent.items():
                row = conn.execute("""
                    SELECT id, timestamp, event_confirmed_at, camera_name, zone_name, label,
                           image_path, status FROM alert_logs WHERE id=?
                """, (eid,)).fetchone()
                cards.append(dict(row, incident_id=incident, sightings=sightings))
            return len(pending), cards

    def query_events(
        self,
        limit: int = 500,
        search_query: str = "",
        camera_filter: str = "Tất cả",
        label_filter: str = "Tất cả",
        status_filter: str = "Tất cả",
        start_date: str = "",
        end_date: str = "",
        include_demo: bool = False,
        demo_only: bool = False,
    ) -> List[Dict[str, Any]]:
        """Truy vấn danh sách sự kiện với bộ lọc theo ngày, camera, loại phát hiện và trạng thái."""
        return self.alert_manager.get_all_alerts(
            limit=limit,
            search_query=search_query,
            camera_filter=camera_filter,
            label_filter=label_filter,
            status_filter=status_filter,
            start_date=start_date,
            end_date=end_date,
            include_demo=include_demo,
            demo_only=demo_only,
        )

    def confirm_event(self, event_id: int, action_taken: str = "Đã xác nhận cháy thật", note: str = "") -> bool:
        """Đánh dấu sự kiện là đã xác nhận, lưu ghi chú xử lý và tắt ngay còi báo động."""
        ok = self.alert_manager.update_alert_action(
            alert_id=event_id,
            action_taken=action_taken,
            operator_note=note,
            status="ACKNOWLEDGED",
        )
        return ok

    def dismiss_event(self, event_id: int, note: str = "Báo động giả / Đã bỏ qua") -> bool:
        """Đánh dấu sự kiện là báo động giả / bỏ qua và tắt ngay còi báo động."""
        ok = self.alert_manager.update_alert_action(
            alert_id=event_id,
            action_taken="Báo động giả (Đã bỏ qua)",
            operator_note=note,
            status="DISMISSED",
        )
        return ok

    def acknowledge_all_pending(
        self, action_taken: str = "Đã xác nhận cháy thật", note: str = "Xác nhận từ Trung tâm cảnh báo"
    ) -> bool:
        """Xác nhận toàn bộ sự kiện đang chờ xử lý và tắt ngay còi báo động."""
        ok = self.alert_manager.acknowledge_all_pending(
            action_taken=action_taken, operator_note=note
        )
        return ok

    def delete_event(self, event_id: int) -> bool:
        """Xóa một sự kiện và ảnh bằng chứng tương ứng."""
        return self.alert_manager.delete_alert(event_id)

    def clear_all(self) -> bool:
        """Xóa toàn bộ lịch sử sự kiện."""
        return self.alert_manager.clear_all_alerts()

    def export_to_csv(self, filepath: str, events: Optional[List[Dict[str, Any]]] = None):
        """Xuất danh sách sự kiện ra file CSV."""
        return self.alert_manager.export_csv(filepath, alerts_list=events)

    def get_summary_statistics(self) -> Dict[str, Any]:
        """Thống kê tổng quan số lượng sự kiện, phân biệt rõ dữ liệu thực tế và dữ liệu demo/test."""
        all_records = self.alert_manager.get_all_alerts(limit=5000, include_demo=True)
        real_records = [r for r in all_records if not r.get("is_demo")]
        demo_records = [r for r in all_records if r.get("is_demo")]

        fire_count = sum(1 for r in real_records if "FIRE" in str(r.get("label", "")).upper() or "LỬA" in str(r.get("label", "")).upper())
        smoke_count = sum(1 for r in real_records if "SMOKE" in str(r.get("label", "")).upper() or "KHÓI" in str(r.get("label", "")).upper())
        confirmed_count = sum(1 for r in real_records if r.get("status") == "ACKNOWLEDGED")
        unconfirmed_count = sum(1 for r in real_records if r.get("status") in ("UNREAD", "RECEIVED"))
        dismissed_count = sum(1 for r in real_records if r.get("status") == "DISMISSED")

        return {
            "total_all": len(all_records),
            "total_real": len(real_records),
            "total_demo": len(demo_records),
            "real_fire": fire_count,
            "real_smoke": smoke_count,
            "confirmed": confirmed_count,
            "unconfirmed": unconfirmed_count,
            "dismissed": dismissed_count,
            "real_records": real_records,
            "all_records": all_records,
        }

