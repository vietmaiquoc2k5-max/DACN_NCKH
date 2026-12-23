import pytest

from src.telegram_alerts import format_telegram_alert


@pytest.mark.parametrize("demo", [True, False])
def test_level_two_uses_only_event_floor_even_for_legacy_payload(demo):
    event = dict(id=4028, camera_name="CAM-02", label="SMOKE", confidence=0.3811,
                 is_demo=demo, escalation_source="AUTO", detection_floor="TẦNG 2",
                 detection_area="Tầng 2", building_summary="Cấp 2 · Nhà xe, Tầng 6, Tầng 2")
    message = format_telegram_alert(event)
    assert "CẤP 2" in message and "CAM-02" in message
    assert ("[DIỄN TẬP]" in message) == demo
    assert "Tầng phát hiện: TẦNG 2" in message
    assert "Khu vực:" not in message
    assert "Nhà xe" not in message and "Tầng 6" not in message
    assert "Khu vực: Sảnh" in format_telegram_alert(dict(event, detection_area="Sảnh"))
