"""Safe staging for user-selected local video files."""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
from pathlib import Path
from typing import Any

import cv2

MAX_TEST_VIDEO_UPLOAD_BYTES = 200 * 1024 * 1024
SUPPORTED_TEST_VIDEO_EXTENSIONS = frozenset({".mp4", ".avi", ".mov", ".mkv"})
MAX_TEST_VIDEO_WIDTH = 8192
MAX_TEST_VIDEO_HEIGHT = 4320
MAX_TEST_VIDEO_PIXELS = 33_177_600


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_video(path: Path) -> None:
    capture = None
    try:
        capture = cv2.VideoCapture(str(path))
        if not capture.isOpened():
            raise ValueError("Không thể đọc video đã tải lên.")

        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if (
            width < 1
            or height < 1
            or width > MAX_TEST_VIDEO_WIDTH
            or height > MAX_TEST_VIDEO_HEIGHT
            or width * height > MAX_TEST_VIDEO_PIXELS
        ):
            raise ValueError("Độ phân giải video vượt giới hạn an toàn 8K.")

        ok, frame = capture.read()
        if not ok or frame is None or frame.size == 0:
            raise ValueError("Video không có khung hình giải mã hợp lệ.")
        frame_height, frame_width = frame.shape[:2]
        if (
            frame_width > MAX_TEST_VIDEO_WIDTH
            or frame_height > MAX_TEST_VIDEO_HEIGHT
            or frame_width * frame_height > MAX_TEST_VIDEO_PIXELS
        ):
            raise ValueError("Độ phân giải video vượt giới hạn an toàn 8K.")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Không thể giải mã video đã tải lên.") from exc
    finally:
        if capture is not None:
            try:
                capture.release()
            except Exception:
                pass


def persist_test_video_bytes(file_name: str, data: Any, project_root: Path) -> str:
    """Validate and atomically save one bounded, decodable local video upload."""
    basename = str(file_name or "").replace("\\", "/").rsplit("/", 1)[-1]
    source_name = Path(basename)
    suffix = source_name.suffix.lower()
    if suffix not in SUPPORTED_TEST_VIDEO_EXTENSIONS:
        raise ValueError("Chỉ hỗ trợ video MP4, AVI, MOV hoặc MKV.")
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise ValueError("Dữ liệu tải lên không hợp lệ.")

    try:
        data_view = memoryview(data).cast("B")
    except (TypeError, ValueError) as exc:
        raise ValueError("D\u1eef li\u1ec7u t\u1ea3i l\u00ean kh\u00f4ng h\u1ee3p l\u1ec7.") from exc

    data_size = data_view.nbytes
    if data_size == 0:
        raise ValueError("T\u1ec7p video t\u1ea3i l\u00ean \u0111ang tr\u1ed1ng.")
    if data_size > MAX_TEST_VIDEO_UPLOAD_BYTES:
        raise ValueError("Video v\u01b0\u1ee3t gi\u1edbi h\u1ea1n t\u1ea3i l\u00ean 200 MiB.")

    digest = hashlib.sha256(data_view).hexdigest()
    safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", source_name.stem).strip("_-.")[:64] or "video"
    root = Path(project_root).resolve()
    uploads_dir = root / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    uploads_dir = uploads_dir.resolve()
    if uploads_dir == root or root not in uploads_dir.parents:
        raise ValueError("Thư mục lưu video không nằm trong thư mục dự án.")

    final_path = uploads_dir / f"{safe_stem}_{digest}{suffix}"
    if final_path.is_symlink():
        raise ValueError("Đường dẫn tệp video đích không hợp lệ.")
    if final_path.exists():
        if final_path.stat().st_size != data_size or _sha256_file(final_path) != digest:
            raise ValueError("Tệp video đích đã tồn tại nhưng không khớp nội dung tải lên.")
        _validate_video(final_path)
        return final_path.relative_to(root).as_posix()

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=".firewatch-upload-",
            suffix=suffix,
            dir=str(uploads_dir),
            delete=False,
        ) as stream:
            temp_path = Path(stream.name)
            stream.write(data_view)
            stream.flush()
            os.fsync(stream.fileno())

        _validate_video(temp_path)
        os.replace(str(temp_path), str(final_path))
        temp_path = None
        return final_path.relative_to(root).as_posix()
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def persist_test_video_upload(uploaded_file: Any, project_root: Path) -> str:
    """Validate Streamlit's declared upload size before reading its content."""
    declared_size = getattr(uploaded_file, "size", None)
    if declared_size is not None:
        try:
            declared_size = int(declared_size)
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid declared upload size.") from exc
        if declared_size < 0:
            raise ValueError("Invalid declared upload size.")
        if declared_size > MAX_TEST_VIDEO_UPLOAD_BYTES:
            raise ValueError("Video upload exceeds the 200 MiB limit.")

    getbuffer = getattr(uploaded_file, "getbuffer", None)
    data = getbuffer() if callable(getbuffer) else uploaded_file.getvalue()
    return persist_test_video_bytes(getattr(uploaded_file, "name", ""), data, project_root)
