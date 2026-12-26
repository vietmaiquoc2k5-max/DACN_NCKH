"""Module quản lý đa luồng 9 Camera (3x3 Grid) & Camera Thực Tế (`src/camera_manager.py`).

Đáp ứng toàn bộ yêu cầu Mục 5, Mục 10 & Tối ưu hóa FPS / Chống giật lag:
- Hỗ trợ nguồn `VIDEO_TEST`, `WEBCAM`, `DROIDCAM`, `IP_CAMERA` và lưới tối đa 9 camera.
- Hiển thị chuẩn xác trạng thái: `CONNECTED`, `DISCONNECTED`, `RECONNECTING`, `PAUSED`, `ERROR`.
- Có timeout, xử lý lỗi và cơ chế tự động kết nối lại (`RECONNECTING`) khi camera mất tín hiệu.
- Giải phóng `VideoCapture` (`cap.release()`) an toàn khi ngắt kết nối hoặc dừng ứng dụng.
- Hiển thị riêng biệt **FPS đọc khung hình (`capture_fps`)** và **FPS suy luận model (`inference_fps`)**.
- Nén khung hình JPEG bằng C++ OpenCV (`cv2.imencode`) ngay trong luồng nền để loại bỏ hoàn toàn
  độ trễ nén PNG trên luồng giao diện chính của Streamlit.
- Hỗ trợ suy luận không chặn (`non_blocking`) giúp luồng đọc video đạt 20-30 FPS mượt mà ngay cả khi
  bật đồng thời nhiều camera.
"""
import os
import sys
import time
import base64
import re
import json
import sqlite3
import logging
import math
from dataclasses import dataclass, replace
from contextlib import closing
import threading
from pathlib import Path
from collections import deque
from typing import Dict, List, Optional, Tuple, Any
from urllib.parse import urlsplit
from urllib.request import urlopen

import cv2
import numpy as np

from src.config import (
    CameraConfig,
    SystemSettings,
    PROJECT_ROOT,
    get_default_9_cameras,
    mask_rtsp_credentials,
    infer_source_type,
    normalize_droidcam_source,
    resolve_effective_profile,
)
from src.detector import InferenceStatus, SharedFireSmokeDetector
from src.runtime_config import RuntimeInferenceConfig, load_runtime_config
from src.inference_admission import InferenceAdmission
from src.incident_monitor import IncidentMonitor
from src.temporal_verifier import TemporalVerifier, DetectionBox
from src.bytetrack_adapter import ByteTrackAdapter
from src.temporal_features import TemporalFeatureExtractor
from src.database import EventDatabase
from alert_manager import AlertManager
from src.telegram_alerts import TelegramAlertDispatcher, utc_now
from src.notifications import NotificationManager

LOGGER = logging.getLogger(__name__)


def _droidcam_http_failure_hint(source_url: str) -> str:
    """Inspect a failed DroidCam endpoint for its explicit busy response."""
    try:
        with urlopen(source_url, timeout=2.0) as response:
            content_type = str(response.headers.get("Content-Type", "")).lower()
            if "text/html" not in content_type:
                return ""
            body = response.read(4096).decode("utf-8", errors="ignore").casefold()
    except Exception:
        return ""

    if "droidcam is busy" in body:
        return (
            "DroidCam đang bận (máy chủ trả ‘DroidCam is Busy’). Hãy ngắt DroidCam Client, OBS hoặc ứng dụng "
            "đang dùng điện thoại rồi thử lại. Nếu giữ Client đang kết nối, chọn nguồn Webcam máy tính và "
            "thiết bị ‘DroidCam Video’."
        )
    return "DroidCam trả trang HTML thay vì video; hãy kiểm tra ứng dụng DroidCam và đường dẫn /video."


def encode_bgr_to_jpeg_b64(bgr_img: np.ndarray, quality: int = 72) -> str:
    """Nén nhanh khung hình BGR sang chuỗi Base64 JPEG bằng C++ OpenCV (< 0.5 ms)."""
    ok, buf = cv2.imencode(".jpg", bgr_img, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    if not ok:
        return ""
    return base64.b64encode(buf.tobytes()).decode("ascii")


def encode_rgb_to_jpeg_b64(rgb_img: np.ndarray, quality: int = 72) -> str:
    """Nén nhanh khung hình RGB sang chuỗi Base64 JPEG."""
    bgr = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2BGR)
    return encode_bgr_to_jpeg_b64(bgr, quality=quality)


FOCUSED_PREVIEW_FPS = 20.0
FAST_PREVIEW_SOURCES = ("WEBCAM", "DROIDCAM")


def active_preview_ids(workers, visible_ids):
    return frozenset(cid for cid in visible_ids if cid in workers and workers[cid].running)


def focused_camera_id(workers, visible_ids):
    """Ignore stopped tiles when budgeting for a single active camera."""
    active = active_preview_ids(workers, visible_ids)
    if len(active) == 1:
        cid = next(iter(active))
        if workers[cid].config.source_type in FAST_PREVIEW_SOURCES:
            return cid
    return None


def prepare_display_frame(
    source_frame: np.ndarray,
    inference_shape: Tuple[int, int],
    boxes: List[DetectionBox],
    max_side: int = 960,
) -> Tuple[np.ndarray, List[DetectionBox]]:
    """Resize a full-resolution source for display and map inference boxes onto it."""
    source_h, source_w = source_frame.shape[:2]
    max_side = max(320, int(max_side))
    scale = min(1.0, max_side / float(max(source_w, source_h)))
    if scale < 1.0:
        display_w = max(1, int(round(source_w * scale)))
        display_h = max(1, int(round(source_h * scale)))
        display_frame = cv2.resize(
            source_frame, (display_w, display_h), interpolation=cv2.INTER_AREA
        )
    else:
        display_frame = source_frame.copy()
        display_h, display_w = source_h, source_w

    infer_h, infer_w = inference_shape
    scale_x = display_w / float(max(1, infer_w))
    scale_y = display_h / float(max(1, infer_h))
    display_boxes = [
        replace(
            box,
            xyxy=tuple(
                int(round(value * factor))
                for value, factor in zip(box.xyxy, (scale_x, scale_y, scale_x, scale_y))
            ),
        )
        for box in boxes
    ]
    return display_frame, display_boxes


