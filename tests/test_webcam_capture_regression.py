"""Regression tests for webcam backend selection and VideoCapture cleanup.

Covers cross-platform behavior (Windows OpenCV 4/5 and POSIX) and verifies
that every failed VideoCapture attempt is released immediately without leaks.
"""
from __future__ import annotations

from unittest.mock import Mock

import cv2
import numpy as np

from src import camera_manager
from src.camera_manager import list_system_cameras, open_opencv_capture


class _ClosedCapture:
    def __init__(self):
        self.released = False

    def isOpened(self):
        return False

    def release(self):
        self.released = True


class _FrameCapture:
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


def test_unavailable_webcam_releases_every_attempt_on_windows_opencv4(monkeypatch):
    captures = []

    def unavailable_capture(index, _backend):
        assert index == 5
        cap = Mock()
        cap.isOpened.return_value = False
        captures.append(cap)
        return cap

    monkeypatch.setattr(camera_manager.os, "name", "nt")
    monkeypatch.setattr(cv2, "__version__", "4.10.0")
    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", unavailable_capture)

    cap, is_file, error = open_opencv_capture("5", source_type="WEBCAM")

    assert cap is None
    assert not is_file
    assert "#5" in error
    assert len(captures) >= 2
    for attempt in captures:
        attempt.release.assert_called_once_with()
        attempt.read.assert_not_called()


def test_preferred_backend_does_not_duplicate_attempts(monkeypatch):
    calls = []

    def capture(index, backend):
        calls.append((index, backend))
        return _ClosedCapture()

    monkeypatch.setattr(camera_manager.os, "name", "nt")
    monkeypatch.setattr(cv2, "__version__", "4.10.0")
    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", capture)

    cap, is_file, error = open_opencv_capture(
        "0",
        source_type="WEBCAM",
        preferred_backend="CAP_DSHOW",
    )

    assert cap is None
    assert not is_file
    assert error
    assert len(calls) == len(set(calls))
    assert calls[0] == (0, cv2.CAP_DSHOW)


def test_camera_scan_uses_msmf_only_on_windows_opencv5(monkeypatch):
    calls = []

    def capture(index, backend):
        calls.append((index, backend))
        return _ClosedCapture()

    monkeypatch.setattr(camera_manager.os, "name", "nt")
    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", capture)

    cameras = list_system_cameras(max_check=1)

    assert calls == [(0, cv2.CAP_MSMF)]
    assert cameras[0]["active"] is False
    assert cameras[0]["backend"] == "CAP_MSMF"


def test_default_webcam_open_uses_msmf_only_on_windows_opencv5(monkeypatch):
    calls = []

    def capture(index, backend):
        calls.append((index, backend))
        return _ClosedCapture()

    monkeypatch.setattr(camera_manager.os, "name", "nt")
    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", capture)

    cap, is_file, error = open_opencv_capture("0", source_type="WEBCAM", capture_width=0)

    assert cap is None
    assert not is_file
    assert error
    assert calls == [(0, cv2.CAP_MSMF)]


def test_posix_webcam_open_and_scan_use_cap_any_and_release(monkeypatch):
    scan_calls = []
    open_captures = []

    def scan_capture(index, backend):
        scan_calls.append((index, backend))
        return _ClosedCapture()

    def open_capture(index, backend):
        cap = Mock()
        cap.isOpened.return_value = False
        open_captures.append((index, backend, cap))
        return cap

    monkeypatch.setattr(camera_manager.os, "name", "posix")
    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", scan_capture)
    cameras = list_system_cameras(max_check=1)
    assert scan_calls == [(0, cv2.CAP_ANY)]
    assert cameras[0]["backend"] == "CAP_ANY"

    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", open_capture)
    cap, is_file, error = open_opencv_capture("2", source_type="WEBCAM")
    assert cap is None
    assert not is_file
    assert "#2" in error
    assert [(idx, b) for idx, b, _ in open_captures] == [(2, cv2.CAP_ANY)]
    open_captures[0][2].release.assert_called_once_with()


def test_webcam_falls_back_to_working_backend_and_releases_failed_one(monkeypatch):
    failed = _ClosedCapture()
    working = _FrameCapture(np.full((8, 8, 3), 64, dtype=np.uint8))
    by_backend = {
        cv2.CAP_DSHOW: failed,
        cv2.CAP_MSMF: working,
    }
    monkeypatch.setattr(camera_manager.os, "name", "nt")
    monkeypatch.setattr(cv2, "__version__", "4.10.0")
    monkeypatch.setattr(
        "src.camera_manager.cv2.VideoCapture",
        lambda _idx, b: by_backend.get(b, _ClosedCapture()),
    )

    cap, is_file, error = open_opencv_capture(
        "0",
        source_type="WEBCAM",
        capture_width=0,
        preferred_backend="CAP_DSHOW",
    )

    assert cap is working
    assert not is_file
    assert error == ""
    assert failed.released is True
    assert working.released is False



def test_posix_ignores_windows_preferred_backend_and_uses_cap_any(monkeypatch):
    calls = []

    def capture(index, backend):
        calls.append((index, backend))
        return _ClosedCapture()

    monkeypatch.setattr(camera_manager.os, "name", "posix")
    monkeypatch.setattr(cv2, "__version__", "5.0.0")
    monkeypatch.setattr("src.camera_manager.cv2.VideoCapture", capture)

    cap, is_file, error = open_opencv_capture(
        "0",
        source_type="WEBCAM",
        capture_width=0,
        preferred_backend="CAP_DSHOW",
    )

    assert cap is None
    assert not is_file
    assert error
    assert calls == [(0, cv2.CAP_ANY)]
