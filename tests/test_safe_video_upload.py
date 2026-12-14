from __future__ import annotations

from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
import pytest

from src.video_upload import (
    MAX_TEST_VIDEO_HEIGHT,
    MAX_TEST_VIDEO_PIXELS,
    MAX_TEST_VIDEO_UPLOAD_BYTES,
    MAX_TEST_VIDEO_WIDTH,
    persist_test_video_bytes,
    persist_test_video_upload,
)


class FakeUpload(BytesIO):
    def __init__(self, name: str, data: bytes, size: int | None = None):
        super().__init__(data)
        self.name = name
        self.size = len(data) if size is None else size


def make_video_bytes(tmp_path: Path, color: int = 20) -> bytes:
    video_path = tmp_path / f"fixture-{color}.avi"
    writer = cv2.VideoWriter(
        str(video_path),
        cv2.VideoWriter_fourcc(*"MJPG"),
        5.0,
        (32, 24),
    )
    if not writer.isOpened():
        pytest.skip("OpenCV MJPG encoder is unavailable")
    for _ in range(3):
        writer.write(np.full((24, 32, 3), color, dtype=np.uint8))
    writer.release()
    return video_path.read_bytes()


def test_upload_sanitizes_traversal_and_validates_decodable_video(tmp_path):
    payload = make_video_bytes(tmp_path)
    relative_path = persist_test_video_upload(
        FakeUpload(r"..\..\cam1.avi", payload),
        project_root=tmp_path,
    )

    saved_path = (tmp_path / relative_path).resolve()
    uploads_root = (tmp_path / "uploads").resolve()
    assert uploads_root in saved_path.parents
    assert saved_path.is_file()
    assert saved_path.name.startswith("cam1_")
    assert saved_path.suffix == ".avi"
    assert ".." not in saved_path.name


def test_uploads_with_same_name_do_not_overwrite_each_other(tmp_path):
    first = make_video_bytes(tmp_path, color=20)
    second = make_video_bytes(tmp_path, color=180)

    first_path = persist_test_video_bytes("cam.avi", first, tmp_path)
    second_path = persist_test_video_bytes("cam.avi", second, tmp_path)

    assert first_path != second_path
    assert (tmp_path / first_path).read_bytes() == first
    assert (tmp_path / second_path).read_bytes() == second


def test_rejects_disallowed_extension_before_creating_upload_directory(tmp_path):
    with pytest.raises(ValueError, match="MP4, AVI, MOV"):
        persist_test_video_bytes("payload.exe", b"bytes", tmp_path)

    assert not (tmp_path / "uploads").exists()


def test_rejects_oversized_declared_upload_before_reading_content(tmp_path):
    class OversizedUpload:
        name = "large.avi"
        size = MAX_TEST_VIDEO_UPLOAD_BYTES + 1

        def getvalue(self):
            raise AssertionError("oversized content should be rejected before read")

    with pytest.raises(ValueError, match="200 MiB"):
        persist_test_video_upload(OversizedUpload(), project_root=tmp_path)

    assert not (tmp_path / "uploads").exists()


def test_rejects_undecodable_video_and_cleans_temporary_file(tmp_path):
    with pytest.raises(ValueError, match="video"):
        persist_test_video_bytes("broken.mp4", b"not a video", tmp_path)

    uploads = tmp_path / "uploads"
    assert uploads.exists()
    assert list(uploads.iterdir()) == []


def test_rejects_oversized_video_dimensions_and_releases_decoder(tmp_path, monkeypatch):
    class FakeCapture:
        released = False

        def isOpened(self):
            return True

        def get(self, prop):
            if prop == cv2.CAP_PROP_FRAME_WIDTH:
                return MAX_TEST_VIDEO_WIDTH + 1
            if prop == cv2.CAP_PROP_FRAME_HEIGHT:
                return min(MAX_TEST_VIDEO_HEIGHT, MAX_TEST_VIDEO_PIXELS // 2)
            return 0

        def read(self):
            return True, np.zeros((1, 1, 3), dtype=np.uint8)

        def release(self):
            self.released = True

    capture = FakeCapture()
    monkeypatch.setattr(cv2, "VideoCapture", lambda _path: capture)

    with pytest.raises(ValueError, match="8K"):
        persist_test_video_bytes("oversized.avi", b"fixture", tmp_path)

    assert capture.released
    assert list((tmp_path / "uploads").iterdir()) == []