def create_status_placeholder_rgb(
    cam_name: str,
    status: str,
    detail: str = "",
    width: int = 420,
    height: int = 236,
) -> np.ndarray:
    """Tạo khung hình RGB thông báo trạng thái rõ ràng khi camera ngắt kết nối, đang kết nối lại hoặc lỗi."""
    img = np.zeros((height, width, 3), dtype=np.uint8)
    img[:] = (15, 23, 42)  # Dark slate background (#0F172A)

    if status == "ERROR":
        border_color = (239, 68, 68)    # Đỏ lỗi
        title_text = "CONNECTION ERROR"
    elif status == "RECONNECTING":
        border_color = (56, 189, 248)   # Xanh dương đang kết nối lại
        title_text = "RECONNECTING..."
    elif status == "DISCONNECTED":
        border_color = (249, 115, 22)   # Cam đỏ mất kết nối / đã ngắt
        title_text = "DISCONNECTED"
    elif status == "PAUSED":
        border_color = (245, 158, 11)   # Vàng tạm dừng
        title_text = "STREAM PAUSED"
    else:
        border_color = (100, 116, 139)
        title_text = str(status).upper()

    cv2.rectangle(img, (2, 2), (width - 3, height - 3), border_color, 2)

    cv2.putText(
        img,
        cam_name[:34],
        (14, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.50,
        (148, 163, 184),
        1,
        cv2.LINE_AA,
    )

    (tw, _), _ = cv2.getTextSize(title_text, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
    tx = max(14, (width - tw) // 2)
    ty = height // 2 - 8
    cv2.putText(
        img,
        title_text,
        (tx, ty),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        border_color,
        2,
        cv2.LINE_AA,
    )

    if detail:
        safe_detail = mask_rtsp_credentials(detail)[:50]
        (sw, _), _ = cv2.getTextSize(safe_detail, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)
        sx = max(14, (width - sw) // 2)
        cv2.putText(
            img,
            safe_detail,
            (sx, ty + 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (203, 213, 225),
            1,
            cv2.LINE_AA,
        )

    time_str = time.strftime("%H:%M:%S")
    cv2.putText(
        img,
        f"Updated: {time_str}",
        (14, height - 12),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.40,
        (100, 116, 139),
        1,
        cv2.LINE_AA,
    )
    return img


def _windows_capture_platform() -> bool:
    return os.name == "nt"


def _opencv_major_version() -> int:
    try:
        return int(str(cv2.__version__).split(".", 1)[0])
    except (AttributeError, TypeError, ValueError):
        return 0


def list_system_cameras(max_check: int = 4) -> List[Dict[str, Any]]:
    """Tự động dò quét nhanh danh sách các camera phần cứng và phần mềm camera (Iriun, EOS, USB UVC...) trên máy tính."""
    cams = []
    device_hints = {
        0: "Webcam #0 - Camera Tích Hợp / Chính",
        1: "Webcam #1 - USB2.0 HD UVC WebCam",
        2: "Webcam #2 - Camera Phụ / USB",
        3: "Webcam #3 - Iriun / Virtual Camera",
    }
    opencv_major = _opencv_major_version()
    if _windows_capture_platform() and opencv_major >= 5:
        # OpenCV 5's DirectShow probe can raise a native divide-by-zero when
        # the requested index is absent. CAP_ANY can fall through to DirectShow,
        # so automatic discovery probes Media Foundation only on this version.
        backends = [
            ("CAP_MSMF", getattr(cv2, "CAP_MSMF", None)),
        ]
    elif _windows_capture_platform():
        backends = [("CAP_DSHOW", getattr(cv2, "CAP_DSHOW", None))]
        if max_check > 0:
            backends.append(("CAP_MSMF", getattr(cv2, "CAP_MSMF", None)))
    else:
        backends = [("CAP_ANY", getattr(cv2, "CAP_ANY", None))]
    available_backend_names = [name for name, value in backends if value is not None]
    default_backend = available_backend_names[0] if available_backend_names else "CAP_ANY"
    for idx in range(max_check):
        cap = None
        is_ok = False
        res_str = ""
        backend_used = "CAP_DSHOW"
        # Use the OpenCV-version-appropriate backend list selected above.
        for backend_name, b_val in backends:
            if b_val is None:
                continue
            try:
                cap = cv2.VideoCapture(idx, b_val)
                if cap is not None and cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        res_str = f"{w}x{h}"
                        backend_used = backend_name
                        if backend_name == "CAP_ANY":
                            try:
                                actual_backend = str(cap.getBackendName()).strip().upper()
                                if actual_backend:
                                    backend_used = "CAP_" + actual_backend
                            except Exception:
                                pass
                        is_ok = True
                        break
            except Exception:
                pass
            finally:
                if cap is not None:
                    try:
                        cap.release()
                    except Exception:
                        pass

        name = device_hints.get(idx, f"Webcam #{idx}")
        if is_ok:
            cams.append({
                "index": idx,
                "label": f"🟢 {name} [{res_str}] (Đang hoạt động)",
                "backend": backend_used,
                "resolution": res_str,
                "active": True,
            })
        else:
            cams.append({
                "index": idx,
                "label": f"⚪ {name} (Không có tín hiệu)",
                "backend": default_backend,
                "resolution": "N/A",
                "active": False,
            })
    return cams


def open_opencv_capture(
    source: str,
    source_type: str = "VIDEO_TEST",
    webcam_index: int = 0,
    capture_width: int = 480,
    preferred_backend: Optional[str] = None,
) -> Tuple[Optional[cv2.VideoCapture], bool, str]:
    """Mở nguồn video/webcam/RTSP bằng OpenCV VideoCapture với cấu hình giảm trễ (buffer=1).

    Hỗ trợ tự động fallback giữa CAP_MSMF, CAP_ANY, CAP_DSHOW để tương thích mọi phần mềm camera.

    Returns:
        (cap, is_file_source, error_message_masked)
    """
    raw_src = str(source).strip()
    s_type = source_type or infer_source_type(raw_src)

    if s_type == "WEBCAM" or raw_src.isdigit():
        idx = int(raw_src) if raw_src.isdigit() else int(webcam_index)
        try:
            cap = None
            # Match hardware discovery on Windows and keep the other APIs as fallbacks.
            if _windows_capture_platform() and _opencv_major_version() >= 5:
                backend_names = ("CAP_MSMF",)
            elif _windows_capture_platform():
                backend_names = ("CAP_DSHOW", "CAP_MSMF", "CAP_ANY")
            else:
                backend_names = ("CAP_ANY",)
            if preferred_backend and (
                _windows_capture_platform() or preferred_backend not in ("CAP_DSHOW", "CAP_MSMF")
            ):
                backend_names = (preferred_backend,) + tuple(
                    name for name in backend_names if name != preferred_backend
                )
            backend_candidates = []
            for backend_name in backend_names:
                backend_value = getattr(cv2, backend_name, None)
                if backend_value is not None and backend_value not in backend_candidates:
                    backend_candidates.append(backend_value)

            last_err = ""
            black_backend = None
            for b in backend_candidates:
                candidate = None
                keep = False
                try:
                    candidate = cv2.VideoCapture(idx, b)
                    if candidate is None or not candidate.isOpened():
                        continue
                    if capture_width > 0:
                        candidate.set(cv2.CAP_PROP_FRAME_WIDTH, float(capture_width))
                        candidate.set(cv2.CAP_PROP_FRAME_HEIGHT, float(int(capture_width * 9 / 16)))
                    for _ in range(4):
                        ret, frame = candidate.read()
                        if not ret or frame is None:
                            break
                        if np.any(frame):
                            cap = candidate
                            keep = True
                            break
                        if black_backend is None:
                            black_backend = b
                    if keep:
                        break
                except Exception as ex:
                    last_err = str(ex)
                finally:
                    if candidate is not None and not keep:
                        try:
                            candidate.release()
                        except Exception:
                            pass

            # If every usable backend returned only all-zero frames, retain the
            # first such backend instead of treating a genuinely dark scene as
            # a connection failure.
            if (cap is None or not cap.isOpened()) and black_backend is not None:
                cap = cv2.VideoCapture(idx, black_backend)
                if cap is not None and cap.isOpened() and capture_width > 0:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(capture_width))
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(int(capture_width * 9 / 16)))

            if cap is None or not cap.isOpened():
                if cap:
                    try:
                        cap.release()
                    except Exception:
                        pass
                return None, False, f"Không tìm thấy tín hiệu hình ảnh từ Webcam chỉ số #{idx} ({last_err or 'Thiết bị đang bận hoặc chưa bật'})"

            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return cap, False, ""
        except Exception as e:
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass
            return None, False, f"Webcam #{idx} open failed: {e}"
    if s_type in ("IP_CAMERA", "DROIDCAM") or raw_src.lower().startswith(("rtsp://", "rtsps://", "http://", "https://", "rtmp://")):
        masked = mask_rtsp_credentials(raw_src)
        if not raw_src:
            return None, False, "Chưa nhập địa chỉ luồng camera"
        try:
            # Use RTSP-only transport options for RTSP URLs; DroidCam's HTTP
            # MJPEG endpoint must not inherit the rtsp_transport option.
            if raw_src.lower().startswith(("rtsp://", "rtsps://")):
                os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
                    "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay|stimeout;5000000|rw_timeout;5000000"
                )
            else:
                os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
                    "fflags;nobuffer|flags;low_delay|rw_timeout;5000000"
                )
            capture_params = []
            if hasattr(cv2, "CAP_PROP_OPEN_TIMEOUT_MSEC"):
                capture_params.extend([cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000])
            if hasattr(cv2, "CAP_PROP_READ_TIMEOUT_MSEC"):
                capture_params.extend([cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000])
            if capture_params:
                try:
                    cap = cv2.VideoCapture(raw_src, cv2.CAP_FFMPEG, capture_params)
                except (TypeError, cv2.error):
                    # Older OpenCV builds may expose the timeout constants but
                    # not accept open parameters. Keep their usual open path.
                    cap = cv2.VideoCapture(raw_src, cv2.CAP_FFMPEG)
            else:
                cap = cv2.VideoCapture(raw_src, cv2.CAP_FFMPEG)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            if not cap or not cap.isOpened():
                if cap:
                    cap.release()
                if s_type == "DROIDCAM":
                    detail = _droidcam_http_failure_hint(raw_src)
                    if detail:
                        return None, False, detail
                    return (
                        None,
                        False,
                        f"Không thể kết nối luồng DroidCam {masked}. Hãy mở ứng dụng DroidCam trên điện thoại, "
                        "kiểm tra đúng IP/cổng, cùng mạng Wi-Fi và cho phép kết nối qua tường lửa.",
                    )
                source_name = "DroidCam" if s_type == "DROIDCAM" else "RTSP/IP Camera"
                return None, False, f"Không thể kết nối luồng {source_name}: {masked}"
            return cap, False, ""
        except Exception as e:
            source_name = "DroidCam" if s_type == "DROIDCAM" else "camera mạng"
            return None, False, f"Lỗi kết nối {source_name} ({masked}): {mask_rtsp_credentials(str(e))}"

    # Mặc định: VIDEO_TEST (file video cục bộ)
    if not raw_src:
        return None, True, "Chưa chọn đường dẫn file video kiểm thử"
    p = Path(raw_src)
    if not p.is_absolute():
        p = PROJECT_ROOT / raw_src
    if not p.exists() or not p.is_file():
        return None, True, f"Không tìm thấy file video: {raw_src}"

    try:
        cap = None
        decoder_threads = getattr(cv2, "CAP_PROP_N_THREADS", None)
        if decoder_threads is not None:
            # Keep concurrent video decoders from each creating a full CPU thread pool.
            try:
                cap = cv2.VideoCapture(str(p), cv2.CAP_FFMPEG, [decoder_threads, 2])
            except cv2.error:
                pass
        if cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()
            cap = cv2.VideoCapture(str(p))
        if not cap or not cap.isOpened():
            if cap:
                cap.release()
            return None, True, f"Không thể giải mã file video: {raw_src}"
        return cap, True, ""
    except Exception as e:
        return None, True, f"Lỗi mở file video '{raw_src}': {e}"


@dataclass(frozen=True)
class FramePacket:
    """Immutable capture packet bundling frame array, monotonic ID, and acquisition timestamp."""

    frame: np.ndarray
    frame_id: int
    captured_monotonic: float


class CameraStreamWorker:
    """Quản lý vòng đời đọc luồng video/camera, suy luận YOLO, tự kết nối lại và xác minh thời gian."""

    def __init__(
        self,
        config: CameraConfig,
        detector: SharedFireSmokeDetector,
        event_db: EventDatabase,
        settings: SystemSettings,
        log_callback=None,
        telegram_alerts: Optional[TelegramAlertDispatcher] = None,
        notification_manager: Optional[NotificationManager] = None,
        inference_admission: Optional[InferenceAdmission] = None,
    ):
        self.config = config
        self.detector = detector
        self.event_db = event_db
        self.telegram_alerts = telegram_alerts
        self.notification_manager = notification_manager
        self.inference_admission = inference_admission
        self.settings = settings
        self.log_callback = log_callback

        self.verifier = TemporalVerifier(
            window_size_n=self.verification_window_n,
            confirm_frames_k=settings.confirm_frames_k,
            suspect_frames_k=settings.suspect_frames_k,
            cooldown_sec=settings.alert_cooldown_sec,
            exclusion_zones=config.exclusion_zones,
            feature_threshold=getattr(settings, "feature_threshold", 0.0),
            allow_static_fire=str(config.source_type).upper() == "VIDEO_TEST",
            timestamp_aware=bool(getattr(settings, "timestamp_aware_temporal", False)),
            window_duration_sec=float(getattr(settings, "window_duration_sec", 2.5)),
        )
        self.tracker = ByteTrackAdapter(
            settings=getattr(settings, "bytetrack", None),
            per_class=True,
        )
        self.features_extractor = TemporalFeatureExtractor(history_size=12)
        self.feature_extractor = self.features_extractor

        # Trạng thái chuẩn: "CONNECTED" | "DISCONNECTED" | "RECONNECTING" | "ERROR" | "PAUSED"
        # State Machine V2: "STOPPED" | "CONNECTING" | "RUNNING" | "RECONNECTING" | "ERROR" | "PAUSED"
        self.status: str = "DISCONNECTED"
        self.lifecycle_state: str = "STOPPED"
        self.error_detail: str = "Camera chưa được kết nối. Nhấn Bắt đầu giám sát để khởi động."
        self.running: bool = False
        self.paused: bool = False
        self.thread: Optional[threading.Thread] = None
        self.infer_thread: Optional[threading.Thread] = None
        self.infer_event = threading.Event()
        self.stop_event = threading.Event()
        self.lifecycle_lock = threading.RLock()
        self.lock = threading.Lock()
        self.pipeline_counters = {
            # Legacy totals are retained; detector_inference_calls now counts
            # actual API attempts, including bounded lock-busy outcomes.
            "capture_frames_skipped_sampling": 0,
            "capture_frames_skipped_decode": 0,
            "capture_frames_overwritten": 0,
            "capture_normal_eof_loops": 0,
            "capture_loop_rewinds": 0,
            "capture_verified_eof": 0,
            "capture_read_failures": 0,
            "capture_decode_errors": 0,
            "inference_requests": 0,
            "inference_skipped_rate_limit": 0,
            "inference_skipped_out_of_order_timestamp": 0,
            "temporal_timestamp_fallbacks": 0,
            "inference_attempts": 0,
            "inference_completed": 0,
            "inference_skipped_busy": 0,
            "inference_skipped_admission": 0,
            "inference_unavailable": 0,
            "inference_invalid_input": 0,
            "inference_errors": 0,
            "inference_timed_out": 0,
            "inference_cancelled": 0,
            "inference_superseded": 0,
            "inference_stale_results": 0,
            "inference_frames_processed": 0,
            "detector_inference_calls": 0,
            "detector_output_detections": 0,
            "tracker_calls": 0,
            "tracker_input_detections": 0,
            "tracker_output_tracks": 0,
            "temporal_verifier_calls": 0,
            "temporal_input_tracks_detections": 0,
            "temporal_confirmation_outputs": 0,
            "event_evaluation_calls": 0,
            "confirmed_events": 0,
        }
        self._last_inference_error_log_at = 0.0
        self._capture_generation = 0
        self._connected_at: Optional[float] = None
        self._last_inference_status: Optional[InferenceStatus] = None
        self._last_batch_size: Optional[int] = None
        self._result_generation: Optional[Tuple[int, int]] = None
        self._annotated_packet: Optional[FramePacket] = None
        self._encoded_ai_at: Optional[float] = None
        self._encoded_frame_id: Optional[int] = None
        self._last_display_ack_frame_id = 0

        # Chỉ số FPS đọc khung hình và FPS suy luận model riêng biệt
        self.capture_fps: float = 0.0
        self.inference_fps: float = 0.0
        self.display_fps: float = 0.0
        self.infer_ms: float = 0.0
        self.end_to_end_latency_ms: float = 0.0
        self.inference_frames: int = 0
        self.dropped_frames: int = 0
        self.queue_depth: int = 0
        self._inference_ticks = deque(maxlen=50)
        self._display_ticks = deque(maxlen=100)
        self._displayed_by_client: Dict[str, int] = {}
        self.displayed_frames = 0
        self.is_displayed: bool = True
        self.focused_preview = False
        self.grid_preview = False
        self._last_display_encode_monotonic: float = 0.0
        self._latency_samples: deque = deque(maxlen=120)
        self.latency_p50_ms: float = 0.0
        self.latency_p95_ms: float = 0.0
        self.lock_wait_ms: float = 0.0
        self.last_update_ts: float = 0.0
        self.last_update_str: str = "--:--:--"
        self.disconnected_at_str: str = time.strftime("%H:%M:%S")
        self.frame_count: int = 0
        self.last_inferred_frame_id: int = 0
        self._pending_infer_frame_id: int = 0
        self.reconnect_attempts: int = 0
        self.resolution_str: str = "N/A"
        self.latest_raw_bgr: Optional[np.ndarray] = None
        # Same-frame acquisition clock; monotonic seconds are used only for
        # durations inside this process (never persisted as calendar time).
        self.latest_capture_monotonic: float = 0.0
        self._latest_packet: Optional[FramePacket] = None
        self.last_successful_inference_monotonic: Optional[float] = None
        self.max_inference_gap_seconds: float = 0.0
        self.frame_age_at_inference_ms: float = 0.0
        self._last_temporal_timestamp: Optional[float] = None

        # Trạng thái phát hiện hiện tại
        self._last_suspect_notice = -float("inf")
        self.alert_level: str = "SAFE"  # "SAFE" | "SUSPECT" | "FIRE" | "CONN_ERROR"
        self.primary_label: str = ""
        self.max_confidence: float = 0.0
        self.active_hits: int = 0
        self.window_size: int = self.verification_window_n
        self.temporal_score: float = 0.0
        self.last_boxes: List[DetectionBox] = []

        init_rgb = create_status_placeholder_rgb(
            self.config.name, "DISCONNECTED", self.error_detail
        )
        self.latest_rgb_frame: np.ndarray = init_rgb
        self.latest_jpeg_b64: str = encode_rgb_to_jpeg_b64(init_rgb, quality=settings.jpeg_quality)
        self.preview_rgb_frame: Optional[np.ndarray] = None

    def _set_placeholder(self, status: str, detail: str):
        """Cập nhật cả khung hình RGB và chuỗi JPEG Base64 cho trạng thái thông báo."""
        if status != "CONNECTED":
            self.disconnected_at_str = time.strftime("%H:%M:%S")
        rgb = create_status_placeholder_rgb(self.config.name, status, detail)
        self._encoded_frame_id = None
        self.latest_rgb_frame = rgb
        self.latest_jpeg_b64 = encode_rgb_to_jpeg_b64(rgb, quality=self.settings.jpeg_quality)

    def _log(self, msg: str):
        safe_msg = mask_rtsp_credentials(msg)
        if self.log_callback:
            self.log_callback(f"[{self.config.cam_id}] {safe_msg}")

    def start(self):
        """Serialize lifecycle operations so manual reconnect cannot duplicate workers."""
        with self.lifecycle_lock:
            self._start()

    def _start(self, reconnecting: bool = False):
        """Khởi chạy kết nối camera (tách biệt luồng đọc khung hình và luồng suy luận YOLO)."""
        with self.lock:
            if getattr(self.detector, "model_loaded", True) is False:
                detail = getattr(self.detector, "error_message", "") or "A valid fire/smoke checkpoint is not loaded."
                self.running = False
                self.status = "ERROR"
                self.lifecycle_state = "ERROR"
                self.error_detail = str(detail)
                self._set_placeholder("ERROR", self.error_detail)
                self._log(f"Camera connect rejected: {self.error_detail}")
                return
            if self.config.source_type == "UNASSIGNED" or (
                self.config.source_type != "WEBCAM" and not str(self.config.source).strip()
            ):
                self.running = False
                self.paused = False
                self.status = "DISCONNECTED"
                self.lifecycle_state = "STOPPED"
                self.error_detail = "Chưa gán nguồn camera. Hãy chọn Camera đang hoạt động hoặc gắn File Video để test."
                self._set_placeholder("DISCONNECTED", self.error_detail)
                return
            if self.running and self.thread and self.thread.is_alive():
                self.paused = False
                if self.status == "PAUSED":
                    self.status = "CONNECTED"
                    self.lifecycle_state = "RUNNING"
                return
            if any(t and t.is_alive() for t in (self.thread, self.infer_thread)):
                raise RuntimeError("Previous camera threads have not stopped; refusing duplicate workers")
            self.stop_event.clear()
            self.running = True
            self.paused = False
            self.reconnect_attempts = 0
            self.frame_count = 0
            self.last_inferred_frame_id = 0
            self.inference_frames = 0
            self.dropped_frames = 0
            self.queue_depth = 0
            self.inference_fps = 0.0
            self.infer_ms = 0.0
            self.end_to_end_latency_ms = 0.0
            self._inference_ticks.clear()
            self._display_ticks.clear()
            self._displayed_by_client.clear()
            self._last_display_ack_frame_id = 0
            self.display_fps = 0.0
            self.last_successful_inference_monotonic = None
            self.max_inference_gap_seconds = 0.0
            self.frame_age_at_inference_ms = 0.0
            self._last_temporal_timestamp = None
            self._clear_capture_packet()
            self.status = "RECONNECTING" if reconnecting else "CONNECTING"
            self.lifecycle_state = self.status
            self.error_detail = f"Đang kết nối tới {self.config.masked_source}..."
            self._set_placeholder("RECONNECTING", self.error_detail)
            self.verifier.reset()
            self.tracker.reset()
            self.features_extractor.reset()
            self.infer_event.clear()
            self.thread = threading.Thread(
                target=self._run_loop, name=f"firewatch-capture-{self.config.cam_id}", daemon=True
            )
            self.infer_thread = threading.Thread(
                target=self._infer_loop, name=f"firewatch-inference-{self.config.cam_id}", daemon=True
            )
            if getattr(self.event_db, "incidents", None):
                self.event_db.alert_manager.begin_camera_session(self.config.cam_id)
            self.thread.start()
            self.infer_thread.start()
        monitor = getattr(self.event_db, "incidents", None)
        if monitor:
            monitor.start()
        self._log(f"Đang kết nối nguồn [{self.config.source_type}]: {self.config.masked_source}")

    def pause(self):
        """Tạm dừng / tiếp tục luồng camera."""
        with self.lock:
            if self.running:
                self.paused = not self.paused
                self.status = "PAUSED" if self.paused else "CONNECTED"
                self.lifecycle_state = "PAUSED" if self.paused else "RUNNING"
                if self.paused:
                    self.capture_fps = 0.0
                    self.inference_fps = 0.0
                    self._clear_capture_packet()
                    self._set_placeholder("PAUSED", "Đã tạm dừng bởi người vận hành")
        if self.paused:
            self._cancel_inference()
        self._log("Tạm dừng luồng" if self.paused else "Tiếp tục luồng")

    def stop(self):
        """Stop both threads before allowing the next generation to start."""
        with self.lifecycle_lock:
            self._stop()

    def _stop(self):
        """Ngắt kết nối hoàn toàn luồng camera và giải phóng VideoCapture, đưa về trạng thái STOPPED."""
        shutdown_started = time.monotonic()
        self.running = False
        self.stop_event.set()
        self.paused = False
        self.infer_event.set()
        self._cancel_inference()
        t = self.thread
        it = self.infer_thread
        current_thread = threading.current_thread()
        for thread, timeout in ((t, 3.0), (it, 5.0)):
            if thread and thread.is_alive() and thread is not current_thread:
                thread.join(timeout=timeout)

        alive_threads = [
            thread
            for thread in (t, it)
            if thread and thread.is_alive() and thread is not current_thread
        ]
        for thread in alive_threads:
            thread.join(timeout=3.0)
        alive_threads = [
            thread
            for thread in (t, it)
            if thread and thread.is_alive() and thread is not current_thread
        ]
        if alive_threads:
            LOGGER.error(
                "camera_shutdown_timeout camera_id=%s source_type=%s status=%s elapsed_seconds=%.3f "
                "alive_threads=%s",
                self.config.cam_id,
                self.config.source_type,
                self.status,
                time.monotonic() - shutdown_started,
                [f"{thread.name}(ident={thread.ident})" for thread in alive_threads],
            )
            raise RuntimeError("Camera shutdown timed out; retained thread handles for safe retry")
        self.thread = None
        self.infer_thread = None
        with self.lock:
            self.status = "DISCONNECTED"
            self.lifecycle_state = "STOPPED"
            self.capture_fps = 0.0
            self.inference_fps = 0.0
            self.infer_ms = 0.0
            self.latest_raw_bgr = None
            self.alert_level = "SAFE"
            self.primary_label = ""
            self.max_confidence = 0.0
            self.active_hits = 0
            self.error_detail = "Camera chưa được kết nối. Nhấn Bắt đầu giám sát để khởi động."
            self._set_placeholder("DISCONNECTED", self.error_detail)
            self.verifier.reset()
            self.tracker.reset()
            self.features_extractor.reset()
        self._log("Đã ngắt kết nối và giải phóng VideoCapture (STOPPED).")

    def reconnect(self):
        """Ngắt kết nối hiện tại và thực hiện kết nối lại ngay lập tức."""
        self._log(f"Kết nối lại thủ công ({self.config.masked_source})...")
        with self.lifecycle_lock:
            self.stop()
            self._start(reconnecting=True)

    def test_connection(self) -> Tuple[bool, str, np.ndarray]:
        """Kiểm tra kết nối thực tế tới nguồn camera và trả về hình ảnh xem trước (Preview)."""
        with self.lock:
            if self.running and self.status == "CONNECTED" and self.preview_rgb_frame is not None:
                msg = f"Kết nối thành công ({self.config.masked_source} | Độ phân giải: {self.resolution_str})"
                return True, msg, self.preview_rgb_frame

        cap, _, err = open_opencv_capture(
            source=self.config.source,
            source_type=self.config.source_type,
            webcam_index=self.config.webcam_index,
            capture_width=self.settings.capture_width,
        )
        if cap is None:
            err_frame = create_status_placeholder_rgb(self.config.name, "ERROR", err)
            with self.lock:
                if not self.running:
                    self.status = "ERROR"
                    self.error_detail = err
                    self.latest_rgb_frame = err_frame
                    self.latest_jpeg_b64 = encode_rgb_to_jpeg_b64(err_frame, quality=self.settings.jpeg_quality)
            self._log(f"Kiểm tra kết nối thất bại: {err}")
            return False, err, err_frame

        try:
            ret, frame = cap.read()
            if not ret or frame is None:
                err_msg = f"Mở được nguồn {self.config.masked_source} nhưng không đọc được khung hình."
                err_frame = create_status_placeholder_rgb(self.config.name, "ERROR", err_msg)
                self._log(err_msg)
                return False, err_msg, err_frame

            h, w = frame.shape[:2]
            res_str = f"{w}x{h}"

            # Thu gọn ảnh trước khi suy luận thử để phản hồi tức thì
            max_dim = max(320, int(self.settings.capture_width))
            if max(w, h) > max_dim:
                scale = max_dim / float(max(w, h))
                proc = cv2.resize(frame, (max(160, int(w * scale)), max(160, int(h * scale))), interpolation=cv2.INTER_LINEAR)
            else:
                proc = frame.copy()

            boxes, infer_ms = self.detector.detect_frame(
                proc,
                conf_threshold=self.settings.conf_threshold,
                imgsz=self.inference_imgsz,
                non_blocking=False,
            )
            boxes = boxes or []
            display_frame, display_boxes = prepare_display_frame(
                frame,
                proc.shape[:2],
                boxes,
                max_side=self.settings.display_width,
            )
            annotated = SharedFireSmokeDetector.draw_annotations(
                frame=display_frame,
                boxes=display_boxes,
                cam_name=self.config.name,
                alert_level="FIRE" if any(b.label == "FIRE" for b in boxes) else "SAFE",
                fps=1000.0 / infer_ms if infer_ms > 0 else 0.0,
                exclusion_zones=self.config.exclusion_zones,
                inplace=True,
            )
            rgb_prev = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
            jpeg_b64 = encode_bgr_to_jpeg_b64(annotated, quality=self.settings.jpeg_quality)
            with self.lock:
                self.preview_rgb_frame = rgb_prev
                self.resolution_str = res_str
                if not self.running:
                    self.latest_rgb_frame = rgb_prev
                    self.latest_jpeg_b64 = jpeg_b64
            ok_msg = (
                f"Kết nối thành công tới {self.config.masked_source} "
                f"(Độ phân giải: {res_str}, Phát hiện thử: {len(boxes)} đối tượng, {infer_ms:.1f} ms)."
            )
            self._log(ok_msg)
            return True, ok_msg, rgb_prev
        finally:
            try:
                cap.release()
            except Exception:
                pass

    def _cancel_inference(self) -> None:
        cancel = getattr(self.detector, "cancel_camera_inference", None)
        if callable(cancel):
            cancel(self.config.cam_id)

    def _clear_capture_packet(self) -> None:
        self._capture_generation += 1
        self.latest_raw_bgr = None
        self.latest_capture_monotonic = 0.0
        self._latest_packet = None
        self._pending_infer_frame_id = 0
        self._annotated_packet = None
        self._encoded_ai_at = None
        self._encoded_frame_id = None
        self._result_generation = None
        self._last_inference_status = None
        self._last_batch_size = None
        self.last_boxes = []

    def _inference_generation(self) -> Tuple[int, int]:
        generation = getattr(self.detector, "model_generation", 0)
        return self._capture_generation, generation if isinstance(generation, int) else 0

    def _accepts_inference(self, generation: Tuple[int, int]) -> bool:
        return (
            self.running and not self.paused and self.status == "CONNECTED"
            and getattr(self.detector, "_model_reloading", False) is not True
            and self._inference_generation() == generation
        )

    def _ai_stale_seconds(self) -> float:
        return max(2.0, 3.0 / max(1, self.config.inference_fps))

    def _ai_health(self, now: float, scheduler: Optional[Dict[str, Any]]) -> str:
        if getattr(self.detector, "model_loaded", True) is False:
            return "MODEL_UNAVAILABLE"
        if self.status == "RECONNECTING":
            return "RECONNECTING"
        if self.status != "CONNECTED":
            return "INACTIVE"
        if getattr(self.detector, "_model_reloading", False) is True:
            return "AI_DEGRADED"
        if (self.infer_thread is not None and not self.infer_thread.is_alive()) or (
            scheduler is not None and (scheduler["stalled"] or not scheduler["worker_alive"])
        ):
            return "AI_STALLED"
        last = self.last_successful_inference_monotonic if self._result_generation == self._inference_generation() else None
        since = last if last is not None else self._connected_at
        if since is not None and now - since > self._ai_stale_seconds():
            return "AI_STALLED"
        if last is None or self._last_inference_status in (
            InferenceStatus.FAILED, InferenceStatus.UNAVAILABLE, InferenceStatus.TIMED_OUT,
        ):
            return "AI_DEGRADED"
        return "AI_HEALTHY"

    def _infer_loop(self):
        """Luồng suy luận YOLO bất đồng bộ: chạy song song với luồng đọc video để video luôn đạt 24-30 FPS."""
        last_inference_at = 0.0
        deferred_frame_id = 0
        temporal_generation = self._inference_generation()
        wait_timeout = 0.05
        while self.running:
            self.infer_event.wait(timeout=wait_timeout)
            self.infer_event.clear()
            wait_timeout = 0.05
            if not self.running:
                break
            if self.paused or self.status != "CONNECTED":
                time.sleep(0.05)
                continue

            with self.lock:
                requested_frame_id = self.frame_count
            if requested_frame_id <= self.last_inferred_frame_id:
                continue

            if deferred_frame_id and deferred_frame_id != requested_frame_id:
                with self.lock:
                    self.pipeline_counters["inference_skipped_rate_limit"] += 1
                deferred_frame_id = 0

            if not deferred_frame_id:
                with self.lock:
                    self.pipeline_counters["inference_requests"] += 1
            min_interval = 1.0 / max(1, min(60, int(self.config.inference_fps)))
            remaining = last_inference_at + min_interval - time.perf_counter()
            if remaining > 0:
                deferred_frame_id = requested_frame_id
                wait_timeout = min(wait_timeout, remaining)
                continue
            deferred_frame_id = 0
            uses_micro_batch = bool(
                hasattr(self.detector, "uses_gpu_micro_batch")
                and self.detector.uses_gpu_micro_batch() is True
                and hasattr(self.detector, "submit_frame_result")
            )
            admission = None if uses_micro_batch else self.inference_admission
            admission_acquired = False
            if admission is not None:
                # The shared detector serves camera workers one at a time. Keep
                # the FIFO ticket long enough for slower multi-camera workloads;
                # no frame backlog is stored, since the latest frame is read
                # only after this worker receives its turn.
                admission_acquired = admission.acquire(timeout=2.0, cancel_event=self.stop_event)
                if not admission_acquired:
                    if self.running:
                        with self.lock:
                            self.pipeline_counters["inference_skipped_admission"] += 1
                    continue

            acquire_slot = getattr(self.detector, "acquire_inference_slot", None)
            release_slot = getattr(self.detector, "release_inference_slot", None)
            uses_fair_slot = (
                not uses_micro_batch
                and not admission_acquired
                and callable(acquire_slot)
                and callable(release_slot)
            )
            slot_acquired = False
            if uses_fair_slot:
                slot_acquired = acquire_slot(timeout=5.0, cancel_event=self.stop_event)
                if not slot_acquired:
                    if self.running:
                        with self.lock:
                            self.pipeline_counters["inference_skipped_busy"] += 1
                    if admission_acquired:
                        admission.release()
                    continue

            try:
                if not self.running or self.paused or self.status != "CONNECTED":
                    continue

                # Take the atomic packet only after our FIFO turn so another camera's
                # inference cannot leave this worker processing a stale/mismatched frame.
                with self.lock:
                    generation = self._inference_generation()
                    pkt = self._latest_packet
                    if pkt is not None:
                        raw_frame = pkt.frame
                        fid = pkt.frame_id
                        captured_at = pkt.captured_monotonic
                    else:
                        raw_frame = self.latest_raw_bgr
                        fid = self.frame_count
                        captured_at = self.latest_capture_monotonic

                if raw_frame is None or fid <= self.last_inferred_frame_id:
                    continue

                self.last_inferred_frame_id = fid
                infer_input = raw_frame
                inference_started_at = time.monotonic()
                if not math.isfinite(captured_at) or captured_at <= 0:
                    captured_at = inference_started_at
                    with self.lock:
                        self.pipeline_counters["temporal_timestamp_fallbacks"] += 1
                if self._last_temporal_timestamp is not None and captured_at <= self._last_temporal_timestamp:
                    with self.lock:
                        self.pipeline_counters["inference_skipped_out_of_order_timestamp"] += 1
                    continue
                frame_age_ms = max(0.0, inference_started_at - captured_at) * 1000.0

                if temporal_generation != generation:
                    self.tracker.reset()
                    self.verifier.reset()
                    self.features_extractor.reset()
                    self._last_temporal_timestamp = None
                    temporal_generation = generation
                self.verifier.update_params(
                    window_size_n=self.verification_window_n,
                    confirm_frames_k=self.settings.confirm_frames_k,
                    suspect_frames_k=self.settings.suspect_frames_k,
                    cooldown_sec=self.settings.alert_cooldown_sec,
                    feature_threshold=getattr(self.settings, "feature_threshold", 0.0),
                    allow_static_fire=str(self.config.source_type).upper() == "VIDEO_TEST",
                )

                with self.lock:
                    self.pipeline_counters["inference_attempts"] += 1
                    self.pipeline_counters["detector_inference_calls"] += 1
                admitted_at = time.perf_counter()
                infer_kwargs = {
                    "conf_threshold": self.settings.conf_threshold,
                    "imgsz": self.inference_imgsz,
                    "non_blocking": True,
                }
                if uses_fair_slot:
                    infer_kwargs["lock_already_acquired"] = True
                try:
                    if uses_micro_batch:
                        result = self.detector.submit_frame_result(
                            infer_input,
                            cam_id=self.config.cam_id,
                            frame_id=fid,
                            conf_threshold=self.settings.conf_threshold,
                            imgsz=self.inference_imgsz,
                            non_blocking=True,
                            cancel_event=self.stop_event,
                        )
                    else:
                        result = self.detector.detect_frame_result(infer_input, **infer_kwargs)
                except Exception as exc:
                    now_log = time.monotonic()
                    with self.lock:
                        self.pipeline_counters["inference_errors"] += 1
                        self._last_inference_status = InferenceStatus.FAILED
                    if not self._last_inference_error_log_at or now_log - self._last_inference_error_log_at >= 30.0:
                        LOGGER.error(
                            "Camera %s detector inference failed (%s)",
                            self.config.cam_id,
                            type(exc).__name__,
                        )
                        self._last_inference_error_log_at = now_log
                    continue
            finally:
                if slot_acquired:
                    release_slot()
                if admission_acquired:
                    admission.release()

            with self.lock:
                if result.status is InferenceStatus.COMPLETED and (
                    self._inference_generation() != generation
                    or (isinstance(getattr(result, "frame_id", None), int) and result.frame_id != fid)
                    or (isinstance(getattr(result, "model_generation", None), int) and result.model_generation != generation[1])
                    or (pkt is not None and time.monotonic() - captured_at > self._ai_stale_seconds())
                ):
                    self.pipeline_counters["inference_stale_results"] += 1
                    continue
                self._last_inference_status = result.status
                batch_size = getattr(result, "batch_size", None)
                if batch_size is not None:
                    self._last_batch_size = batch_size
                if result.status == InferenceStatus.TIMED_OUT:
                    self.pipeline_counters["inference_timed_out"] += 1
                elif result.status == InferenceStatus.CANCELLED:
                    self.pipeline_counters["inference_cancelled"] += 1
                elif result.status == InferenceStatus.SUPERSEDED:
                    self.pipeline_counters["inference_superseded"] += 1
                elif result.status == InferenceStatus.FAILED:
                    self.pipeline_counters["inference_errors"] += 1
                elif result.status == InferenceStatus.BUSY:
                    self.pipeline_counters["inference_skipped_busy"] += 1
                elif result.status == InferenceStatus.UNAVAILABLE:
                    self.pipeline_counters["inference_unavailable"] += 1
                elif result.status == InferenceStatus.INVALID_INPUT:
                    self.pipeline_counters["inference_invalid_input"] += 1
                elif result.status == InferenceStatus.COMPLETED and result.detections is not None:
                    self.pipeline_counters["inference_completed"] += 1
                    self.pipeline_counters["detector_output_detections"] += len(result.detections)
                else:
                    self.pipeline_counters["inference_errors"] += 1
                    result = None
            if result is None:
                now_log = time.monotonic()
                if not self._last_inference_error_log_at or now_log - self._last_inference_error_log_at >= 30.0:
                    LOGGER.error("Camera %s detector returned an invalid result", self.config.cam_id)
                    self._last_inference_error_log_at = now_log
                continue
            if result.status != InferenceStatus.COMPLETED or not self.running:
                continue
            last_inference_at = admitted_at
            self._last_temporal_timestamp = captured_at
            raw_boxes = result.detections
            new_infer_ms = result.inference_ms
            processed_at = time.monotonic()
            with self.lock:
                if not self._accepts_inference(generation):
                    continue
                self.inference_frames += 1
                self.pipeline_counters["inference_frames_processed"] += 1
                self._inference_ticks.append(processed_at)
                self.inference_fps = (
                    round((len(self._inference_ticks) - 1) / max(1e-6, self._inference_ticks[-1] - self._inference_ticks[0]), 2)
                    if len(self._inference_ticks) > 1 else 0.0
                )
                self.end_to_end_latency_ms = round(max(0.0, processed_at - captured_at) * 1000.0, 2)
                self._latency_samples.append(self.end_to_end_latency_ms)
                if len(self._latency_samples) >= 2:
                    arr = np.fromiter(self._latency_samples, dtype=np.float64)
                    self.latency_p50_ms = round(float(np.percentile(arr, 50)), 2)
                    self.latency_p95_ms = round(float(np.percentile(arr, 95)), 2)
                else:
                    self.latency_p50_ms = self.end_to_end_latency_ms
                    self.latency_p95_ms = self.end_to_end_latency_ms
                self.lock_wait_ms = round(float(getattr(result, "lock_wait_ms", 0.0)), 2)
                if self.last_successful_inference_monotonic is not None:
                    self.max_inference_gap_seconds = max(
                        self.max_inference_gap_seconds,
                        max(0.0, processed_at - self.last_successful_inference_monotonic),
                    )
                self.frame_age_at_inference_ms = round(frame_age_ms, 2)
                self.dropped_frames = max(0, self.frame_count - self.inference_frames)
                self.queue_depth = min(1, max(0, self.frame_count - fid))

            # 1. ByteTrack Association (gán track_id ổn định 2 giai đoạn)
            tracked_boxes = self.tracker.update(raw_boxes, frame=infer_input)
            for track_id in self.tracker.take_retired_track_ids():
                self.features_extractor.reset_track(track_id)
            with self.lock:
                self.pipeline_counters["tracker_calls"] += 1
                self.pipeline_counters["tracker_input_detections"] += len(raw_boxes)
                self.pipeline_counters["tracker_output_tracks"] += sum(1 for b in tracked_boxes if b.track_id > 0)

            # 2. Cập nhật Temporal Visual Features cho từng track
            # Temporal calculations use the acquisition timestamp attached to
            # this exact frame. Detector wait/inference time must not extend
            # the observed event duration. For prerecorded sources this is
            # playback acquisition time, not media PTS (backend PTS is not
            # assumed reliable); event/database timestamps remain UTC wall time.
            now_ts = captured_at
            feature_map = {}
            for b in tracked_boxes:
                if b.track_id > 0:
                    try:
                        feat_res = self.features_extractor.update(
                            track_id=b.track_id,
                            frame_bgr=infer_input,
                            xyxy=b.xyxy,
                            timestamp_sec=now_ts,
                        )
                        feature_map[b.track_id] = feat_res
                    except Exception:
                        pass

            # 3. TemporalVerifier (K/N cửa sổ trượt, temporal features, exclusion zones, cooldown)
            ver_res = self.verifier.update(
                tracked_boxes,
                tracks_assigned=True,
                feature_map=feature_map,
                timestamp_sec=now_ts,
            )
            with self.lock:
                self.pipeline_counters["temporal_verifier_calls"] += 1
                self.pipeline_counters["temporal_input_tracks_detections"] += len(tracked_boxes)
                self.pipeline_counters["temporal_confirmation_outputs"] += len(ver_res.get("confirmed_track_ids", []))
                self.pipeline_counters["event_evaluation_calls"] += 1
            valid_boxes = ver_res["valid_boxes"]
            with self.lock:
                if not self._accepts_inference(generation):
                    continue
                self._result_generation = generation
                self.last_successful_inference_monotonic = processed_at
                self.last_boxes = valid_boxes
                self._annotated_packet = FramePacket(infer_input, fid, captured_at) if valid_boxes else None
                self.infer_ms = round(new_infer_ms, 1)
                previous_level = self.alert_level
                if self.status == "CONNECTED":
                    if (self.alert_level in ("SUSPECT", "FIRE") and ver_res["alert_level"] == "SAFE"
                            and getattr(self.event_db, "incidents", None)):
                        self.event_db.alert_manager.begin_camera_session(self.config.cam_id)
                    self.alert_level = ver_res["alert_level"]
                self.primary_label = ver_res["primary_label"]
                self.max_confidence = ver_res["max_confidence"]
                self.active_hits = ver_res["active_hits"]
                self.window_size = ver_res["window_size"]
                self.temporal_score = round(float(ver_res.get("temporal_score", 0.0)), 3)
                curr_cap_fps = self.capture_fps

            # A stop request can arrive while tracker/temporal processing is
            # finishing. Do not create or enqueue a new alert after disconnect.
            if not self._accepts_inference(generation):
                continue

            self._respond_to_detection(ver_res, previous_level, generation, captured_at,
                                       infer_input, valid_boxes, curr_cap_fps)

    def _respond_to_detection(self, result, previous, generation, captured_at, frame, boxes, fps):
        level = result["alert_level"]
        if level not in ("FIRE", "SUSPECT"):
            return
        monitor = getattr(self.event_db, "incidents", None)
        detected = time.monotonic()
        with self.lock:
            if (not self._accepts_inference(generation)
                    or detected - captured_at > self._ai_stale_seconds()):
                return
            cfg = replace(self.config)
            session = self.thread
            label = result["primary_label"] or "FIRE"
            test = cfg.source_type == "VIDEO_TEST"
            policy = getattr(monitor, "two_level", None)
            if level == "SUSPECT" and not policy:
                if (previous not in ("SUSPECT", "FIRE") and not test and cfg.telegram_enabled
                        and self.telegram_alerts and monitor and detected - self._last_suspect_notice >= 60):
                    if monitor.try_notice(self._send_suspect, generation, cfg.cam_id, label, detected):
                        self._last_suspect_notice = detected
                return
            if level == "SUSPECT":
                if previous in ("SUSPECT", "FIRE"):
                    return
            else:
                if not result["should_trigger_db_alert"] and not (
                        policy and previous == "SUSPECT" and label in ("FIRE", "SMOKE")):
                    return
                if result["should_trigger_db_alert"]:
                    self.pipeline_counters["confirmed_events"] += 1
            # Issue the local alarm before image annotation, DB operations or message delivery.
            ticket = None if test and not policy else self.event_db.alert_manager.trigger_live(
                cfg.cam_id, label, audible=not self.settings.mute_audio, captured_at=captured_at, floor=cfg.floor,
                policy=policy, telegram=cfg.telegram_enabled, video=test,
                immediate=level == "FIRE" and label in ("FIRE", "SMOKE"))
            confirmed_at = utc_now()
        args = (cfg, session, label, result["max_confidence"], frame, boxes, fps,
                ticket, detected, confirmed_at, level)
        if monitor:
            monitor.submit(self._persist_detection, *args)
        else:
            self._persist_detection(*args)

    def _send_suspect(self, generation, cid, label, detected):
        if (self._accepts_inference(generation) and self.alert_level == "SUSPECT"
                and time.monotonic() - detected < 15 and self.config.telegram_enabled
                and self.config.source_type != "VIDEO_TEST"):
            self.telegram_alerts.enqueue_suspect(cid, label)

    def _persist_detection(self, cfg, session, label, confidence, frame, boxes, fps,
                           ticket, detected, confirmed_at, level="FIRE"):
        try:
            snapshot = SharedFireSmokeDetector.draw_annotations(
                frame=frame, boxes=boxes, cam_name=f"{cfg.cam_id} ({cfg.name})",
                alert_level=level, fps=fps, exclusion_zones=cfg.exclusion_zones, inplace=False,
            )
        except Exception:
            LOGGER.exception("Annotation failed for %s, saving original frame", cfg.cam_id)
            snapshot = frame
        test = cfg.source_type == "VIDEO_TEST"
        saved_event = self.event_db.record_event(
            frame=snapshot, camera_name=cfg.cam_id, label=label, confidence=confidence,
            alert_level=level, is_demo=int(test), event_confirmed_at=confirmed_at, ticket=ticket,
            zone_name=cfg.zone_name,
            detection_floor=cfg.floor, detection_area=cfg.name,
        )
        key = saved_event.get("id")
        if not key:
            raise RuntimeError("Không lưu được sự kiện vào SQLite")
        if test:
            self._log(f"Video · {label} · #{key}")
            return
        if ticket is not None:
            saved_event["siren_until"] = ticket.siren_until
        first = saved_event.get("incident_id", key) == key
        monitor = getattr(self.event_db, "incidents", None)
        if first and monitor:
            try:
                monitor.event(self, saved_event, config=cfg, session=session, detected=detected)
            except Exception:
                LOGGER.exception("Cannot schedule evidence for event %s", key)
        try:
            if self.notification_manager is not None:
                queue = self.notification_manager.queue
            else:
                from src.notifications import NotificationQueue
                queue = NotificationQueue(self.event_db.db_path)
            saved_event["location"] = queue.snapshot_location(key, cfg.cam_id)
        except Exception:
            LOGGER.warning("Location unavailable for event %s", key)
        if not first or (ticket and ticket.mode):
            return
        saved_event["camera_display_name"] = cfg.zone_name
        if self.telegram_alerts is not None and self.config.telegram_enabled:
            try:
                if cfg.telegram_enabled:
                    self.telegram_alerts.enqueue(saved_event)
            except Exception:
                LOGGER.exception("Telegram enqueue failed for %s", key)
        if self.notification_manager is not None:
            try:
                self.notification_manager.enqueue_event(saved_event, cfg.cam_id)
            except Exception:
                LOGGER.exception("Web Push enqueue failed for %s", key)
        self._log(f"CẢNH BÁO [{label}] ({confidence:.0%}) tại {cfg.name} · #{key}")

    def _run_loop(self):
        """Vòng lặp đọc frame tốc độ cao (24-30 FPS), hoàn toàn không bị chặn bởi thời gian suy luận YOLO."""
        cap: Optional[cv2.VideoCapture] = None
        is_file: bool = False
        capture_ticks = deque(maxlen=25)

        try:
            while self.running:
                if self.paused:
                    time.sleep(0.08)
                    continue

                # 1. Mở kết nối (hoặc tự kết nối lại khi mất tín hiệu)
                if cap is None or not cap.isOpened():
                    cap, is_file, err_msg = open_opencv_capture(
                        source=self.config.source,
                        source_type=self.config.source_type,
                        webcam_index=self.config.webcam_index,
                        capture_width=self.settings.capture_width,
                    )
                    if cap is None:
                        if is_file:
                            # Nguồn file video: nếu lỗi hoặc không tìm thấy, dừng ngay về ERROR/STOPPED, không lặp tự tìm kết nối
                            with self.lock:
                                self.status = "ERROR"
                                self.lifecycle_state = "ERROR"
                                self.capture_fps = 0.0
                                self.inference_fps = 0.0
                                self.alert_level = "CONN_ERROR"
                                self.error_detail = err_msg or "Không thể đọc tệp video kiểm thử"
                                self._set_placeholder("ERROR", self.error_detail)
                                self.running = False
                            self._log(f"Lỗi đọc tệp video kiểm thử: {err_msg}")
                            break

                        self.reconnect_attempts += 1
                        max_att = max(1, int(self.config.max_reconnect_attempts))
                        if self.config.auto_reconnect and self.reconnect_attempts <= max_att:
                            with self.lock:
                                self.status = "RECONNECTING"
                                self.lifecycle_state = "RECONNECTING"
                                self.capture_fps = 0.0
                                self.inference_fps = 0.0
                                self.alert_level = "CONN_ERROR"
                                self.error_detail = (
                                    f"Mất kết nối. Đang thử lại ({self.reconnect_attempts}/{max_att}): {err_msg}"
                                )
                                self._set_placeholder(
                                    "RECONNECTING",
                                    f"Attempt {self.reconnect_attempts}/{max_att}: {err_msg}",
                                )
                            self._log(
                                f"Thử kết nối lại lần {self.reconnect_attempts}/{max_att} sau "
                                f"{self.config.reconnect_interval_sec}s ({err_msg})"
                            )
                            self.stop_event.wait(self.config.reconnect_interval_sec)
                            continue
                        else:
                            with self.lock:
                                self.status = "ERROR"
                                self.lifecycle_state = "ERROR"
                                self.capture_fps = 0.0
                                self.inference_fps = 0.0
                                self.alert_level = "CONN_ERROR"
                                self.error_detail = err_msg
                                self._set_placeholder("ERROR", err_msg)
                                self.running = False
                            self._log(f"Ngừng kết nối do lỗi: {err_msg}")
                            break

                    self.reconnect_attempts = 0
                    capture_ticks.clear()
                    with self.lock:
                        # Opening a source may finish after pause/stop was requested.
                        if self.paused or not self.running:
                            continue
                        self._clear_capture_packet()
                        self._connected_at = time.monotonic()
                        self._inference_ticks.clear()
                        self._latency_samples.clear()
                        self.latency_p50_ms = 0.0
                        self.latency_p95_ms = 0.0
                        self.max_inference_gap_seconds = 0.0
                        self.last_successful_inference_monotonic = None
                        self.status = "CONNECTED"
                        self.lifecycle_state = "RUNNING"
                        self.error_detail = ""
                        if self.alert_level == "CONN_ERROR":
                            self.alert_level = "SAFE"
                    self._log(f"Đã kết nối thành công ({self.config.masked_source}).")

                # 2. Đọc khung hình từ VideoCapture
                loop_start = time.perf_counter()
                ret, frame = cap.read()
                if not self.running or self.stop_event.is_set():
                    break
                if self.paused:
                    continue

                if not ret or frame is None:
                    if is_file and self.config.loop_video:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            with self.lock:
                                self.pipeline_counters["capture_loop_rewinds"] += 1
                                self.pipeline_counters["capture_normal_eof_loops"] += 1

                    if not ret or frame is None:
                        verified_eof = False
                        if is_file and not self.config.loop_video:
                            try:
                                pos_f = float(cap.get(cv2.CAP_PROP_POS_FRAMES) or 0)
                                total_f = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                                verified_eof = total_f > 0 and pos_f >= total_f
                            except Exception:
                                verified_eof = False
                        with self.lock:
                            self.pipeline_counters["capture_frames_skipped_decode"] += 1
                            if verified_eof:
                                self.pipeline_counters["capture_verified_eof"] += 1
                            elif ret and frame is None:
                                self.pipeline_counters["capture_decode_errors"] += 1
                            else:
                                self.pipeline_counters["capture_read_failures"] += 1
                        try:
                            cap.release()
                        except Exception:
                            pass
                        cap = None

                        if self.config.auto_reconnect and not is_file:
                            with self.lock:
                                self._clear_capture_packet()
                                self.status = "RECONNECTING"
                                self.lifecycle_state = "RECONNECTING"
                                self.capture_fps = 0.0
                                self.inference_fps = 0.0
                                self.alert_level = "CONN_ERROR"
                                self.error_detail = "Mất tín hiệu từ camera, đang tự động kết nối lại..."
                                self._set_placeholder("RECONNECTING", self.error_detail)
                            self._log("Mất tín hiệu hình ảnh. Chuyển sang trạng thái RECONNECTING...")
                            self._cancel_inference()
                            self.stop_event.wait(1.0)
                            continue
                        else:
                            with self.lock:
                                self.status = "DISCONNECTED"
                                self.capture_fps = 0.0
                                self.inference_fps = 0.0
                                self.alert_level = "CONN_ERROR"
                                self.error_detail = "Mất tín hiệu hoặc đã kết thúc video"
                                self._set_placeholder("DISCONNECTED", self.error_detail)
                                self.running = False
                            self._log("Mất tín hiệu hoặc kết thúc luồng video.")
                            break

                next_frame_count = self.frame_count + 1
                captured_at = time.monotonic()
                fh, fw = frame.shape[:2]
                if next_frame_count == 1 or next_frame_count % 30 == 0:
                    self.resolution_str = f"{fw}x{fh}"

                # Thu phóng khung hình xử lý cực nhanh bằng INTER_LINEAR, giới hạn cạnh dài nhất theo capture_width
                cap_max = max(320, int(self.settings.capture_width))
                longest = max(fw, fh)
                if longest > cap_max:
                    scale = cap_max / float(longest)
                    new_w = max(160, int(fw * scale))
                    new_h = max(120, int(fh * scale))
                    proc_frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
                else:
                    proc_frame = frame.copy()

                # Gửi khung hình mới cho luồng _infer_loop theo chu kỳ frame_skip mà không chặn luồng hiển thị
                skip_n = max(1, int(self.settings.frame_skip))
                should_infer = (next_frame_count % skip_n == 0) or (next_frame_count == 1)
                with self.lock:
                    if self.paused or not self.running:
                        continue
                    if should_infer and self._pending_infer_frame_id > self.last_inferred_frame_id:
                        self.pipeline_counters["capture_frames_overwritten"] += 1
                    self.frame_count = next_frame_count
                    self.latest_raw_bgr = proc_frame
                    self.latest_capture_monotonic = captured_at
                    self._latest_packet = FramePacket(
                        frame=proc_frame,
                        frame_id=next_frame_count,
                        captured_monotonic=captured_at,
                    )
                    if should_infer:
                        self._pending_infer_frame_id = next_frame_count
                    self.queue_depth = min(1, max(0, self._pending_infer_frame_id - self.last_inferred_frame_id))
                    if not should_infer:
                        self.pipeline_counters["capture_frames_skipped_sampling"] += 1
                    analyzed = self._annotated_packet
                    show_detection = (
                        analyzed is not None and self._result_generation == self._inference_generation()
                        and captured_at - analyzed.captured_monotonic <= 0.5
                        and self._last_inference_status is InferenceStatus.COMPLETED
                        and getattr(self.detector, "_model_reloading", False) is not True
                    )
                    valid_boxes = list(self.last_boxes) if show_detection else []
                    curr_alert_level = self.alert_level if show_detection else "UNKNOWN"
                    is_displayed_now = bool(self.is_displayed)
                    focused = self.focused_preview and self.config.source_type in FAST_PREVIEW_SOURCES
                    grid = self.grid_preview

                if should_infer:
                    self.infer_event.set()

                # Tính FPS đọc khung hình (capture_fps)
                now_perf = time.perf_counter()
                capture_ticks.append(now_perf)
                actual_capture_fps = (
                    (len(capture_ticks) - 1) / max(1e-6, capture_ticks[-1] - capture_ticks[0])
                    if len(capture_ticks) > 1 else 0.0
                )

                now_str = time.strftime("%H:%M:%S")
                display_cap = float(getattr(self.settings, "display_fps_cap", 8.0) or 0.0)
                if focused and display_cap > 0:
                    display_cap = max(display_cap, FOCUSED_PREVIEW_FPS)
                should_encode_display = is_displayed_now and (
                    display_cap <= 0.0
                    or self._last_display_encode_monotonic <= 0.0
                    or (now_perf - self._last_display_encode_monotonic) >= (1.0 / display_cap)
                )

                # Box overlays belong to their original frame. Reuse the encoded
                # image until the detector publishes another result or it expires.
                if ((focused or grid) and show_detection and self._encoded_frame_id == analyzed.frame_id
                        and self._encoded_ai_at == analyzed.captured_monotonic):
                    should_encode_display = False
                if should_encode_display:
                    # Grid tiles can reuse the already resized capture. AI input stays unchanged.
                    display_source = proc_frame if grid else frame
                    display_frame, display_boxes = prepare_display_frame(
                        analyzed.frame if show_detection else display_source,
                        analyzed.frame.shape[:2] if show_detection else proc_frame.shape[:2],
                        valid_boxes,
                        max_side=min(640, self.settings.display_width) if grid else self.settings.display_width,
                    )
                    annotated_bgr = SharedFireSmokeDetector.draw_annotations(
                        frame=display_frame,
                        boxes=display_boxes,
                        cam_name=f"{self.config.cam_id} ({self.config.name})",
                        alert_level=curr_alert_level,
                        fps=actual_capture_fps,
                        exclusion_zones=self.config.exclusion_zones,
                        inplace=True,
                    )

                    quality = min(75, self.settings.jpeg_quality) if grid else self.settings.jpeg_quality
                    jpeg_b64 = encode_bgr_to_jpeg_b64(annotated_bgr, quality=quality)
                    rgb_img = cv2.cvtColor(annotated_bgr, cv2.COLOR_BGR2RGB)
                    # Carry fractional frame time forward (e.g. 30 Hz input at 20 Hz).
                    if (focused or grid) and display_cap > 0 and self._last_display_encode_monotonic > 0:
                        period = 1.0 / display_cap
                        self._last_display_encode_monotonic = max(
                            now_perf - period, self._last_display_encode_monotonic + period
                        )
                    else:
                        self._last_display_encode_monotonic = now_perf

                    with self.lock:
                        if self.paused or not self.running:
                            continue
                        self.status = "CONNECTED"
                        self.lifecycle_state = "RUNNING"
                        self.capture_fps = round(actual_capture_fps, 1)
                        self.last_update_ts = time.time()
                        self.last_update_str = now_str
                        self.latest_rgb_frame = rgb_img
                        self.latest_jpeg_b64 = jpeg_b64
                        self._encoded_ai_at = analyzed.captured_monotonic if show_detection else None
                        self._encoded_frame_id = analyzed.frame_id if show_detection else next_frame_count
                        self.preview_rgb_frame = rgb_img
                else:
                    with self.lock:
                        if self.paused or not self.running:
                            continue
                        self.status = "CONNECTED"
                        self.lifecycle_state = "RUNNING"
                        self.capture_fps = round(actual_capture_fps, 1)
                        self.last_update_ts = time.time()
                        self.last_update_str = now_str

                # Pace local video files, but read live sources immediately so
                # RTSP/Webcam readers do not fall behind their input streams.
                if is_file:
                    target_fps = max(1, int(self.settings.target_fps_per_cam))
                    target_period = 1.0 / float(target_fps)
                    elapsed = time.perf_counter() - loop_start
                    remain = target_period - elapsed
                    if remain > 0.002:
                        time.sleep(remain)
                    else:
                        time.sleep(0.0005)

        except Exception as e:
            safe_err = mask_rtsp_credentials(str(e))[:50]
            with self.lock:
                self.status = "ERROR"
                self.capture_fps = 0.0
                self.inference_fps = 0.0
                self.alert_level = "CONN_ERROR"
                self.error_detail = f"Lỗi luồng: {safe_err}"
                self._set_placeholder("ERROR", self.error_detail)
                self.running = False
            self._log(f"Ngoại lệ trong luồng camera: {safe_err}")
        finally:
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass

    @property
    def inference_imgsz(self) -> int:
        """Respect fixed-shape backends first; apply high-res VIDEO_TEST demo only when enabled."""
        fixed_size = (
            self.detector.get_fixed_input_size()
            if hasattr(self.detector, "get_fixed_input_size")
            else None
        )
        if not isinstance(fixed_size, bool) and isinstance(fixed_size, (int, np.integer)) and int(fixed_size) > 0:
            return int(fixed_size)
        configured = max(320, int(self.settings.imgsz))
        if str(self.config.source_type).upper() == "VIDEO_TEST" and bool(
            getattr(self.settings, "high_res_video_test_demo", True)
        ):
            return max(configured, 832)
        return configured

    @property
    def verification_window_n(self) -> int:
        """Allow intermittent video-test detections enough time to accumulate K hits."""
        configured = max(2, int(self.settings.window_size_n))
        if str(self.config.source_type).upper() == "VIDEO_TEST":
            return max(configured, 16)
        return configured

    def get_snapshot(self) -> Dict[str, Any]:
        """Lấy bản sao trạng thái hiện tại của camera một cách an toàn đa luồng (đã ẩn mật khẩu RTSP)."""
        get_scheduler = getattr(self.detector, "get_scheduler_metrics", None)
        scheduler = get_scheduler() if callable(get_scheduler) else None
        if not isinstance(scheduler, dict):
            scheduler = None
        with self.lock:
            now = time.monotonic()
            health = self._ai_health(now, scheduler)
            capture_age = now - self.latest_capture_monotonic if self.latest_capture_monotonic else None
            capture_healthy = self.status == "CONNECTED" and capture_age is not None and capture_age <= 2.0
            current_ai = health == "AI_HEALTHY" and capture_healthy
            boxes = (
                self.last_boxes if current_ai and self._annotated_packet is not None
                and now - self._annotated_packet.captured_monotonic <= 0.5 else []
            )
            show_jpeg = self._encoded_ai_at is None or (current_ai and now - self._encoded_ai_at <= 0.5)
            return {
                "cam_id": self.config.cam_id,
                "name": self.config.name,
                "floor": self.config.floor,
                "source_type": self.config.source_type,
                "masked_source": self.config.masked_source,
                "webcam_index": self.config.webcam_index,
                "enabled": self.config.enabled,
                "telegram_enabled": self.config.telegram_enabled,
                "inference_target_fps": self.config.inference_fps,
                "auto_reconnect": self.config.auto_reconnect,
                "status": self.status,  # "CONNECTED" | "DISCONNECTED" | "RECONNECTING" | "ERROR" | "PAUSED"
                "lifecycle_state": self.lifecycle_state,  # "STOPPED" | "CONNECTING" | "RUNNING" | "RECONNECTING" | "ERROR" | "PAUSED"
                "is_connected": (self.status == "CONNECTED"),
                "error_detail": mask_rtsp_credentials(self.error_detail),
                "fps": self.capture_fps,
                "capture_fps": self.capture_fps,
                "actual_capture_fps": self.capture_fps if capture_healthy and self.capture_fps > 0 else None,
                "actual_inference_fps": self.inference_fps if current_ai and len(self._inference_ticks) > 1 else None,
                "actual_display_fps": self.display_fps if self.is_displayed and len(self._display_ticks) > 1
                and now - self._display_ticks[-1] <= 2.0 else None,
                "capture_healthy": capture_healthy,
                "capture_generation": self._capture_generation,
                "capture_age_seconds": capture_age,
                "inference_worker_alive": self.infer_thread.is_alive() if self.infer_thread else None,
                "ai_health": health,
                "gpu_scheduler": scheduler,
                "batch_size": self._last_batch_size,
                "inference_timeout_count": self.pipeline_counters["inference_timed_out"],
                "inference_failure_count": self.pipeline_counters["inference_errors"],
                "frame_coverage": self.inference_frames / self.frame_count if self.frame_count > 0 else None,
                "backend": "onnx-cpu" if getattr(self.detector, "_uses_onnx_cpu", False) is True
                else getattr(self.detector, "backend", self.settings.inference_backend),
                "device": getattr(self.detector, "device", self.settings.device),
                "inference_fps": self.inference_fps,
                "display_fps": self.display_fps,
                "infer_ms": self.infer_ms,
                "end_to_end_latency_ms": self.end_to_end_latency_ms,
                "latency_p50_ms": self.latency_p50_ms,
                "latency_p95_ms": self.latency_p95_ms,
                "latency_sampling_method": "completed_inference_rolling_deque_120",
                "lock_wait_ms": self.lock_wait_ms,
                "is_displayed": self.is_displayed,
                "effective_imgsz": self.inference_imgsz,
                "skips_sampling": int(self.pipeline_counters.get("capture_frames_skipped_sampling", 0)),
                "skips_rate_limit": int(self.pipeline_counters.get("inference_skipped_rate_limit", 0)),
                "skips_busy": int(self.pipeline_counters.get("inference_skipped_busy", 0)),
                "skips_queue_overwrite": int(self.pipeline_counters.get("capture_frames_overwritten", 0)),
                "skips_decode": int(self.pipeline_counters.get("capture_frames_skipped_decode", 0)),
                "normal_eof_loops": int(self.pipeline_counters.get("capture_normal_eof_loops", 0)),
                "loop_rewinds": int(self.pipeline_counters.get("capture_loop_rewinds", 0)),
                "verified_eof": int(self.pipeline_counters.get("capture_verified_eof", 0)),
                "read_failures": int(self.pipeline_counters.get("capture_read_failures", 0)),
                "decode_errors": int(self.pipeline_counters.get("capture_decode_errors", 0)),
                "temporal_clock_semantics": "capture_monotonic; prerecorded inputs use playback acquisition time, not media PTS",
                "captured_frames": self.frame_count,
                "processed_frames": self.inference_frames,
                # Lifetime totals since this worker instance was created.
                "inference_accounting": dict(self.pipeline_counters),
                "inference_busy_ratio": round(
                    self.pipeline_counters["inference_skipped_busy"] /
                    max(1, self.pipeline_counters["inference_attempts"]), 4
                ),
                "last_successful_inference_age_seconds": (
                    round(max(0.0, time.monotonic() - self.last_successful_inference_monotonic), 3)
                    if self.last_successful_inference_monotonic is not None
                    and self._result_generation == self._inference_generation() else None
                ),
                "max_inference_gap_seconds": round(self.max_inference_gap_seconds, 3),
                "measured_max_inference_gap_seconds": round(self.max_inference_gap_seconds, 3)
                if len(self._inference_ticks) > 1 else None,
                "frame_age_at_inference_ms": self.frame_age_at_inference_ms,
                "dropped_frames": self.dropped_frames,
                "queue_depth": self.queue_depth,
                "displayed_frames": self.displayed_frames,
                "resolution": self.resolution_str,
                "inference_imgsz": self.inference_imgsz,
                "last_update_str": self.last_update_str,
                "disconnected_at_str": self.disconnected_at_str,
                "alert_level": self.alert_level if current_ai or self.status != "CONNECTED" else "UNKNOWN",
                "primary_label": self.primary_label if current_ai or self.status != "CONNECTED" else "",
                "max_confidence": self.max_confidence if current_ai or self.status != "CONNECTED" else 0.0,
                "active_hits": self.active_hits,
                "window_size": self.window_size,
                "confirm_k": self.settings.confirm_frames_k,
                "frame_rgb": self.latest_rgb_frame if show_jpeg else None,
                "jpeg_b64": self.latest_jpeg_b64 if show_jpeg else None,
                "display_frame_id": self._encoded_frame_id if show_jpeg else None,
                "preview_rgb": self.preview_rgb_frame if show_jpeg else None,
                "box_count": len(boxes),
                "boxes": [
                    {
                        "label": b.label,
                        "confidence": round(float(b.confidence), 3),
                        "track_id": int(b.track_id),
                        "xyxy": tuple(b.xyxy),
                    }
                    for b in boxes
                ],
                "temporal_score": self.temporal_score,
                "exclusion_zones": list(self.config.exclusion_zones),
                "reconnect_attempts": self.reconnect_attempts,
            }

    def record_displayed_frame(self, client_id: str, frame_id: int) -> None:
        """Record client display acknowledgment without doing image encoding."""
        with self.lock:
            previous = self._displayed_by_client.get(client_id, 0)
            if frame_id > previous:
                self._displayed_by_client[client_id] = frame_id
            if frame_id > self._last_display_ack_frame_id:
                self._last_display_ack_frame_id = frame_id
                self._display_ticks.append(time.perf_counter())
                self.displayed_frames += 1
                if len(self._display_ticks) > 1:
                    elapsed = self._display_ticks[-1] - self._display_ticks[0]
                    self.display_fps = round((len(self._display_ticks) - 1) / max(1e-6, elapsed), 2)

    def remove_display_client(self, client_id: str) -> None:
        """Release per-client display accounting after a WebSocket closes."""
        with self.lock:
            self._displayed_by_client.pop(client_id, None)


class MultiCameraManager:
    """Bộ điều phối trung tâm quản lý 9 luồng camera (bố cục 3x3), Detector dùng chung và SQLite."""

    def __init__(
        self,
        db_path: str = "alerts.db",
        model_path: str = "best.pt",
        auto_assign_videos: bool = True,
        detector: Optional[SharedFireSmokeDetector] = None,
        runtime_config: Optional[RuntimeInferenceConfig] = None,
    ):
        self.start_time = time.time()
        self.performance_preset = "Balanced"
        self.requested_profile = "Balanced"
        self.effective_profile = "CPU_BALANCED"
        self.effective_profile_details: Dict[str, Any] = {}
        self._custom_fps_cameras: set[str] = set()
        self._display_clients: Dict[str, Tuple[set[str], float]] = {}
        self._display_clients_lock = threading.Lock()
        self.default_camera_ids: List[str] = ["CAM-01", "CAM-02", "CAM-03", "CAM-04"]
        self.runtime_config = runtime_config or load_runtime_config()
        self.settings = SystemSettings(model_path=model_path)
        if self.runtime_config is not None:
            self.runtime_config.apply_to(self.settings)

        # Validate an explicitly requested checkpoint/backend/device before
        # creating database or notification workers. Legacy startup keeps its
        # previous detector constructor and does not select another checkpoint.
        if detector is not None:
            self.detector = detector
        elif self.runtime_config is not None:
            self.detector = SharedFireSmokeDetector(
                model_path=self.settings.model_path,
                conf_threshold=self.settings.conf_threshold,
                imgsz=self.settings.imgsz,
                iou_threshold=self.settings.iou_threshold,
                backend=self.settings.inference_backend,
                device=self.settings.device,
                expected_sha256=self.settings.checkpoint_sha256,
                expected_class_mapping=self.settings.class_mapping,
                architecture=self.settings.model_architecture,
                onnx_intra_op_threads=getattr(self.settings, "onnx_intra_op_threads", None),
                onnx_inter_op_threads=getattr(self.settings, "onnx_inter_op_threads", 1),
                gpu_batch_size=getattr(self.settings, "gpu_batch_size", 4),
                gpu_batch_wait_ms=getattr(self.settings, "gpu_batch_wait_ms", 2.0),
            )
        else:
            self.detector = SharedFireSmokeDetector(
                model_path=self.settings.model_path,
                conf_threshold=self.settings.conf_threshold,
                imgsz=self.settings.imgsz,
                onnx_intra_op_threads=getattr(self.settings, "onnx_intra_op_threads", None),
                onnx_inter_op_threads=getattr(self.settings, "onnx_inter_op_threads", 1),
                gpu_batch_size=getattr(self.settings, "gpu_batch_size", 4),
                gpu_batch_wait_ms=getattr(self.settings, "gpu_batch_wait_ms", 2.0),
            )

        self.alert_manager = AlertManager(db_path=db_path)
        self.event_db = EventDatabase(alert_manager=self.alert_manager, db_path=db_path)
        from src.evacuation import FloorPlans
        self.floor_plans = FloorPlans(db_path)
        self.telegram_alerts = TelegramAlertDispatcher(db_path=db_path)
        self.telegram_alerts.route_lookup = self.floor_plans.route
        self.notification_manager = NotificationManager(db_path=db_path)
        self._inference_admission = InferenceAdmission()
        self._model_switch_lock = threading.Lock()
        self._model_switch_status: Dict[str, Any] = {"state": "idle"}

        self.logs: deque = deque(maxlen=100)
        self.log_lock = threading.Lock()

        self.camera_configs: List[CameraConfig] = get_default_9_cameras(
            auto_assign_videos=auto_assign_videos
        )
        self.camera_restore_errors: List[Dict[str, str]] = []
        self._initialize_camera_config_table()
        self._initialize_runtime_preferences_table()
        self._restore_camera_configs()
        self._floor_lock = threading.Lock()
        with closing(sqlite3.connect(db_path)) as conn, conn:
            conn.execute("CREATE TABLE IF NOT EXISTS camera_floors (camera_id TEXT PRIMARY KEY, floor TEXT NOT NULL)")
            floors = dict(conn.execute("SELECT camera_id, floor FROM camera_floors"))
        for cfg in self.camera_configs:
            cfg.floor = floors.get(cfg.cam_id, "")
        for cfg in self.camera_configs:
            if getattr(cfg, "custom_inference_fps", False):
                self._custom_fps_cameras.add(cfg.cam_id)
        self.workers: Dict[str, CameraStreamWorker] = {}
        for cfg in self.camera_configs:
            self.workers[cfg.cam_id] = CameraStreamWorker(
                config=cfg,
                detector=self.detector,
                event_db=self.event_db,
                settings=self.settings,
                log_callback=self.add_log,
                telegram_alerts=self.telegram_alerts,
                notification_manager=self.notification_manager,
                inference_admission=self._inference_admission,
            )
        self._restore_runtime_preferences()
        self.telegram_alerts.suspect_check = self._suspect_is_current
        from src.voice_dispatcher import VoiceDispatcher
        self.voice = VoiceDispatcher(self)
        self.alert_manager.on_transition = self.voice.transition
        self.incidents = IncidentMonitor(self)
        self.event_db.incidents = self.incidents
        from src.two_level import TwoLevel
        self.two_level = TwoLevel(self)
        self.incidents.two_level = self.alert_manager.two_level = self.two_level

        self.add_log("Khởi tạo trung tâm điều hành 9 Camera (3x3 Grid) thành công.")
        model_info = self.detector.get_model_info()
        if model_info["loaded"]:
            self.add_log(
                f"Đã nạp model YOLO: {model_info['path']} trên {model_info.get('device', 'CPU')} | Lớp: {model_info['names']}"
            )
        else:
            self.add_log(f"⚠️ CẢNH BÁO MODEL: {model_info['error']}")

    def _suspect_is_current(self, cid):
        if getattr(getattr(self, "incidents", None), "two_level", None):
            return False
        worker = self.workers.get(cid)
        return bool(worker and worker.running and worker.config.telegram_enabled
                    and worker.config.source_type != "VIDEO_TEST"
                    and worker.get_snapshot()["alert_level"] == "SUSPECT")

    def _initialize_camera_config_table(self) -> None:
        """Create the additive camera configuration table without touching event history."""
        with closing(sqlite3.connect(self.event_db.db_path, timeout=10)) as conn, conn:
            conn.execute("PRAGMA busy_timeout=10000")
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("""CREATE TABLE IF NOT EXISTS cameras (
                camera_id TEXT PRIMARY KEY, name TEXT NOT NULL, source_type TEXT NOT NULL,
                source TEXT NOT NULL, webcam_index INTEGER NOT NULL DEFAULT 0,
                enabled INTEGER NOT NULL DEFAULT 1, auto_reconnect INTEGER NOT NULL DEFAULT 1,
                inference_fps INTEGER NOT NULL DEFAULT 8, exclusion_zones TEXT NOT NULL DEFAULT '[]',
                telegram_enabled INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")

    def _resolve_persisted_source(self, source_type: str, source_reference: str, webcam_index: int) -> str:
        """Resolve a safe source reference only in memory when restoring a camera."""
        if source_type == "WEBCAM":
            return str(webcam_index)
        if source_type == "DROIDCAM":
            return normalize_droidcam_source(source_reference)
        if source_type == "IP_CAMERA" and source_reference.startswith("env:"):
            variable = source_reference[4:]
            if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,127}", variable):
                raise ValueError("Invalid environment reference (expected env:VARIABLE_NAME)")
            resolved = os.getenv(variable, "").strip()
            if not resolved:
                raise ValueError(f"Environment reference {variable} is not configured")
            parsed = urlsplit(resolved)
            allowed = {host.strip().lower() for host in os.getenv("FIREWATCH_RTSP_HOSTS", "").split(",") if host.strip()}
            if parsed.scheme not in ("rtsp", "rtsps") or not parsed.hostname or parsed.hostname.lower() not in allowed:
                raise ValueError("Referenced RTSP URL is invalid or its hostname is not allowlisted")
            return resolved
        if source_type == "IP_CAMERA":
            parsed = urlsplit(source_reference)
            if parsed.username is not None or parsed.password is not None:
                raise ValueError("Inline RTSP credentials are forbidden; use env:VARIABLE_NAME")
            allowed = {host.strip().lower() for host in os.getenv("FIREWATCH_RTSP_HOSTS", "").split(",") if host.strip()}
            if parsed.scheme not in ("rtsp", "rtsps") or not parsed.hostname:
                raise ValueError("IP camera source must be an RTSP or RTSPS URL")
            if parsed.hostname.lower() not in allowed:
                raise ValueError("RTSP host is not present in FIREWATCH_RTSP_HOSTS")
        return source_reference

    def _restore_camera_configs(self) -> None:
        """Restore persisted camera settings while leaving all capture workers stopped."""
        with closing(sqlite3.connect(self.event_db.db_path, timeout=10)) as conn, conn:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(cameras)")}
            if "telegram_enabled" not in columns:
                conn.execute("ALTER TABLE cameras ADD COLUMN telegram_enabled INTEGER NOT NULL DEFAULT 1")
            if "custom_inference_fps" not in columns:
                conn.execute("ALTER TABLE cameras ADD COLUMN custom_inference_fps INTEGER NOT NULL DEFAULT 0")
            rows = conn.execute("""SELECT camera_id,name,source_type,source,webcam_index,enabled,
                auto_reconnect,inference_fps,exclusion_zones,telegram_enabled,custom_inference_fps FROM cameras ORDER BY camera_id""").fetchall()
        by_id = {cfg.cam_id: cfg for cfg in self.camera_configs}
        for row in rows:
            camera_id, name, source_type, source_ref, device, enabled, reconnect, fps, zones_json, telegram_enabled, custom_fps = row
            try:
                if not re.fullmatch(r"CAM-\d{2,}", str(camera_id)):
                    raise ValueError("Invalid camera id; expected CAM- followed by at least two digits")
                zones = json.loads(zones_json or "[]")
                if not isinstance(zones, list):
                    raise ValueError("Exclusion zones must be a list")
                resolved = self._resolve_persisted_source(source_type, source_ref, int(device))
                cfg = by_id.get(camera_id)
                if cfg is None:
                    cfg = CameraConfig(cam_id=camera_id, name=name, source=resolved, source_reference=source_ref,
                                       source_type=source_type, webcam_index=int(device), enabled=bool(enabled),
                                       inference_fps=int(fps), exclusion_zones=[tuple(z) for z in zones],
                                       telegram_enabled=bool(telegram_enabled),
                                       custom_inference_fps=bool(custom_fps))
                    self.camera_configs.append(cfg)
                    by_id[camera_id] = cfg
                else:
                    cfg.name = name
                    cfg.source = resolved
                    cfg.source_reference = source_ref
                    cfg.source_type = source_type
                    cfg.webcam_index = int(device)
                    cfg.enabled = bool(enabled)
                    cfg.auto_reconnect = bool(reconnect)
                    cfg.inference_fps = max(1, min(60, int(fps)))
                    cfg.exclusion_zones = [tuple(z) for z in zones]
                    cfg.telegram_enabled = bool(telegram_enabled)
                    cfg.custom_inference_fps = bool(custom_fps)
            except Exception as exc:
                safe_error = mask_rtsp_credentials(str(exc))
                self.camera_restore_errors.append({"camera_id": str(camera_id), "error": safe_error})
                self.add_log(f"Camera configuration {camera_id} restore failed: {safe_error}")

    def _persist_camera_config(self, cfg: CameraConfig) -> bool:
        """Persist only the safe source reference, never a resolved credential URL."""
        source_ref = cfg.source_reference or cfg.source
        if cfg.source_type == "DROIDCAM":
            try:
                source_ref = normalize_droidcam_source(source_ref)
            except ValueError as exc:
                self.add_log(f"{cfg.cam_id} DroidCam configuration was not persisted: {exc}")
                return False
        if cfg.source_type == "IP_CAMERA":
            parsed = urlsplit(source_ref) if not source_ref.startswith("env:") else None
            if parsed and (parsed.username is not None or parsed.password is not None):
                self.add_log(f"{cfg.cam_id} settings were not persisted: authenticated RTSP sources require an environment reference.")
                return False
        try:
            with closing(sqlite3.connect(self.event_db.db_path, timeout=10)) as conn, conn:
                conn.execute("PRAGMA busy_timeout=10000")
                conn.execute("""INSERT INTO cameras(camera_id,name,source_type,source,webcam_index,enabled,
                    auto_reconnect,inference_fps,exclusion_zones,telegram_enabled,custom_inference_fps,updated_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)
                    ON CONFLICT(camera_id) DO UPDATE SET name=excluded.name,source_type=excluded.source_type,
                    source=excluded.source,webcam_index=excluded.webcam_index,enabled=excluded.enabled,
                    auto_reconnect=excluded.auto_reconnect,inference_fps=excluded.inference_fps,
                    exclusion_zones=excluded.exclusion_zones,telegram_enabled=excluded.telegram_enabled,
                    custom_inference_fps=excluded.custom_inference_fps,
                    updated_at=CURRENT_TIMESTAMP""",
                    (cfg.cam_id,cfg.name,cfg.source_type,source_ref,cfg.webcam_index,int(cfg.enabled),
                     int(cfg.auto_reconnect),cfg.inference_fps,json.dumps(cfg.exclusion_zones),
                     int(cfg.telegram_enabled),int(bool(getattr(cfg, "custom_inference_fps", False)))))
            return True
        except sqlite3.Error as exc:
            self.add_log(f"Camera configuration {cfg.cam_id} could not be persisted ({type(exc).__name__}).")
            return False

    def _persist_camera_configs_async(self, configs: List[CameraConfig]) -> None:
        """Persist start-state changes off the Streamlit request thread."""
        snapshots = [
            replace(cfg, exclusion_zones=list(cfg.exclusion_zones))
            for cfg in configs
        ]
        if not snapshots:
            return

        def persist_snapshots() -> None:
            for config_snapshot in snapshots:
                self._persist_camera_config(config_snapshot)

        threading.Thread(
            target=persist_snapshots,
            name="firewatch-camera-config-save",
            daemon=True,
        ).start()

    def add_log(self, message: str):
        """Ghi nhật ký hệ thống, tự động che mật khẩu RTSP nếu có."""
        ts = time.strftime("%H:%M:%S")
        safe_message = mask_rtsp_credentials(message)
        with self.log_lock:
            self.logs.appendleft(f"[{ts}] {safe_message}")

    def get_recent_logs(self, limit: int = 25) -> List[str]:
        with self.log_lock:
            return list(self.logs)[:limit]

    def switch_model(self, model_path: str) -> Dict[str, Any]:
        """Reload a shared YOLO model on a worker thread to keep the UI responsive."""
        target = str(Path(model_path).resolve())
        with self._model_switch_lock:
            if self._model_switch_status.get("state") == "loading":
                if self._model_switch_status.get("path") == target:
                    return dict(self._model_switch_status)
                return {**self._model_switch_status, "busy": True}
            current_path = self.detector.resolved_path or self.detector.requested_path
            current = str(Path(current_path).resolve()) if current_path else ""
            if target == current and self.detector.model_loaded:
                return {"state": "ready", "path": target, **self.detector.get_model_info()}
            self._model_switch_status = {"state": "loading", "path": target}

        def load_in_background() -> None:
            try:
                ok, message = self.detector.load_model(target)
                info = self.detector.get_model_info()
                if ok:
                    self.settings.model_path = target
                    self.settings.checkpoint_sha256 = info.get("checkpoint_sha256") or None
                    self.add_log(f"Switched model to {info['path']} on {info.get('device', 'CPU')}")
                    result = {"state": "ready", "path": target, "message": message, **info}
                else:
                    self.add_log(f"Model load failed for '{target}': {info.get('error')}")
                    result = {
                        "state": "error",
                        "path": target,
                        "active_path": info.get("path"),
                        "model_preserved": bool(info.get("loaded")),
                        "message": message or info.get("error", "Model load failed"),
                        **info,
                    }
            except Exception as exc:
                result = {"state": "error", "path": target, "message": str(exc)}
                self.add_log(f"Model load failed for '{target}': {type(exc).__name__}")
            with self._model_switch_lock:
                self._model_switch_status = result

        threading.Thread(target=load_in_background, name="firewatch-model-reload", daemon=True).start()
        return self.get_model_switch_status()

    def get_model_switch_status(self) -> Dict[str, Any]:
        with self._model_switch_lock:
            return dict(self._model_switch_status)

    def set_camera_floors(self, camera_ids, floor):
        floor = " ".join(floor.split())
        if len(floor) > 40 or not camera_ids:
            raise ValueError("Chọn camera và nhập tên tầng tối đa 40 ký tự.")
        with self._floor_lock:
            configs = {cfg.cam_id: cfg for cfg in self.camera_configs}
            if not set(camera_ids).issubset(configs):
                raise ValueError("Danh sách camera đã thay đổi. Vui lòng chọn lại.")
            with closing(sqlite3.connect(self.event_db.db_path)) as conn, conn:
                conn.executemany("INSERT OR REPLACE INTO camera_floors VALUES (?, ?)",
                                 [(cid, floor) for cid in camera_ids])
            for cid in camera_ids:
                with self.workers[cid].lock:
                    configs[cid].floor = floor

    def set_camera_enabled(self, cam_id: str, enabled: bool):
        """Bật hoặc tắt quyền kích hoạt của một camera độc lập."""
        if cam_id in self.workers:
            w = self.workers[cam_id]
            w.config.enabled = bool(enabled)
            if not enabled and w.running:
                w.stop()
            self._persist_camera_config(w.config)
            self.add_log(f"Đã chuyển trạng thái kích hoạt {cam_id} -> {'BẬT' if enabled else 'TẮT'}.")

    def set_camera_telegram_enabled(self, cam_id: str, enabled: bool) -> None:
        """Set the per-camera notification policy without changing detection."""
        if cam_id not in self.workers:
            raise ValueError(f"Unknown camera id: {cam_id}")
        config = self.workers[cam_id].config
        config.telegram_enabled = bool(enabled)
        self._persist_camera_config(config)

    def update_camera_inference_fps(self, cam_id: str, inference_fps: int) -> None:
        """Persist the per-camera inference scheduling cap."""
        if cam_id not in self.workers:
            raise ValueError(f"Unknown camera id: {cam_id}")
        fps = int(inference_fps)
        if not 1 <= fps <= 60:
            raise ValueError("inference_fps must be between 1 and 60")
        worker = self.workers[cam_id]
        worker.config.inference_fps = fps
        worker.config.custom_inference_fps = True
        self._custom_fps_cameras.add(cam_id)
        self._persist_camera_config(worker.config)

    def start_camera(self, cam_id: str):
        if cam_id in self.workers:
            worker = self.workers[cam_id]
            worker.config.enabled = True
            worker.start()
            self._persist_camera_configs_async([worker.config])

    def pause_camera(self, cam_id: str):
        if cam_id in self.workers:
            self.workers[cam_id].pause()

    def stop_camera(self, cam_id: str):
        if cam_id in self.workers:
            self.two_level.silence(cam_id)
            self.workers[cam_id].stop()

    def reconnect_camera(self, cam_id: str):
        if cam_id in self.workers:
            self.alert_manager.reset_alarm_acknowledgment(cam_id)
            self.workers[cam_id].reconnect()

    def test_camera_connection(self, cam_id: str) -> Tuple[bool, str, np.ndarray]:
        """Kiểm tra kết nối thực tế và trả về ảnh xem trước cho một camera."""
        if cam_id not in self.workers:
            empty = create_status_placeholder_rgb(cam_id, "ERROR", "Camera ID không hợp lệ")
            return False, "Camera ID không hợp lệ", empty
        return self.workers[cam_id].test_connection()

    def start_all(self, only_enabled: bool = False):
        """Khởi chạy đồng loạt các camera (hoặc chỉ các camera đang được bật enabled)."""
        for w in self.workers.values():
            if not only_enabled or w.config.enabled:
                w.config.enabled = True
                w.start()

    def pause_all(self):
        """Tạm dừng đồng loạt các camera đang chạy."""
        for w in self.workers.values():
            if w.running and not w.paused:
                w.pause()

    def stop_all(self):
        """Ngắt kết nối toàn bộ 9 camera và tắt còi báo động."""
        self.two_level.silence()
        self.voice.silence()
        self.alert_manager.silence_current()
        for w in self.workers.values():
            w.running = False
            w.stop_event.set()
            w.infer_event.set()
        for w in self.workers.values():
            w.stop()
        self.two_level.silence()
        self.alert_manager.silence_current()

    def reconnect_all(self):
        """Kết nối lại tất cả các camera đang được bật (enabled)."""
        for w in self.workers.values():
            if w.config.enabled or w.status in ("CONNECTED", "RECONNECTING", "ERROR"):
                w.reconnect()

    def update_camera_source(
        self,
        cam_id: str,
        new_name: str,
        new_source: str,
        source_type: Optional[str] = None,
        webcam_index: int = 0,
        enabled: Optional[bool] = None,
        auto_reconnect: Optional[bool] = None,
        auto_restart: bool = False,
        source_reference: Optional[str] = None,
    ):
        """Lưu cấu hình mới cho một camera (che mật khẩu RTSP trong log)."""
        if cam_id not in self.workers:
            return
        w = self.workers[cam_id]
        was_running = w.running
        w.stop()

        w.config.name = new_name.strip() or cam_id
        if source_type in ("VIDEO_TEST", "WEBCAM", "DROIDCAM", "IP_CAMERA"):
            w.config.source_type = source_type
        else:
            w.config.source_type = infer_source_type(new_source)

        safe_reference = str(source_reference if source_reference is not None else new_source).strip()
        if w.config.source_type == "WEBCAM":
            w.config.webcam_index = int(webcam_index)
            w.config.source = str(webcam_index)
            w.config.source_reference = str(webcam_index)
        else:
            w.config.source = self._resolve_persisted_source(w.config.source_type, safe_reference, int(webcam_index))
            w.config.source_reference = safe_reference

        if enabled is not None:
            w.config.enabled = bool(enabled)
        if auto_reconnect is not None:
            w.config.auto_reconnect = bool(auto_reconnect)

        with w.lock:
            w._set_placeholder("DISCONNECTED", f"Đã lưu cấu hình: {w.config.masked_source}")
        self.add_log(
            f"Đã lưu cấu hình {cam_id} [{w.config.source_type}]: '{w.config.name}' -> '{w.config.masked_source}'"
        )
        self._persist_camera_config(w.config)
        if auto_restart:
            w.start()
        else:
            with w.lock:
                w.status = "DISCONNECTED"
                w.lifecycle_state = "STOPPED"
                w.error_detail = (
                    f"Đã gán nguồn: {w.config.masked_source}. Nhấn Bắt đầu giám sát để khởi động."
                    if w.config.source_type != "UNASSIGNED" and bool(str(w.config.source).strip())
                    else "Chưa gán nguồn camera. Hãy chọn Camera đang hoạt động hoặc gắn File Video để test."
                )
                w._set_placeholder("DISCONNECTED", w.error_detail)

    def apply_operating_mode_preset(
        self,
        mode: str,
        primary_source: str = "",
        webcam_index: int = 0,
        auto_connect: bool = True,
    ):
        """Chuyển đổi nhanh chế độ hoạt động (`VIDEO_TEST`, `WEBCAM`, `IP_CAMERA`, `MULTI_CAMERA`)."""
        self.settings.operating_mode = mode
        if mode == "VIDEO_TEST":
            src = primary_source.strip() or "videovietnam/VN_POS_01.mp4"
            self.update_camera_source(
                "CAM-01",
                "CAM 01 - Video Kiểm Thử",
                src,
                source_type="VIDEO_TEST",
                enabled=True,
                auto_restart=auto_connect,
            )
        elif mode == "WEBCAM":
            self.update_camera_source(
                "CAM-01",
                f"CAM 01 - Webcam Máy Tính #{webcam_index}",
                str(webcam_index),
                source_type="WEBCAM",
                webcam_index=webcam_index,
                enabled=True,
                auto_restart=auto_connect,
            )
        elif mode == "IP_CAMERA":
            if primary_source.strip():
                self.update_camera_source(
                    "CAM-01",
                    "CAM 01 - Camera Giám Sát IP/RTSP",
                    primary_source.strip(),
                    source_type="IP_CAMERA",
                    enabled=True,
                    auto_restart=auto_connect,
                )
        self.add_log(f"Đã chuyển chế độ hoạt động hệ thống sang: {mode}")

    def set_active_camera_selection(self, selected_cam_ids: List[str], auto_start: bool = True):
        """Áp dụng danh sách camera được chọn (Dynamic Camera Selection: 1, 2, 4, 6, 9 hoặc custom).

        Quy tắc quản lý nghiêm ngặt:
        1. Camera không được chọn: dừng worker, giải phóng VideoCapture, không tốn GPU/CPU.
        2. Camera được thêm: khởi tạo và chạy worker.
        3. Camera giữ nguyên: tiếp tục chạy bình thường, KHÔNG reset tracker hay verifier.
        """
        target_ids = set(selected_cam_ids)
        newly_started: List[CameraStreamWorker] = []
        to_stop = []
        for cfg in self.camera_configs:
            cid = cfg.cam_id
            w = self.workers[cid]
            if cid in target_ids:
                cfg.enabled = True
                w.config.enabled = True
                # Chỉ khởi chạy khi camera đã có nguồn hợp lệ và không ở trạng thái ERROR
                has_source = (w.config.source_type != "UNASSIGNED") and (
                    w.config.source_type == "WEBCAM" or bool(str(w.config.source).strip())
                )
                if auto_start and has_source and not w.running and w.status != "ERROR":
                    w.start()
                    newly_started.append(w)
            else:
                cfg.enabled = False
                w.config.enabled = False
                if w.running:
                    to_stop.append(w)
            self._persist_camera_config(cfg)

        for w in to_stop:
            w.running = False
            w.stop_event.set()
            w.infer_event.set()
        for w in to_stop:
            w.stop()

        # Khởi chạy bất đồng bộ hoàn toàn không block luồng Streamlit (0ms delay)
        self.add_log(f"Đã cập nhật danh sách camera giám sát: {sorted(list(target_ids))}")

    def _initialize_runtime_preferences_table(self) -> None:
        with closing(sqlite3.connect(self.event_db.db_path, timeout=10)) as conn, conn:
            conn.execute("PRAGMA busy_timeout=10000")
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS runtime_preferences (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )

    def _persist_runtime_preference(self, key: str, value: str) -> None:
        try:
            with closing(sqlite3.connect(self.event_db.db_path, timeout=10)) as conn, conn:
                conn.execute("PRAGMA busy_timeout=10000")
                conn.execute(
                    "INSERT INTO runtime_preferences (key, value) VALUES (?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (key, value),
                )
        except Exception:
            pass

    def _restore_runtime_preferences(self) -> None:
        try:
            with closing(sqlite3.connect(self.event_db.db_path, timeout=10)) as conn:
                row = conn.execute(
                    "SELECT value FROM runtime_preferences WHERE key='performance_profile'"
                ).fetchone()
            if row and row[0]:
                self.apply_performance_preset(str(row[0]), persist=False)
        except Exception:
            pass

    def _apply_preview_visibility(self, union_visible):
        focused = focused_camera_id(self.workers, union_visible)
        grid = len(active_preview_ids(self.workers, union_visible)) >= 2
        for cid, worker in self.workers.items():
            with worker.lock:
                worker.is_displayed = cid in union_visible
                worker.focused_preview = cid == focused
                worker.grid_preview = grid and worker.is_displayed

    def set_displayed_cameras(
        self,
        visible_cam_ids: Any,
        client_id: str = "default",
        ttl_sec: float = 30.0,
    ) -> set[str]:
        """Track per-client visible cameras, prune expired sessions, and apply the union atomically."""
        now = time.monotonic()
        cid_key = str(client_id or "default")
        req_set = {str(cid) for cid in (visible_cam_ids or [])}
        with self._display_clients_lock:
            self._display_clients[cid_key] = (req_set, now)
            expired = [k for k, (_, ts) in self._display_clients.items() if (now - ts) > max(0.05, float(ttl_sec))]
            for k in expired:
                del self._display_clients[k]
            union_visible: set[str] = set()
            for cams, _ in self._display_clients.values():
                union_visible.update(cams)
            self._apply_preview_visibility(union_visible)
        return union_visible

    def prune_expired_display_clients(self, ttl_sec: float = 30.0) -> set[str]:
        """Passively prune expired display clients even when no new heartbeats arrive."""
        now = time.monotonic()
        with self._display_clients_lock:
            if not self._display_clients:
                return set()
            expired = [k for k, (_, ts) in self._display_clients.items() if (now - ts) > max(0.05, float(ttl_sec))]
            if not expired:
                union_visible: set[str] = set()
                for cams, _ in self._display_clients.values():
                    union_visible.update(cams)
                return union_visible
            for k in expired:
                del self._display_clients[k]
            union_visible = set()
            for cams, _ in self._display_clients.values():
                union_visible.update(cams)
            self._apply_preview_visibility(union_visible)
        return union_visible

    def clear_display_client(self, client_id: str) -> set[str]:
        """Remove a disconnected display client and recompute visible camera union atomically."""
        cid_key = str(client_id or "default")
        with self._display_clients_lock:
            self._display_clients.pop(cid_key, None)
            union_visible: set[str] = set()
            for cams, _ in self._display_clients.values():
                union_visible.update(cams)
            self._apply_preview_visibility(union_visible)
        return union_visible

    def apply_performance_preset(self, preset: str, *, persist: bool = True):
        """Áp dụng chế độ hiệu năng theo backend/device thực tế, đồng bộ worker FPS & ORT threads."""
        mode = str(preset).strip() or "CPU_BALANCED"
        info = self.detector.get_model_info() if hasattr(self.detector, "get_model_info") else {}
        backend = str(info.get("backend") or self.settings.inference_backend or "ultralytics_pt")
        device = str(info.get("device_id") or info.get("device") or self.settings.device or "cpu")
        has_cuda = bool(info.get("has_cuda", False))
        raw_fixed = (
            self.detector.get_fixed_input_size()
            if hasattr(self.detector, "get_fixed_input_size")
            else None
        )
        fixed_size = (
            int(raw_fixed)
            if not isinstance(raw_fixed, bool) and isinstance(raw_fixed, (int, np.integer)) and int(raw_fixed) > 0
            else None
        )
        legacy_overrides = {
            "Low Resource": {
                "profile_name": "CPU_ECO",
                "requested_profile": "Low Resource",
                "effective_profile": "CPU_ECO",
                "effective_backend": backend,
                "effective_device": device,
                "imgsz": 320,
                "high_res_video_test_demo": True,
                "capture_width": 380,
                "display_width": 640,
                "frame_skip": 3,
                "target_fps_per_cam": 15,
                "jpeg_quality": 78,
                "ui_refresh_sec": 0.5,
                "display_fps_cap": 5.0,
                "onnx_intra_op_threads": 4,
                "warnings": [],
            },
            "Balanced": {
                "profile_name": "CPU_BALANCED",
                "requested_profile": "Balanced",
                "effective_profile": "CPU_BALANCED",
                "effective_backend": backend,
                "effective_device": device,
                "imgsz": 416,
                "high_res_video_test_demo": True,
                "capture_width": 480,
                "display_width": 960,
                "frame_skip": 2,
                "target_fps_per_cam": 24,
                "jpeg_quality": 85,
                "ui_refresh_sec": 0.2,
                "display_fps_cap": 8.0,
                "onnx_intra_op_threads": 6,
                "warnings": [],
            },
            "High Performance": {
                "profile_name": "GPU_HIGH_ACCURACY" if has_cuda and "onnx" not in backend.lower() else "CPU_MAX_THROUGHPUT",
                "requested_profile": "High Performance",
                "effective_profile": "GPU_HIGH_ACCURACY" if has_cuda and "onnx" not in backend.lower() else "CPU_MAX_THROUGHPUT",
                "effective_backend": backend,
                "effective_device": device,
                "imgsz": 640,
                "high_res_video_test_demo": True,
                "capture_width": 640,
                "display_width": 1280,
                "frame_skip": 1,
                "target_fps_per_cam": 30,
                "jpeg_quality": 90,
                "ui_refresh_sec": 0.1,
                "display_fps_cap": 10.0,
                "onnx_intra_op_threads": 8,
                "warnings": [],
            },
        }
        if mode in legacy_overrides:
            profile = dict(legacy_overrides[mode])
            if fixed_size is not None:
                profile["imgsz"] = fixed_size
        else:
            try:
                profile = resolve_effective_profile(
                    mode,
                    backend=backend,
                    device=device,
                    has_cuda=has_cuda,
                    fixed_input_size=fixed_size,
                )
            except ValueError:
                profile = resolve_effective_profile(
                    "CPU_BALANCED",
                    backend=backend,
                    device=device,
                    has_cuda=has_cuda,
                    fixed_input_size=fixed_size,
                )
        resolved_name = str(profile["effective_profile"])
        self.settings.imgsz = int(profile["imgsz"])
        self.settings.high_res_video_test_demo = bool(profile.get("high_res_video_test_demo", False))
        self.settings.capture_width = int(profile["capture_width"])
        self.settings.display_width = int(profile["display_width"])
        self.settings.frame_skip = int(profile["frame_skip"])
        self.settings.target_fps_per_cam = int(profile["target_fps_per_cam"])
        self.settings.jpeg_quality = int(profile["jpeg_quality"])
        self.settings.ui_refresh_sec = float(profile["ui_refresh_sec"])
        self.settings.display_fps_cap = float(profile.get("display_fps_cap", 8.0))
        if "onnx_intra_op_threads" in profile:
            self.settings.onnx_intra_op_threads = int(profile["onnx_intra_op_threads"])
            if hasattr(self.detector, "reconfigure_onnx_threads"):
                self.detector.reconfigure_onnx_threads(self.settings.onnx_intra_op_threads)
        for cid, worker in self.workers.items():
            if not getattr(worker.config, "custom_inference_fps", False) and cid not in self._custom_fps_cameras:
                worker.config.inference_fps = int(self.settings.target_fps_per_cam)
        self.performance_preset = mode
        self.requested_profile = str(profile.get("requested_profile", mode))
        self.effective_profile = resolved_name
        self.effective_profile_details = dict(profile)
        if persist:
            self._persist_runtime_preference("performance_profile", mode)
        self.add_log(
            f"Đã áp dụng chế độ hiệu năng '{self.requested_profile}' -> {resolved_name} "
            f"(backend={backend}, device={device}, imgsz={self.settings.imgsz}, "
            f"skip={self.settings.frame_skip}, target_fps={self.settings.target_fps_per_cam})"
        )

    def add_camera(
        self,
        name: str,
        source: str,
        source_type: Optional[str] = None,
        webcam_index: int = 0,
        enabled: bool = True,
        auto_reconnect: bool = True,
        exclusion_zones: Optional[List[Tuple[float, float, float, float]]] = None,
        auto_start: bool = False,
        inference_fps: int = 24,
        camera_id: Optional[str] = None,
        source_reference: Optional[str] = None,
        telegram_enabled: bool = True,
    ) -> str:
        """Thêm một camera mới vào hệ thống và khởi tạo CameraStreamWorker độc lập."""
        if camera_id is not None:
            if not re.fullmatch(r"CAM-\d{2,}", str(camera_id)):
                raise ValueError("camera_id must match CAM- followed by at least two digits")
            if camera_id in self.workers:
                raise ValueError(f"Camera id already exists: {camera_id}")
            cam_id = str(camera_id)
        else:
            next_num = 1
            while f"CAM-{next_num:02d}" in self.workers:
                next_num += 1
            cam_id = f"CAM-{next_num:02d}"
        s_type = source_type if source_type in ("VIDEO_TEST", "WEBCAM", "DROIDCAM", "IP_CAMERA") else infer_source_type(source)
        safe_reference = str(source_reference if source_reference is not None else source).strip()
        src_str = str(webcam_index) if s_type == "WEBCAM" else self._resolve_persisted_source(s_type, safe_reference, webcam_index)

        cfg = CameraConfig(
            cam_id=cam_id,
            name=name.strip() or cam_id,
            source=src_str,
            source_reference=str(webcam_index) if s_type == "WEBCAM" else safe_reference,
            telegram_enabled=bool(telegram_enabled),
            source_type=s_type,
            webcam_index=int(webcam_index) if s_type == "WEBCAM" else 0,
            enabled=bool(enabled),
            inference_fps=max(1, min(60, int(inference_fps))),
            loop_video=True,
            auto_reconnect=bool(auto_reconnect),
            exclusion_zones=list(exclusion_zones) if exclusion_zones else [],
        )
        self.camera_configs.append(cfg)
        worker = CameraStreamWorker(
            config=cfg,
            detector=self.detector,
            event_db=self.event_db,
            settings=self.settings,
            log_callback=self.add_log,
            telegram_alerts=self.telegram_alerts,
            notification_manager=self.notification_manager,
            inference_admission=self._inference_admission,
        )
        self.workers[cam_id] = worker
        self._persist_camera_config(cfg)
        self.add_log(f"Đã thêm camera mới {cam_id} ({cfg.name}) -> {cfg.masked_source}")
        if auto_start and cfg.enabled:
            worker.start()
        return cam_id

    def remove_camera(self, cam_id: str) -> bool:
        """Xóa cấu hình một camera theo xác nhận của người vận hành (giữ tối thiểu 1 camera)."""
        if cam_id not in self.workers or len(self.camera_configs) <= 1:
            return False
        w = self.workers.pop(cam_id)
        if w.running:
            w.stop()
        self.camera_configs = [c for c in self.camera_configs if c.cam_id != cam_id]
        with closing(sqlite3.connect(self.event_db.db_path, timeout=10)) as conn, conn:
            conn.execute("DELETE FROM cameras WHERE camera_id=?", (cam_id,))
            conn.execute("DELETE FROM camera_floors WHERE camera_id=?", (cam_id,))
        if cam_id in self.default_camera_ids:
            self.default_camera_ids = [c for c in self.default_camera_ids if c != cam_id]
            if not self.default_camera_ids and self.camera_configs:
                self.default_camera_ids = [self.camera_configs[0].cam_id]
        self.add_log(f"Đã xóa cấu hình camera {cam_id}.")
        return True

    def start_monitoring(self, selected_cam_ids: List[str]) -> Dict[str, Any]:
        """Bắt đầu giám sát thủ công (MANUAL START): chỉ khởi chạy các camera đã được gán nguồn hợp lệ trong danh sách chọn."""
        self.alert_manager.reset_alarm_acknowledgment()
        target_ids = [cid for cid in selected_cam_ids if cid in self.workers]
        assigned_ids: List[str] = []
        unassigned_ids: List[str] = []
        for cid in target_ids:
            w = self.workers[cid]
            has_src = w.config.source_type != "UNASSIGNED" and (
                w.config.source_type == "WEBCAM" or bool(str(w.config.source).strip())
            )
            if not has_src:
                unassigned_ids.append(cid)
                continue
            assigned_ids.append(cid)
            # Nếu camera trước đó bị ERROR, cho phép thử kết nối lại khi người dùng chủ động nhấn Bắt đầu giám sát
            if w.status == "ERROR" and not w.running:
                w.status = "DISCONNECTED"
                w.lifecycle_state = "STOPPED"
        # Connecting a chosen camera must not stop already-running cameras that
        # are hidden by the current dashboard layout or another browser session.
        for cid in assigned_ids:
            worker = self.workers[cid]
            worker.config.enabled = True
            if worker.status == "ERROR" and not worker.running:
                worker.status = "DISCONNECTED"
                worker.lifecycle_state = "STOPPED"
            worker.start()
        self._persist_camera_configs_async(
            [self.workers[cid].config for cid in assigned_ids]
        )
        snaps = self.get_selected_snapshots(target_ids)
        return {
            "requested": target_ids,
            "assigned": assigned_ids,
            "unassigned": unassigned_ids,
            "connected": [s["cam_id"] for s in snaps if s["is_connected"]],
            "failed": [s["cam_id"] for s in snaps if s["status"] == "ERROR"],
        }

    def detect_available_cameras(self, max_check: int = 4) -> Dict[str, Any]:
        """Tự động dò quét các camera phần cứng đang hoạt động trên máy tính và các luồng RTSP/Video đã gán."""
        sys_cams = list_system_cameras(max_check=max_check)
        active_hw = [c for c in sys_cams if c.get("active")]
        assigned_cams: List[Dict[str, Any]] = []
        for cfg in self.camera_configs:
            has_src = cfg.source_type != "UNASSIGNED" and (
                cfg.source_type == "WEBCAM" or bool(str(cfg.source).strip())
            )
            if has_src:
                assigned_cams.append(
                    {
                        "cam_id": cfg.cam_id,
                        "name": cfg.name,
                        "source_type": cfg.source_type,
                        "masked_source": cfg.masked_source,
                    }
                )
        return {
            "active_hardware": active_hw,
            "all_hardware": sys_cams,
            "assigned_cameras": assigned_cams,
            "assigned_camera_ids": [c["cam_id"] for c in assigned_cams],
        }

    def assign_active_hardware_cameras(
        self, webcam_indices: List[int], auto_start: bool = False
    ) -> List[str]:
        """Gán danh sách các thiết bị Webcam đang hoạt động được người dùng chọn vào các ô CAM-01, CAM-02..."""
        assigned_ids: List[str] = []
        for i, w_idx in enumerate(webcam_indices):
            if i >= len(self.camera_configs):
                break
            cid = self.camera_configs[i].cam_id
            cname = self.camera_configs[i].name
            self.update_camera_source(
                cam_id=cid,
                new_name=cname,
                new_source=str(int(w_idx)),
                source_type="WEBCAM",
                webcam_index=int(w_idx),
                enabled=True,
                auto_restart=auto_start,
            )
            assigned_ids.append(cid)
        return assigned_ids

    def assign_test_video_to_camera(
        self,
        cam_id: str,
        video_path: str,
        custom_name: Optional[str] = None,
        auto_start: bool = False,
    ) -> Tuple[bool, str]:
        """Gắn một file video vào một ô camera cụ thể để chạy kiểm thử (Test Cam bằng File)."""
        if cam_id not in self.workers:
            return False, f"Không tìm thấy ô camera {cam_id}"
        raw_p = str(video_path or "").strip()
        if not raw_p:
            return False, "Chưa chọn file video kiểm thử"
        p = Path(raw_p)
        if not p.is_absolute():
            p = PROJECT_ROOT / raw_p
        if not p.exists() or not p.is_file():
            return False, f"Không tìm thấy file video: {raw_p}"

        cap = cv2.VideoCapture(str(p))
        if not cap or not cap.isOpened():
            if cap:
                cap.release()
            return False, f"Không thể đọc định dạng file video: {p.name}"
        ret, frame = cap.read()
        cap.release()
        if not ret or frame is None:
            return False, f"File video '{p.name}' không có khung hình hợp lệ"

        w = self.workers[cam_id]
        target_name = custom_name.strip() if custom_name and custom_name.strip() else w.config.name
        self.update_camera_source(
            cam_id=cam_id,
            new_name=target_name,
            new_source=str(raw_p),
            source_type="VIDEO_TEST",
            enabled=True,
            auto_restart=auto_start,
        )
        return True, f"Đã gắn file video '{p.name}' vào {cam_id} ({target_name})"

    def detach_camera_source(self, cam_id: str) -> bool:
        """Gỡ nguồn video/camera khỏi một ô camera, đưa về trạng thái trống ban đầu (UNASSIGNED)."""
        if cam_id not in self.workers:
            return False
        w = self.workers[cam_id]
        w.stop()
        with w.lock:
            w.config.source = ""
            w.config.source_reference = ""
            w.config.source_type = "UNASSIGNED"
            w.status = "DISCONNECTED"
            w.lifecycle_state = "STOPPED"
            w.error_detail = "Chưa gán nguồn camera. Hãy chọn Camera đang hoạt động hoặc gắn File Video để test."
            w._set_placeholder("DISCONNECTED", w.error_detail)
        with closing(sqlite3.connect(self.event_db.db_path, timeout=10)) as conn, conn:
            conn.execute("DELETE FROM cameras WHERE camera_id=?", (cam_id,))
        self.add_log(f"Đã gỡ nguồn khỏi {cam_id} (Trạng thái: Chưa gán nguồn).")
        return True

    def clear_all_video_sources(self):
        """Gỡ toàn bộ các nguồn file video mẫu khỏi tất cả 9 camera để không tự động phát video."""
        for cid, w in self.workers.items():
            if w.config.source_type in ("VIDEO_TEST", "UNASSIGNED"):
                self.detach_camera_source(cid)

    def stop_monitoring(self):
        """Dừng giám sát toàn bộ camera, giải phóng VideoCapture, đóng RTSP và đưa tất cả về STOPPED."""
        self.stop_all()
        self.alert_manager.reset_alarm_acknowledgment()
        self.add_log("Đã dừng giám sát toàn bộ camera (Tất cả trở về trạng thái STOPPED).")

    def close(self) -> None:
        """Release camera workers and background delivery resources."""
        try:
            self.stop_all()
        finally:
            close_detector = getattr(self.detector, "close", None)
            if callable(close_detector):
                close_detector()
            self.incidents.close()
            self.two_level.close()
            self.voice.close()
            self.telegram_alerts.close(timeout=10.0)
            self.notification_manager.close()

    def acknowledge_event(
        self,
        event_id: int,
        action_taken: str = "Đã xác nhận cháy thật",
        note: str = "",
        is_dismiss: bool = False,
        clear_all_pending: bool = False,
    ) -> bool:
        """Resolve the selected incident without silencing unrelated incidents."""
        if is_dismiss:
            ok = self.event_db.dismiss_event(event_id, note=note or "Đã bỏ qua (Báo động giả)")
            if clear_all_pending and hasattr(self.event_db, "acknowledge_all_pending"):
                self.event_db.acknowledge_all_pending(
                    action_taken="Báo động giả (Đã bỏ qua)",
                    note=note or "Đã bỏ qua (Báo động giả)",
                )
        else:
            ok = self.event_db.confirm_event(event_id, action_taken=action_taken, note=note)
            if clear_all_pending and hasattr(self.event_db, "acknowledge_all_pending"):
                self.event_db.acknowledge_all_pending(
                    action_taken=action_taken,
                    note=note or "Xác nhận từ Trung tâm cảnh báo",
                )

        if ok:
            self.add_log(f"Đã {'bỏ qua' if is_dismiss else 'xác nhận'} sự cố của sự kiện #{event_id}.")
        return ok

    def get_active_worker_count(self) -> int:
        """Trả về số lượng worker camera đang thực sự chạy luồng nền."""
        return sum(1 for w in self.workers.values() if w.running and w.thread is not None and w.thread.is_alive())

    def update_camera_roi(self, cam_id: str, exclusion_zones: List[Tuple[float, float, float, float]]):
        """Cập nhật vùng loại trừ ROI chuẩn hóa (x1, y1, x2, y2) trong [0, 1] cho một camera."""
        if cam_id not in self.workers:
            return
        clean_zones: List[Tuple[float, float, float, float]] = []
        for z in exclusion_zones:
            if len(z) == 4:
                x1, y1, x2, y2 = [max(0.0, min(1.0, float(v))) for v in z]
                if x2 > x1 and y2 > y1:
                    clean_zones.append((round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3)))
        w = self.workers[cam_id]
        with w.lock:
            w.config.exclusion_zones = list(clean_zones)
            w.verifier.exclusion_zones = list(clean_zones)
        self.add_log(f"Đã cập nhật {len(clean_zones)} vùng loại trừ ROI cho {cam_id}.")
        self._persist_camera_config(w.config)

    def set_default_cameras(self, cam_ids: List[str]):
        """Thiết lập danh sách camera mặc định khi khởi động trung tâm chỉ huy."""
        valid = [cid for cid in cam_ids if cid in self.workers]
        if valid:
            self.default_camera_ids = valid
            self.add_log(f"Đã đặt camera mặc định: {valid}")

    def get_uptime_str(self) -> str:
        """Trả về chuỗi thời gian hoạt động của hệ thống định dạng HH:MM:SS."""
        elapsed = max(0, int(time.time() - self.start_time))
        hrs, rem = divmod(elapsed, 3600)
        mins, secs = divmod(rem, 60)
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"

    def get_selected_snapshots(self, selected_cam_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Lấy trạng thái chỉ của các camera đang được chọn."""
        self.prune_expired_display_clients()
        if selected_cam_ids is None:
            return [w.get_snapshot() for w in self.workers.values() if w.config.enabled]
        s_set = set(selected_cam_ids)
        return [self.workers[cfg.cam_id].get_snapshot() for cfg in self.camera_configs if cfg.cam_id in s_set]

    def get_all_snapshots(self) -> List[Dict[str, Any]]:
        """Lấy trạng thái thời gian thực của cả 9 camera theo đúng thứ tự CAM-01..CAM-09."""
        self.prune_expired_display_clients()
        return [self.workers[cfg.cam_id].get_snapshot() for cfg in self.camera_configs]

    def get_system_metrics(self, snapshots: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Tổng hợp chỉ số vận hành thực tế của toàn hệ thống 9 camera."""
        snaps = snapshots if snapshots is not None else self.get_all_snapshots()
        connected_cams = [s for s in snaps if s["status"] == "CONNECTED"]
        reconnecting_cams = [s for s in snaps if s["status"] == "RECONNECTING"]
        error_cams = [s for s in snaps if s["status"] == "ERROR"]
        disconnected_cams = [s for s in snaps if s["status"] in ("DISCONNECTED", "ERROR", "RECONNECTING")]

        live_cams = [s for s in connected_cams if s["source_type"] != "VIDEO_TEST"]
        fire_cams = [s for s in live_cams if s["alert_level"] == "FIRE"]
        suspect_cams = [s for s in live_cams if s["alert_level"] == "SUSPECT"]

        total_cap_fps = sum(s["capture_fps"] for s in connected_cams)
        avg_cap_fps = (total_cap_fps / len(connected_cams)) if connected_cams else 0.0
        avg_inf_fps = (
            sum(s["inference_fps"] for s in connected_cams) / len(connected_cams)
            if connected_cams
            else 0.0
        )

        real_cam_count = sum(
            1 for s in connected_cams if s["source_type"] in ("WEBCAM", "DROIDCAM", "IP_CAMERA")
        )
        test_vid_count = sum(
            1 for s in connected_cams if s["source_type"] == "VIDEO_TEST"
        )

        if fire_cams:
            overall_level = "FIRE"
        elif suspect_cams:
            overall_level = "SUSPECT"
        elif error_cams or reconnecting_cams:
            overall_level = "CONN_ERROR"
        elif len(connected_cams) == 0:
            overall_level = "STANDBY"
        elif any(s.get("alert_level") == "UNKNOWN" for s in connected_cams):
            overall_level = "UNKNOWN"
        else:
            overall_level = "SAFE"

        return {
            "operating_mode": self.settings.operating_mode,
            "operating_point_version": self.settings.operating_point_version,
            "operating_point_status": self.settings.operating_point_status,
            "inference_backend": getattr(self.detector, "backend", self.settings.inference_backend),
            "device": getattr(self.detector, "device", self.settings.device),
            "checkpoint_sha256": getattr(self.detector, "checkpoint_sha256", ""),
            "model_architecture": getattr(self.detector, "architecture", self.settings.model_architecture),
            "operating_point": {
                "confidence_threshold": self.settings.conf_threshold,
                "nms_iou_threshold": self.settings.iou_threshold,
                "window_n": self.settings.window_size_n,
                "confirm_k": self.settings.confirm_frames_k,
                "feature_threshold": self.settings.feature_threshold,
                "cooldown_sec": self.settings.alert_cooldown_sec,
                "event_gap_sec": self.settings.event_gap_sec,
                "status": self.settings.operating_point_status,
                "version": self.settings.operating_point_version,
            },
            "total_cameras": len(snaps),
            "online_count": len(connected_cams),
            "connected_count": len(connected_cams),
            "reconnecting_count": len(reconnecting_cams),
            "error_count": len(error_cams),
            "disconnected_count": len(disconnected_cams),
            "real_cam_count": real_cam_count,
            "test_vid_count": test_vid_count,
            "fire_cam_count": len(fire_cams),
            "suspect_cam_count": len(suspect_cams),
            "total_fps": round(total_cap_fps, 1),
            "avg_fps": round(avg_cap_fps, 1),
            "avg_infer_fps": round(avg_inf_fps, 1),
            "overall_level": overall_level,
            "fire_cameras": [s["cam_id"] for s in fire_cams],
            "suspect_cameras": [s["cam_id"] for s in suspect_cams],
            "error_cameras": [s["cam_id"] for s in error_cams + reconnecting_cams],
        }
