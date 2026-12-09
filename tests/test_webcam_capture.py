from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import cv2
import numpy as np
import pytest

from src import camera_manager
from src.camera_manager import list_system_cameras, open_opencv_capture


class _FakeCapture:
    def __init__(self, frame):
        self.frame = frame
        self.released = False

    def isOpened(self):
        return True

    def read(self):
        return True, self.frame.copy()

    def set(self, *_args):
        return True

    def release(self):
        self.released = True


def test_webcam_skips_backend_that_only_returns_black_frames(monkeypatch):
    monkeypatch.setattr(camera_manager, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(cv2, "__version__", "4.12.0")
    black = np.zeros((8, 8, 3), dtype=np.uint8)
    visible = np.full((8, 8, 3), 80, dtype=np.uint8)
    directshow = _FakeCapture(black)
    msmf = _FakeCapture(visible)
    any_backend = _FakeCapture(black)

    captures = {
        cv2.CAP_DSHOW: directshow,
        cv2.CAP_MSMF: msmf,
        cv2.CAP_ANY: any_backend,
    }
    monkeypatch.setattr(
        "src.camera_manager.cv2.VideoCapture",
        lambda _index, backend: captures[backend],
    )

    cap, is_file, error = open_opencv_capture(
        "0",
        source_type="WEBCAM",
        webcam_index=0,
        capture_width=0,
        preferred_backend="CAP_DSHOW",
    )

    assert cap is msmf
    assert not is_file
    assert error == ""
    assert directshow.released


def test_camera_scan_avoids_native_dshow_probe_on_opencv5(monkeypatch):
    monkeypatch.setattr(camera_manager, "os", SimpleNamespace(name="nt"))
    calls = []

    class _ClosedCapture:
        def isOpened(self):
            return False

        def release(self):
            pass

    def capture(index, backend):
        calls.append((index, backend))
        return _ClosedCapture()

    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    monkeypatch.setattr(cv2, "VideoCapture", capture)

    cameras = list_system_cameras(max_check=1)

    assert calls == [(0, cv2.CAP_MSMF)]
    assert cameras[0]["active"] is False
    assert cameras[0]["backend"] == "CAP_MSMF"


@pytest.mark.parametrize("preferred_backend", [None, "CAP_ANY", "CAP_DSHOW"])
def test_default_webcam_open_uses_msmf_only_on_opencv5(monkeypatch, preferred_backend):
    monkeypatch.setattr(camera_manager, "os", SimpleNamespace(name="nt"))
    calls = []

    class _ClosedCapture:
        def isOpened(self):
            return False

        def release(self):
            pass

    def capture(index, backend):
        calls.append((index, backend))
        return _ClosedCapture()

    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    monkeypatch.setattr(cv2, "VideoCapture", capture)

    cap, is_file, error = open_opencv_capture(
        "0", source_type="WEBCAM", capture_width=0, preferred_backend=preferred_backend
    )

    assert cap is None
    assert not is_file
    assert error
    assert calls == [(0, cv2.CAP_MSMF)]


def test_opencv5_posix_scan_and_open_use_native_backend(monkeypatch):
    monkeypatch.setattr(camera_manager, "os", SimpleNamespace(name="posix"))
    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    scan_capture, open_capture = Mock(), Mock()
    scan_capture.isOpened.return_value = False
    open_capture.isOpened.return_value = False
    factory = Mock(side_effect=[scan_capture, open_capture])
    monkeypatch.setattr(cv2, "VideoCapture", factory)

    assert list_system_cameras(max_check=1)[0]["backend"] == "CAP_ANY"
    cap, is_file, error = open_opencv_capture("0", source_type="WEBCAM")

    assert (cap, is_file) == (None, False)
    assert error
    assert [call.args for call in factory.call_args_list] == [(0, cv2.CAP_ANY)] * 2
    scan_capture.release.assert_called_once_with()
    open_capture.release.assert_called_once_with()


def test_camera_scan_does_not_release_previous_capture_on_constructor_error(monkeypatch):
    monkeypatch.setattr(camera_manager, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(cv2, "__version__", "4.12.0")
    closed_capture = Mock()
    closed_capture.isOpened.return_value = False
    factory = Mock(side_effect=[closed_capture, RuntimeError("backend unavailable")])
    monkeypatch.setattr(cv2, "VideoCapture", factory)

    assert list_system_cameras(max_check=1)[0]["active"] is False
    assert [call.args for call in factory.call_args_list] == [
        (0, cv2.CAP_DSHOW),
        (0, cv2.CAP_MSMF),
    ]
    closed_capture.release.assert_called_once_with()


def test_webcam_fallback_releases_rejected_handles_and_preserves_caller_handle(monkeypatch):
    monkeypatch.setattr(camera_manager, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(cv2, "__version__", "4.12.0")
    closed_capture = Mock()
    closed_capture.isOpened.return_value = False
    closed_capture.release.side_effect = RuntimeError("close failed")
    broken_capture = Mock()
    broken_capture.isOpened.side_effect = RuntimeError("probe failed")
    opened_capture = Mock()
    opened_capture.isOpened.return_value = True
    opened_capture.read.return_value = (True, np.ones((8, 8, 3), dtype=np.uint8))
    factory = Mock(side_effect=[closed_capture, broken_capture, opened_capture])
    monkeypatch.setattr(cv2, "VideoCapture", factory)

    cap, is_file, error = open_opencv_capture("0", source_type="WEBCAM")

    assert (cap, is_file, error) == (opened_capture, False, "")
    assert [call.args for call in factory.call_args_list] == [
        (0, cv2.CAP_DSHOW),
        (0, cv2.CAP_MSMF),
        (0, cv2.CAP_ANY),
    ]
    closed_capture.release.assert_called_once_with()
    broken_capture.release.assert_called_once_with()
    opened_capture.release.assert_not_called()
    opened_capture.set.assert_any_call(cv2.CAP_PROP_BUFFERSIZE, 1)


def test_webcam_cleanup_error_does_not_hide_probe_error(monkeypatch):
    monkeypatch.setattr(camera_manager, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    capture = Mock()
    capture.isOpened.side_effect = RuntimeError("probe failed")
    capture.release.side_effect = RuntimeError("close failed")
    monkeypatch.setattr(cv2, "VideoCapture", Mock(return_value=capture))

    cap, is_file, error = open_opencv_capture("0", source_type="WEBCAM")

    assert (cap, is_file) == (None, False)
    assert "probe failed" in error
    assert "close failed" not in error
    capture.release.assert_called_once_with()


def test_droidcam_source_opens_its_http_video_endpoint_with_ffmpeg(monkeypatch):
    capture = _FakeCapture(np.full((8, 8, 3), 80, dtype=np.uint8))
    calls = []
    monkeypatch.setattr(
        "src.camera_manager.cv2.VideoCapture",
        lambda *args: calls.append(args) or capture,
    )

    cap, is_file, error = open_opencv_capture(
        "http://192.168.1.50:4747/video",
        source_type="DROIDCAM",
    )

    assert cap is capture
    assert not is_file
    assert error == ""
    assert len(calls) == 1
    assert calls[0][:2] == ("http://192.168.1.50:4747/video", cv2.CAP_FFMPEG)
    if len(calls[0]) == 3:
        assert cv2.CAP_PROP_READ_TIMEOUT_MSEC in calls[0][2]
    assert not capture.released


@pytest.mark.parametrize("source_type", ["IP_CAMERA", "VIDEO_TEST"])
def test_capture_releases_handle_if_open_check_raises(monkeypatch, tmp_path, source_type):
    if source_type == "IP_CAMERA":
        source = "rtsp://127.0.0.1/example"
    else:
        video = tmp_path / "probe.mp4"
        video.touch()
        source = str(video)
    capture = Mock()
    capture.isOpened.side_effect = RuntimeError("probe failed")
    capture.release.side_effect = RuntimeError("close failed")
    monkeypatch.setattr(cv2, "VideoCapture", Mock(return_value=capture))
    monkeypatch.setenv("OPENCV_FFMPEG_CAPTURE_OPTIONS", "")

    cap, is_file, error = open_opencv_capture(source, source_type=source_type)

    assert cap is None
    assert is_file == (source_type == "VIDEO_TEST")
    assert "probe failed" in error
    assert "close failed" not in error
    capture.release.assert_called_once_with()


def test_unavailable_webcam_releases_every_attempt(monkeypatch):
    captures = []

    def unavailable_capture(index, _backend):
        assert index == 5
        capture = Mock()
        capture.isOpened.return_value = False
        captures.append(capture)
        return capture

    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", unavailable_capture)
    cap, is_file, error = open_opencv_capture("5", source_type="WEBCAM")

    assert cap is None
    assert not is_file
    assert "#5" in error
    assert captures
    for capture in captures:
        capture.release.assert_called_once_with()
        capture.read.assert_not_called()


def test_droidcam_busy_response_is_reported_clearly(monkeypatch):
    class _ClosedCapture:
        def isOpened(self):
            return False

        def release(self):
            pass

        def set(self, *_args):
            return True

    response = MagicMock()
    response.headers.get.return_value = "text/html; charset=UTF-8"
    response.read.return_value = b"<title>DroidCam</title>DroidCam is Busy"
    response_context = MagicMock()
    response_context.__enter__.return_value = response
    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", lambda *_args: _ClosedCapture())
    monkeypatch.setattr("src.camera_manager.urlopen", lambda *_args, **_kwargs: response_context)

    cap, is_file, error = open_opencv_capture(
        "http://192.168.1.50:4747/video",
        source_type="DROIDCAM",
    )

    assert cap is None
    assert not is_file
    assert "DroidCam is Busy" in error
    assert "DroidCam Video" in error
