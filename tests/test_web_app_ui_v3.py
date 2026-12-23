import socket
import time
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.element_tree import ButtonGroup

import src.camera_manager as camera_manager
import src.config as app_config
import src.database as database


@pytest.mark.integration
def test_navigation_and_preview_layout_keep_camera_workers_unchanged(tmp_path, monkeypatch):
    # Streamlit 1.50 AppTest serializes single-select segmented controls as ints,
    # while its ButtonGroup serializer assumes a list. Keep the test adapter
    # compatible with the widget's single-selection value.
    monkeypatch.setattr(
        ButtonGroup,
        "indices",
        property(
            lambda widget: [
                widget.options.index(widget.format_func(value))
                for value in (widget.value if isinstance(widget.value, (list, tuple)) else [widget.value])
            ]
        ),
    )
    project_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(project_root)
    monkeypatch.setattr("src.web_access.local_peer", lambda address: True)
    monkeypatch.setenv("FIREWATCH_DB_PATH", str(tmp_path / "ui_v3_alerts.db"))
    monkeypatch.setenv("FIREWATCH_MODEL_PATH", "best.pt")
    monkeypatch.setenv("WEB_PUSH_ENABLED", "false")
    monkeypatch.delenv("FIREWATCH_START_CAMERAS", raising=False)
    captures = {index: Mock() for index in (7, 8)}

    def read_frame():
        time.sleep(0.02)
        return True, np.full((32, 32, 3), 80, dtype=np.uint8)

    for capture in captures.values():
        capture.isOpened.return_value = True
        capture.read.side_effect = read_frame

    def open_capture(index, backend):
        return captures.get(index)

    capture_open = Mock(side_effect=open_capture)
    monkeypatch.setattr(camera_manager.cv2, "VideoCapture", capture_open)
    synthetic_video = str(tmp_path / "synthetic_test_video.mp4")
    monkeypatch.setattr(
        app_config,
        "get_available_test_videos",
        lambda: {"Video tổng hợp": synthetic_video},
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        monkeypatch.setenv("FIREWATCH_API_PORT", str(sock.getsockname()[1]))

    instances = []
    start_calls = []
    event_queries = []
    original_init = camera_manager.MultiCameraManager.__init__
    original_start = camera_manager.MultiCameraManager.start_monitoring
    assigned_test_videos = []
    original_query = database.EventDatabase.query_events

    def tracked_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        instances.append(self)

    def tracked_start(self, *args, **kwargs):
        start_calls.append(args)
        return original_start(self, *args, **kwargs)

    def tracked_test_video_assignment(self, camera_id, video_path, auto_start=False):
        assigned_test_videos.append((camera_id, video_path, auto_start))
        return True, "Synthetic test video assigned"

    def tracked_query(self, *args, **kwargs):
        event_queries.append((args, kwargs))
        return original_query(self, *args, **kwargs)

    monkeypatch.setattr(camera_manager.MultiCameraManager, "__init__", tracked_init)
    monkeypatch.setattr(camera_manager.MultiCameraManager, "start_monitoring", tracked_start)
    monkeypatch.setattr(
        camera_manager.MultiCameraManager,
        "assign_test_video_to_camera",
        tracked_test_video_assignment,
    )
    monkeypatch.setattr(database.EventDatabase, "query_events", tracked_query)

    app = AppTest.from_file(str(project_root / "web_app.py"), default_timeout=90).run()
    assert not app.exception, [exception.message for exception in app.exception]
    navigation = [
        "Tổng quan",
        "Giám sát camera",
        "Cảnh báo & lịch sử",
        "Quản lý camera",
        "Kết nối Telegram",
        "Cài đặt hệ thống",
    ]
    assert len(instances) == 1
    manager = instances[0]
    app.button(key="overview_open_telegram").click().run()
    assert not app.exception
    assert app.session_state.nav_page == "Kết nối Telegram"
    app.radio(key="fw_navigation_v3").set_value("Tổng quan").run()
    assert app.session_state.nav_page == "Tổng quan"
    capture_open.assert_not_called()
    manager_id = id(manager)
    workers = {camera_id: id(worker) for camera_id, worker in manager.workers.items()}
    assert all(not worker.running for worker in manager.workers.values())

    accounts = manager.web_accounts
    secret = "test_credentials_1234"
    accounts.save(None, True, "owner", secret, "admin")
    owner = accounts.login("owner", secret)
    app.session_state["_fw_auth"] = owner
    app.radio(key="fw_navigation_v3").set_value("Quản trị trạm").run()
    assert not app.exception
    role_picker = next(widget for widget in app.selectbox if widget.label == "Vai trò")
    assert role_picker.options == ["Admin", "Quản lý"]
    assert role_picker.value == "manager"
    sample = manager.event_db.record_event(None, "CAM-01", "SMOKE", .88)
    accounts.save(owner, True, "supervisor", secret, "manager")
    limited = AppTest.from_file(str(project_root / "web_app.py"), default_timeout=90)
    limited.session_state["_fw_auth"] = accounts.login("supervisor", secret)
    limited.run()
    assert not limited.exception
    assert limited.session_state["nav_page"] == "Tổng quan"
    assert len(limited.radio(key="fw_navigation_v3").options) == 3
    assert not any(btn.key in ("overview_start_all", "overview_open_telegram") for btn in limited.button)
    assert any('fw-building' in m.value for m in limited.markdown)
    from io import BytesIO
    from PIL import Image
    plan = BytesIO()
    Image.new("RGB", (120, 120)).save(plan, format="PNG")
    manager.floor_plans.publish("Tầng 3", plan.getvalue())
    with monkeypatch.context() as drill:
        drill.setattr(manager.alert_manager, "active_sirens", lambda: {12: "[KIỂM THỬ] CAM-01"})
        limited.run()
        assert not limited.exception
        assert not any("DIỄN TẬP" in item.value for item in limited.markdown)
        assert not any(w.key == "exit_floor_active" for w in limited.selectbox)
        drill.setattr(manager.alert_manager, "active_sirens", lambda: {12: "CAM-01"})
        limited.run()
        assert limited.selectbox(key="exit_floor_active").value is None
        limited.selectbox(key="exit_floor_active").set_value("Tầng 3").run()
        assert not limited.exception
        assert any("Sơ đồ tĩnh" in item.value for item in limited.warning)
    limited.run()
    limited.button(key="open_floor").click().run()
    assert limited.session_state["nav_page"] == "Giám sát camera"
    assert not limited.exception
    assert not any(btn.key in ("monitor_start_all", "monitor_stop_all", "v3_test_assign")
                   or "camera_action" in (btn.key or "") for btn in limited.button)
    limited.radio(key="fw_navigation_v3").set_value("Cảnh báo & lịch sử").run()
    assert not limited.exception
    assert limited.button(key=f"pending_silence_{sample['id']}").disabled
    limited.button(key=f"pending_receive_{sample['id']}").click().run()
    assert not limited.exception
    received = manager.alert_manager.get_all_alerts(event_id=sample["id"])[0]
    assert received["status"] == "RECEIVED" and received["received_by"] == "supervisor"
    assert any(btn.key == f"pending_ack_{sample['id']}" for btn in limited.button)
    limited.button(key=f"pending_ack_{sample['id']}").click().run()
    assert not limited.exception
    assert manager.alert_manager.get_all_alerts(event_id=sample["id"])[0]["status"] == "ACKNOWLEDGED"
    limited.radio(key="v3_event_view").set_value("Lịch sử sự kiện").run()
    limited.button(key="generate_pdf").click().run()
    assert not limited.exception and limited.session_state["_report_pdf"][1].startswith(b"%PDF")
    accounts.save(owner, True, "supervisor", "", "manager", False, editing=True)
    limited.run()
    assert not limited.exception and any(w.key == "login_user" for w in limited.text_input)
    event_queries.clear()
    capture_open.assert_not_called()

    for page in navigation[1:]:
        if page == "Giám sát camera":
            app.session_state["preview_cams"] = []
        nav_widget = next(
            widget for widget in app.radio if widget.label == "Điều hướng hệ thống:"
        )
        nav_widget.set_value(page)
        app.run()
        assert not app.exception, f"{page}: {[exception.message for exception in app.exception]}"
        assert app.session_state["nav_page"] == page
        assert id(instances[-1]) == manager_id
        assert {camera_id: id(worker) for camera_id, worker in manager.workers.items()} == workers

        if page == "Giám sát camera":
            assert not any(b.key in ("start_video_demo", "stop_video_demo") for b in app.button)
            source_mode = next(widget for widget in app.radio if widget.label == "Nguồn video thử")
            source_mode.set_value("Video có sẵn")
            app.run()
            video_widget = next(widget for widget in app.selectbox if widget.label == "Video")
            video_widget.set_value("Video tổng hợp")
            app.run()
            connect_video = next(
                widget for widget in app.button if widget.label == "Gán và kết nối camera này"
            )
            connect_video.click().run()
            assert not app.exception, [exception.message for exception in app.exception]
            assert assigned_test_videos == [("CAM-01", synthetic_video, True)]
            assert "CAM-01" in app.session_state["preview_cams"]
            assert "_pending_preview_cams" not in app.session_state
            assert not start_calls

        if page == "Cảnh báo & lịch sử":
            assert len(event_queries) == 1
            event_view = next(widget for widget in app.radio if widget.label == "Khu vực sự kiện")
            event_view.set_value("Lịch sử sự kiện")
            app.run()
            assert not app.exception, [exception.message for exception in app.exception]
            assert len(event_queries) == 2
            sample = manager.event_db.record_event(None, "CAM-01", "FIRE", .96, is_demo=1)
            app.run()
            assert any("video kiểm thử" in item.value and f"#{sample['id']}" in item.value for item in app.info)
            assert any(b.key == f"history_detail_{sample['id']}" for b in app.button)
            assert any("[DIỄN TẬP]" in item.value for item in app.markdown)
            app.button(key="history_show_demo").click().run()
            assert not app.exception
            assert any(b.key == f"test_video_detail_{sample['id']}" for b in app.button)
            assert not any(b.key == f"test_video_ack_{sample['id']}" for b in app.button)
            for _ in range(12):
                newest_demo = manager.event_db.record_event(None, "CAM-01", "FIRE", .96, is_demo=1)
            app.run()
            assert not app.exception
            assert len([b for b in app.button if (b.key or "").startswith("test_video_detail_")]) == 12
            app.selectbox(key="test_video_page_number").set_value(2).run()
            assert not app.exception
            assert any(b.key == f"test_video_detail_{sample['id']}" for b in app.button)
            real = manager.event_db.record_event(None, "CAM-01", "SMOKE", .95, is_demo=0)
            assert manager.event_db.query_events(limit=1, demo_only=True)[0]["id"] == newest_demo["id"]
            assert manager.event_db.latest_by_source()[False][0] == real["id"]
            event_view = next(widget for widget in app.radio if widget.label == "Khu vực sự kiện")
            event_view.set_value("Cảnh báo cần xử lý")
            app.run()

        if page == "Quản lý camera":
            app.multiselect(key="floor_cameras").set_value(["CAM-01", "CAM-02"])
            app.text_input(key="floor_name").set_value("Tầng 2")
            next(b for b in app.button if b.label == "Lưu tầng").click().run()
            assert not app.exception
            assert manager.workers["CAM-01"].config.floor == "Tầng 2"
            assert manager.workers["CAM-02"].config.floor == "Tầng 2"
            app.selectbox(key="plan_target").set_value("Tầng 2").run()
            app.text_area(key="directions_Tầng 2").set_value("Lối A hoặc lối B")
            app.text_input(key="assembly_Tầng 2").set_value("Điểm tập kết C")
            app.checkbox(key="route_checked_Tầng 2").check()
            next(b for b in app.button if b.label == "Lưu hướng thoát").click().run()
            assert not app.exception
            assert manager.floor_plans.route("Tầng 2")["assembly"] == "Điểm tập kết C"
            app.selectbox(key="v3_new_camera_type").set_value("WEBCAM").run()
            assert not app.exception, [exception.message for exception in app.exception]
            capture_open.assert_not_called()
            edit_button = next(widget for widget in app.button if widget.label == "Chỉnh sửa")
            edit_button.click().run()
            for section in ("Vị trí & bản đồ", "Nâng cao", "Thông tin cơ bản"):
                camera_section = next(
                    widget for widget in app.radio if widget.label == "Khu vực cấu hình camera"
                )
                camera_section.set_value(section)
                app.run()
                assert not app.exception, [exception.message for exception in app.exception]
            from src.camera_devices import CameraDevice
            usb = CameraDevice("device:usb-test", "USB Test", 7)
            inputs = [usb]
            monkeypatch.setattr("src.camera_devices.discover_devices", lambda: tuple(inputs))
            app.run()
            assert not app.exception
            picker = "v3_source_type_CAM-01"
            for key in ("v3_new_camera_type", picker):
                assert "USB Test · Webcam #7" in app.selectbox(key=key).options
            app.selectbox(key=picker).set_value(usb.key).run()
            assert not app.exception and app.selectbox(key=picker).value == usb.key
            inputs.clear()
            app.run()
            assert not app.exception and app.selectbox(key=picker).value == usb.key
            app.button(key="v3_save_basic_CAM-01").click().run()
            assert any("Không còn tìm thấy camera" in e.value for e in app.error)
            inputs.append(CameraDevice(usb.key, usb.name, 8))
            app.run()
            app.button(key="v3_save_basic_CAM-01").click().run()
            assert not app.exception
            assert manager.workers["CAM-01"].config.webcam_index == 8
            capture_open.assert_not_called()
            app.selectbox(key="v3_source_type_CAM-01").set_value("WEBCAM").run()
            assert not app.exception, [exception.message for exception in app.exception]
            capture_open.assert_not_called()
            app.number_input(key="v3_webcam_index_CAM-01").set_value(7)
            app.button(key="v3_save_basic_CAM-01").click().run()
            assert not app.exception, [exception.message for exception in app.exception]
            assert manager.workers["CAM-01"].config.webcam_index == 7
            app.radio(key="v3_camera_section_CAM-01").set_value("Nâng cao").run()
            assert not app.exception, [exception.message for exception in app.exception]
            assert "v3_test_connection_CAM-01" not in [button.key for button in app.button]
            capture_open.assert_not_called()

        if page == "Kết nối Telegram":
            monkeypatch.setenv("FIREWATCH_API_TOKEN", "test-admin-token")
            app.run()
            button_label = "Kiểm tra kết nối và bật cảnh báo"
            token_key = "v3_telegram_bot_token"
            chat_key = "v3_telegram_chat_id"
            failed_response = Mock(ok=False, headers={"content-type": "application/json"})
            failed_response.json.return_value = {
                "detail": {"code": "NETWORK_ERROR", "message": "Test network failure"}
            }
            success_response = Mock(ok=True)
            success_response.json.return_value = {"test_id": 1, "acknowledged_at": "2026-12-21T00:00:00Z"}
            request = Mock(side_effect=[failed_response, success_response])
            with monkeypatch.context() as telegram_test:
                telegram_test.setattr("requests.request", request)
                app.text_input(key=token_key).set_value("test-bot-token")
                app.text_input(key=chat_key).set_value("-12345")
                next(button for button in app.button if button.label == button_label).click().run()
                assert any("NETWORK_ERROR" in error.value for error in app.error)
                assert app.text_input(key=token_key).value == "test-bot-token"
                assert app.text_input(key=chat_key).value == "-12345"
                next(button for button in app.button if button.label == button_label).click().run()
                assert not app.exception
                assert any("Telegram đã xác nhận" in success.value for success in app.success)
                assert app.text_input(key=token_key).value == ""
                assert app.text_input(key=chat_key).value == ""
                assert request.call_count == 2
                assert request.call_args.kwargs["timeout"] > 2 * manager.telegram_alerts.timeout

        if page == "Cài đặt hệ thống":
            for section in (
                "Mô hình AI", "Hiệu năng", "Thông báo", "Chẩn đoán hệ thống", "Cấu hình chung"
            ):
                settings_section = next(
                    widget for widget in app.radio if widget.label == "Khu vực cài đặt"
                )
                settings_section.set_value(section)
                app.run()
                if section == "Thông báo":
                    assert not any(w.key in ("demo_telegram", "demo_siren") for w in app.toggle)
                    assert not any("Cảnh báo từ video kiểm thử" in m.value for m in app.markdown)
                if section == "Chẩn đoán hệ thống":
                    app.button(key="station_self_check").click().run()
                    assert app.session_state["station_report"][1]["SQLite"]
                    capture_open.assert_not_called()
                assert not app.exception, [exception.message for exception in app.exception]

    nav_widget = next(widget for widget in app.radio if widget.label == "Điều hướng hệ thống:")
    nav_widget.set_value("Giám sát camera")
    app.run()
    for layout_count in (1, 4, 9):
        app.session_state["preview_layout_count"] = layout_count
        app.run()
        assert not app.exception, [exception.message for exception in app.exception]
        assert app.session_state["preview_layout_count"] == layout_count
        assert id(instances[-1]) == manager_id
        assert {camera_id: id(worker) for camera_id, worker in manager.workers.items()} == workers

    assert not start_calls
    assert all(not worker.running for worker in manager.workers.values())
    capture_open.assert_not_called()

    manager.update_camera_source("CAM-02", "Webcam 8", "8", source_type="WEBCAM", webcam_index=8)
    cameras = {camera_id: manager.workers[camera_id] for camera_id in ("CAM-01", "CAM-02")}
    app.multiselect(key="preview_cams").set_value(list(cameras)).run()
    capture_open.assert_not_called()

    try:
        for camera_id, worker in cameras.items():
            action = app.button(key=f"monitor_camera_action_{camera_id}")
            assert action.label == "Kết nối"
            action.click().run()
            assert not app.exception, [exception.message for exception in app.exception]
            deadline = time.monotonic() + 5
            while worker.get_snapshot()["status"] != "CONNECTED" and time.monotonic() < deadline:
                time.sleep(0.01)
            assert worker.get_snapshot()["status"] == "CONNECTED"

        assert [call.args[0] for call in capture_open.call_args_list] == [7, 8]
        assert cameras["CAM-01"].tracker is not cameras["CAM-02"].tracker
        assert cameras["CAM-01"].verifier is not cameras["CAM-02"].verifier
        threads = {camera_id: (worker.thread, worker.infer_thread) for camera_id, worker in cameras.items()}
        for layout_count in (1, 4, 9):
            app.session_state["preview_layout_count"] = layout_count
            app.run()
            assert not app.exception, [exception.message for exception in app.exception]
            assert app.session_state["preview_layout_count"] == layout_count
            assert all((worker.thread, worker.infer_thread) == threads[camera_id]
                       for camera_id, worker in cameras.items())
        assert capture_open.call_count == 2

        action = app.button(key="monitor_camera_action_CAM-01")
        assert action.label == "Ngắt kết nối"
        action.click().run()
        assert not app.exception, [exception.message for exception in app.exception]
        assert cameras["CAM-01"].get_snapshot()["status"] == "DISCONNECTED"
        captures[7].release.assert_called_once_with()
        captures[8].release.assert_not_called()
        assert cameras["CAM-02"].running
        first = manager.event_db.record_event(None, "CAM-01", "FIRE", .95)
        second = manager.event_db.record_event(None, "CAM-02", "SMOKE", .90)
        app.radio(key="fw_navigation_v3").set_value("Cảnh báo & lịch sử").run()
        app.button(key=f"pending_detail_{first['id']}").click().run()
        assert not app.exception
        app.button(key=f"dlg_ack_{first['id']}").click().run()
        assert not app.exception
        assert manager.alert_manager.get_all_alerts(event_id=first["id"])[0]["status"] == "ACKNOWLEDGED"
        assert manager.alert_manager.get_all_alerts(event_id=second["id"])[0]["status"] == "UNREAD"
        # A large spike must not create one SVG axis label per event on the overview.
        import json
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(manager.event_db.db_path)) as conn, conn:
            conn.executemany("""INSERT INTO alert_logs(timestamp,camera_name,label,confidence,status,is_demo)
                                VALUES(datetime('now'),'CAM-01','SMOKE',?,'UNREAD',0)""", [(0.93,)] * 5000)
        # Exercise a cold page load with the same backend, independent of the closed dialog.
        overview = AppTest.from_file(str(project_root / "web_app.py"), default_timeout=90)
        overview.session_state["_fw_auth"] = owner
        overview.run()
        assert not overview.exception
        axis = json.loads(overview.get("plotly_chart")[0].proto.spec)["layout"]["yaxis"]
        assert axis["nticks"] <= 6 and "dtick" not in axis
        overview.radio(key="fw_navigation_v3").set_value("Quản lý camera").run()
        assert not overview.exception and overview.session_state.nav_page == "Quản lý camera"
    finally:
        manager.close()
