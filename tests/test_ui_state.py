import pytest

from src.ui_state import (
    PREVIEW_LAYOUTS,
    camera_lifecycle_info,
    event_ai_confirmation_label,
    event_operator_handling_label,
    format_display_timestamp,
    normalize_preview_layout_count,
    visible_preview_ids,
)


@pytest.mark.parametrize("layout_count", PREVIEW_LAYOUTS)
def test_preview_layout_only_selects_visible_camera_ids(layout_count):
    selected = [f"CAM-{index:02}" for index in range(1, 10)]

    visible = visible_preview_ids(selected, layout_count)

    assert visible == selected[:layout_count]
    assert selected == [f"CAM-{index:02}" for index in range(1, 10)]


def test_preview_layout_rejects_unsupported_count():
    with pytest.raises(ValueError, match="Unsupported camera preview layout"):
        visible_preview_ids(["CAM-01"], 6)


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, 4), ("9", 9), (1, 1), (6, 4), ("invalid", 4)],
)
def test_preview_layout_count_normalizes_cleared_or_unsupported_values(value, expected):
    assert normalize_preview_layout_count(value) == expected


@pytest.mark.parametrize(
    ("snapshot", "expected"),
    [
        ({"status": "DISCONNECTED", "lifecycle_state": "STOPPED"}, ("STOPPED", "Chưa kết nối", "fw-pill-stopped")),
        ({"status": "CONNECTING", "lifecycle_state": "CONNECTING"}, ("CONNECTING", "Đang kết nối", "fw-pill-connecting")),
        ({"status": "RECONNECTING", "lifecycle_state": "RECONNECTING", "reconnect_attempts": 2}, ("RECONNECTING", "Đang kết nối lại", "fw-pill-connecting")),
        ({"status": "CONNECTED", "lifecycle_state": "RUNNING"}, ("RUNNING", "Đang giám sát", "fw-pill-running")),
        ({"status": "ERROR", "lifecycle_state": "ERROR"}, ("ERROR", "Lỗi kết nối", "fw-pill-error")),
    ],
)
def test_camera_lifecycle_colors_follow_backend_state(snapshot, expected):
    assert camera_lifecycle_info(snapshot, is_monitoring=True) == expected


def test_timestamp_is_converted_from_utc_to_vietnam_time_without_mutating_input():
    source = "2026-11-30T10:15:30.123456+00:00"

    assert format_display_timestamp(source) == "17:15:30 – 30/11/2026"
    assert source == "2026-11-30T10:15:30.123456+00:00"


def test_naive_database_timestamp_is_treated_as_utc_and_invalid_value_is_preserved():
    assert format_display_timestamp("2026-11-30 10:15:30") == "17:15:30 – 30/11/2026"
    assert format_display_timestamp("legacy-value") == "legacy-value"


@pytest.mark.parametrize(
    ("event", "ai_label", "operator_label"),
    [
        ({"alert_level": "FIRE", "status": "UNREAD"}, "AI: Đã xác nhận", "Người xử lý: Chờ xử lý"),
        ({"alert_level": "SUSPECT", "status": "ACKNOWLEDGED"}, "AI: Nghi ngờ", "Người xử lý: Đã xác nhận"),
        ({"alert_level": "SAFE", "status": "DISMISSED"}, "AI: Chưa xác nhận", "Người xử lý: Đã bỏ qua"),
    ],
)
def test_ai_confirmation_and_operator_handling_are_independent(event, ai_label, operator_label):
    assert event_ai_confirmation_label(event) == ai_label
    assert event_operator_handling_label(event) == operator_label


def test_floor_board_does_not_display_stale_fire():
    from types import SimpleNamespace
    from src.ui_state import zone_status

    cfg = SimpleNamespace(enabled=True, source_type="VIDEO_TEST")
    snap = dict(status="CONNECTED", alert_level="FIRE", primary_label="SMOKE", capture_healthy=True)
    assert zone_status(cfg, snap, True) == ("danger", "Phát hiện khói")
    assert zone_status(cfg, snap, False)[0] == "idle"
    snap["capture_healthy"] = False
    assert zone_status(cfg, snap, True)[0] == "fault"
