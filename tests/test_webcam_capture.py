import cv2
import numpy as np
from unittest.mock import MagicMock, Mock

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
    monkeypatch.setattr("src.camera_manager.os.name", "nt")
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
    calls = []

    class _ClosedCapture:
        def isOpened(self):
            return False

        def release(self):
            pass

    def capture(index, backend):
        calls.append((index, backend))
        return _ClosedCapture()

    monkeypatch.setattr("src.camera_manager.os.name", "nt")
    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    monkeypatch.setattr(cv2, "VideoCapture", capture)

    cameras = list_system_cameras(max_check=1)

    assert calls == [(0, cv2.CAP_MSMF)]
    assert cameras[0]["active"] is False
    assert cameras[0]["backend"] == "CAP_MSMF"


def test_default_webcam_open_uses_msmf_only_on_opencv5(monkeypatch):
    calls = []

    class _ClosedCapture:
        def isOpened(self):
            return False

        def release(self):
            pass

    def capture(index, backend):
        calls.append((index, backend))
        return _ClosedCapture()

    monkeypatch.setattr("src.camera_manager.os.name", "nt")
    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    monkeypatch.setattr(cv2, "VideoCapture", capture)

    cap, is_file, error = open_opencv_capture("0", source_type="WEBCAM", capture_width=0)

    assert cap is None
    assert not is_file
    assert error
    assert calls == [(0, cv2.CAP_MSMF)]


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
