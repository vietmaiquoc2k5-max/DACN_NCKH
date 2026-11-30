import socket
from pathlib import Path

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
    monkeypatch.setenv("FIREWATCH_DB_PATH", str(tmp_path / "ui_v3_alerts.db"))
    monkeypatch.setenv("FIREWATCH_MODEL_PATH", "best.pt")
    monkeypatch.setenv("WEB_PUSH_ENABLED", "false")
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
    manager_id = id(manager)
    workers = {camera_id: id(worker) for camera_id, worker in manager.workers.items()}
    assert all(not worker.running for worker in manager.workers.values())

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
            event_view = next(widget for widget in app.radio if widget.label == "Khu vực sự kiện")
            event_view.set_value("Cảnh báo cần xử lý")
            app.run()

        if page == "Quản lý camera":
            edit_button = next(widget for widget in app.button if widget.label == "Chỉnh sửa")
            edit_button.click().run()
            for section in ("Vị trí & bản đồ", "Nâng cao", "Thông tin cơ bản"):
                camera_section = next(
                    widget for widget in app.radio if widget.label == "Khu vực cấu hình camera"
                )
                camera_section.set_value(section)
                app.run()
                assert not app.exception, [exception.message for exception in app.exception]

        if page == "Cài đặt hệ thống":
            for section in (
                "Mô hình AI", "Hiệu năng", "Thông báo", "Chẩn đoán hệ thống", "Cấu hình chung"
            ):
                settings_section = next(
                    widget for widget in app.radio if widget.label == "Khu vực cài đặt"
                )
                settings_section.set_value(section)
                app.run()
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
