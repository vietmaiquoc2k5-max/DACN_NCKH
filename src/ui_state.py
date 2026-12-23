"""Pure UI state helpers that keep preview selection separate from camera workers."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Iterable, List


PREVIEW_LAYOUTS = (1, 4, 9)
_VIETNAM_TIMEZONE = ZoneInfo("Asia/Ho_Chi_Minh")


def preview_send_fps(history, snap, now, *, record=True):
    """Per-session rate of distinct JPEGs submitted to Streamlit, not browser ACKs."""
    cid = snap["cam_id"]
    generation = snap.get("capture_generation")
    frame = snap.get("display_frame_id")
    previous, last, ticks = history.get(cid, (None, None, []))
    if generation != previous:
        last, ticks = None, []
    ticks = [t for t in ticks if now - t <= 3.0]
    if record and frame is not None and frame != last and snap.get("jpeg_b64"):
        ticks.append(now)
        last = frame
    history[cid] = (generation, last, ticks)
    if len(ticks) >= 2 and now > ticks[0]:
        return round((len(ticks) - 1) / (now - ticks[0]), 1)
    return None


def normalize_preview_layout_count(value, default: int = 4) -> int:
    """Return a supported preview layout even when Streamlit supplies a cleared value."""
    try:
        count = int(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return count if count in PREVIEW_LAYOUTS else default


def visible_preview_ids(camera_ids: Iterable[str], layout_count: int) -> List[str]:
    """Return only the selected camera IDs that fit in the requested preview grid.

    This function deliberately has no camera manager dependency: changing the
    visible grid can never start, stop, or recreate an inference worker.
    """
    if layout_count not in PREVIEW_LAYOUTS:
        raise ValueError(f"Unsupported camera preview layout: {layout_count}")
    return list(camera_ids)[:layout_count]


def format_display_timestamp(value) -> str:
    """Format a UTC database timestamp for display in Vietnam local time.

    Naive database timestamps are UTC, matching the event and delivery writers.
    The input is never mutated, so this helper is safe for display-only use.
    """
    if value is None or value == "":
        return "Chưa rõ thời gian"
    if isinstance(value, datetime):
        parsed = value
    else:
        text = str(value).strip()
        if not text:
            return "Chưa rõ thời gian"
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return text
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(_VIETNAM_TIMEZONE).strftime("%H:%M:%S – %d/%m/%Y")


def camera_lifecycle_info(snap, is_monitoring: bool):
    """Map backend worker states to the dashboard's four connection colors."""
    raw_status = str(snap.get("status", "DISCONNECTED")).upper()
    lifecycle = str(snap.get("lifecycle_state", "STOPPED")).upper()

    if raw_status == "CONNECTED":
        return "RUNNING", "Đang giám sát", "fw-pill-running"
    if raw_status == "ERROR" or lifecycle == "ERROR":
        return "ERROR", "Lỗi kết nối", "fw-pill-error"
    if raw_status == "RECONNECTING" or lifecycle == "RECONNECTING":
        if lifecycle == "CONNECTING" or snap.get("reconnect_attempts", 0) == 0:
            return "CONNECTING", "Đang kết nối", "fw-pill-connecting"
        return "RECONNECTING", "Đang kết nối lại", "fw-pill-connecting"
    if raw_status == "CONNECTING" or lifecycle == "CONNECTING":
        return "CONNECTING", "Đang kết nối", "fw-pill-connecting"
    if raw_status == "PAUSED" or lifecycle == "PAUSED":
        return "PAUSED", "Đã tạm dừng", "fw-pill-stopped"
    return "STOPPED", "Chưa kết nối", "fw-pill-stopped"


def zone_status(config, snapshot, running):
    """A stopped stream may retain its last positive inference."""
    if not config.enabled:
        return "idle", "Đã tắt"
    if config.source_type == "UNASSIGNED":
        return "idle", "Chưa gán nguồn"
    state, text, _ = camera_lifecycle_info(snapshot, running)
    if not running or state != "RUNNING":
        if not running and state == "RUNNING":
            return "idle", "Đã dừng"
        return ("fault" if state in ("ERROR", "RECONNECTING") else "idle"), text
    if not snapshot.get("capture_healthy"):
        return "fault", "Mất tín hiệu"
    level = snapshot.get("alert_level")
    if level == "FIRE":
        label = snapshot.get("primary_label")
        return "danger", {"SMOKE": "Phát hiện khói", "FIRE": "Phát hiện lửa"}.get(label, "Cảnh báo")
    if level == "SUSPECT":
        return "suspect", "Nghi vấn"
    if level == "SAFE":
        return "live", "Đang giám sát"
    return "fault", "AI chưa sẵn sàng"


def event_ai_confirmation_label(event) -> str:
    """Describe the recorded AI verification level independently of operator handling."""
    level = str(event.get("alert_level") or "").upper()
    if level == "FIRE":
        return "AI: Đã xác nhận"
    if level == "SUSPECT":
        return "AI: Nghi ngờ"
    return "AI: Chưa xác nhận"


def event_operator_handling_label(event) -> str:
    """Describe only the persisted human workflow state."""
    status = str(event.get("status") or "").upper()
    return {
        "UNREAD": "Người xử lý: Chờ xử lý",
        "RECEIVED": "Người xử lý: Đã tiếp nhận",
        "ACKNOWLEDGED": "Người xử lý: Đã xác nhận",
        "DISMISSED": "Người xử lý: Đã bỏ qua",
    }.get(status, "Người xử lý: Chưa rõ")
