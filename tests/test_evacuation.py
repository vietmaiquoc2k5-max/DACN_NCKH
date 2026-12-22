from io import BytesIO
from types import SimpleNamespace

import pytest
from PIL import Image

from src.evacuation import FloorPlans, alert_mode, EXIT_GUIDE


def test_plan_storage(tmp_path):
    path = tmp_path / "station.db"
    plans = FloorPlans(path)
    buf = BytesIO()
    Image.new("RGB", (24, 36)).save(buf, format="PNG")
    plans.publish("Tầng   3", buf.getvalue())
    assert FloorPlans(path).floors() == ["Tầng 3"]
    assert plans.read("Tầng 2") is None
    with pytest.raises(ValueError):
        plans.publish("Tầng 3", b"not an image")
    assert plans.read("Tầng 3")[0] == buf.getvalue()
    plans.withdraw("Tầng 3")
    assert not plans.floors()


def test_drill_never_overrides_live():
    workers = {k: SimpleNamespace(config=SimpleNamespace(source_type=v))
               for k, v in (("A", "VIDEO_TEST"), ("B", "WEBCAM"))}
    assert alert_mode([], workers, {}) == (None, [])
    assert alert_mode(["A"], workers, {}) == ("demo", ["A"])
    assert alert_mode(["A", "B"], workers, {}) == ("live", ["B"])
    assert alert_mode(["A"], workers, {10: "B"})[0] == "live"
    assert alert_mode([], workers, {12: "[KIỂM THỬ] A"})[0] == "demo"


def test_route_scoped_to_floor_and_telegram(tmp_path):
    from src.telegram_alerts import format_telegram_alert
    plans = FloorPlans(tmp_path / "station.db")
    with pytest.raises(ValueError):
        plans.set_route("Tầng 2", "", "Điểm B")
    plans.set_route("Tầng 2", "Lối A hoặc lối B", "Điểm B")
    assert plans.floors() == ["Tầng 2"]
    assert plans.route("Tầng 1") is None
    event = dict(id=17, label="SMOKE", camera_name="CAM-03", detection_floor="Tầng 2",
                 detection_area="Kho", evacuation_route=plans.route("Tầng 2"))
    for demo in (True, False):
        message = format_telegram_alert(dict(event, is_demo=demo))
        assert all(value in message for value in ("CAM-03", "Tầng 2", "Kho", "KHÓI", "Lối A hoặc lối B", "Điểm B"))
        assert len(message) <= 1024
    plans.remove_route("Tầng 2")
    assert not plans.floors()
    assert "Chưa gán tầng" in format_telegram_alert(dict(event, detection_floor="", evacuation_route=None))


def test_telegram_drill_and_live_guidance():
    from src.telegram_alerts import format_telegram_alert
    event = {"id": 1, "label": "SMOKE"}
    live = format_telegram_alert(event)
    demo = format_telegram_alert(dict(event, is_demo=True))
    assert EXIT_GUIDE in live and "114" in live
    assert EXIT_GUIDE in demo and "KIỂM THỬ" in demo and "114" not in demo
