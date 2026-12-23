"""Cấu hình trung tâm cho ứng dụng Web Dashboard Phát hiện & Cảnh báo Cháy 9 Camera."""
import ipaddress
import os
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Any, Optional
from urllib.parse import urlsplit

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional runtime dependency
    def load_dotenv(*_args: Any, **_kwargs: Any) -> bool:
        return False

PROJECT_ROOT = Path(os.path.abspath(__file__)).parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)

_orig_path_resolve = Path.resolve


def _safe_path_resolve(self: Path, strict: bool = False) -> Path:
    try:
        return _orig_path_resolve(self, strict=strict)
    except PermissionError:
        return Path(os.path.abspath(os.fspath(self)))


Path.resolve = _safe_path_resolve  # type: ignore[method-assign]

# Danh sách các chế độ vận hành của hệ thống
OPERATING_MODES: Dict[str, str] = {
    "MULTI_CAMERA": "Nhiều Camera (Lưới 3×3 - Giám sát đồng thời)",
    "VIDEO_TEST": "Video Kiểm Thử (VIDEO_TEST)",
    "WEBCAM": "Camera Máy Tính (WEBCAM)",
    "IP_CAMERA": "Camera Giám Sát IP/RTSP (IP_CAMERA)",
}

# Các loại nguồn đầu vào cho từng camera
SOURCE_TYPES: List[str] = ["VIDEO_TEST", "WEBCAM", "DROIDCAM", "IP_CAMERA"]

# Danh sách các đường dẫn model đã huấn luyện của dự án (ưu tiên best.pt)
CANDIDATE_MODEL_PATHS: List[str] = [
    str(PROJECT_ROOT / "best.pt"),
    str(PROJECT_ROOT / "runs" / "detect" / "runs" / "benchmarks" / "yolo11n_seed123" / "weights" / "best.pt"),
    str(PROJECT_ROOT / "runs" / "detect" / "runs" / "benchmarks" / "yolo11n_seed456" / "weights" / "best.pt"),
    str(PROJECT_ROOT / "runs" / "detect" / "runs" / "benchmarks" / "yolov8n_seed123" / "weights" / "best.pt"),
    str(PROJECT_ROOT / "runs" / "detect" / "runs" / "benchmarks" / "yolov8n_seed42" / "weights" / "best.pt"),
    str(PROJECT_ROOT / "runs" / "detect" / "runs" / "benchmarks" / "yolov8n_seed456" / "weights" / "best.pt"),
    str(PROJECT_ROOT / "FireSmokeLabeler" / "model" / "best.pt"),
    str(PROJECT_ROOT / "models" / "fire_smoke_v2.pt"),
]


def get_available_model_choices(active_path: Optional[str] = None) -> Dict[str, str]:
    """Trả về mô hình gốc và các checkpoint đã được đánh giá, giữ lại model đang chạy."""
    benchmark_root = PROJECT_ROOT / "runs" / "detect" / "runs" / "benchmarks"
    presets = [
        ("best.pt (Mô hình gốc)", PROJECT_ROOT / "best.pt"),
        ("YOLO11s D-Fire · mới train · cần kiểm thử",
         PROJECT_ROOT / "artifacts" / "imported_training" / "dfire_20261222_025042" / "weights" / "best.pt"),
        (
            "yolov8n_seed123 (Khuyến nghị · mAP cao nhất)",
            benchmark_root / "yolov8n_seed123" / "weights" / "best.pt",
        ),
        (
            "yolov8n_seed42 (Tham chiếu vận hành · nhanh)",
            benchmark_root / "yolov8n_seed42" / "weights" / "best.pt",
        ),
    ]
    choices: Dict[str, str] = {
        label: str(path) for label, path in presets if path.is_file()
    }

    # Keep a valid non-preset active checkpoint selectable so opening this page
    # never silently switches the detector to the first preset.
    if active_path:
        active = Path(active_path)
        if not active.is_absolute():
            active = PROJECT_ROOT / active
        active = active.resolve()
        if active.is_file() and all(Path(p).resolve() != active for p in choices.values()):
            choices[f"Đang dùng · {active.parent.parent.name}"] = str(active)

    if not choices:
        choices["best.pt (Mô hình gốc)"] = str(PROJECT_ROOT / "best.pt")
    return choices

# Chuẩn hóa tên lớp theo dataset thực tế của dự án (0: smoke, 1: fire)
EXPECTED_CLASSES: Dict[int, str] = {
    0: "SMOKE",
    1: "FIRE",
}

# Màu sắc BGR (cho OpenCV) và HEX (cho giao diện Streamlit)
CLASS_COLORS_BGR: Dict[str, Tuple[int, int, int]] = {
    "FIRE": (36, 36, 239),    # Đỏ tươi nổi bật (#EF2424)
    "SMOKE": (11, 158, 245),  # Cam vàng cảnh báo khói (#F59E0B)
}

CLASS_COLORS_HEX: Dict[str, str] = {
    "FIRE": "#EF4444",
    "SMOKE": "#F59E0B",
}

# Tài khoản đăng nhập (lấy từ biến môi trường nếu có, không hardcode thông tin nhạy cảm thực tế)
DEFAULT_USERS: Dict[str, Dict[str, str]] = {
    "admin": {
        "password": os.environ.get("FIRE_ADMIN_PASSWORD", "admin123"),
        "role": "ADMIN",
        "name": "Quản Trị Viên PCCC",
    },
    "user": {
        "password": os.environ.get("FIRE_USER_PASSWORD", "user123"),
        "role": "USER",
        "name": "Cán Bộ Trực Giám Sát",
    },
}


def mask_rtsp_credentials(source: str) -> str:
    """Ẩn toàn bộ thông tin xác thực trong URL để không lộ tài khoản trong giao diện hoặc log.

    Ví dụ:
      'rtsp://admin:MySecret123@192.168.1.50:554/Streaming/Channels/101'
      -> 'rtsp://***@192.168.1.50:554/Streaming/Channels/101'
    """
    if not source:
        return ""
    s = str(source).strip()
    return re.sub(
        r"((?:rtsp|rtsps|http|https|rtmp)://)[^/@\s]+@",
        r"\1***@",
        s,
        flags=re.IGNORECASE,
    )


def infer_source_type(source: str) -> str:
    """Tự động suy luận loại nguồn đầu vào từ chuỗi cấu hình."""
    s = str(source).strip()
    if s.isdigit():
        return "WEBCAM"
    if s.lower().startswith(("rtsp://", "rtsps://", "http://", "https://", "rtmp://")):
        return "IP_CAMERA"
    return "VIDEO_TEST"


def normalize_droidcam_source(source: str, port: int = 4747) -> str:
    """Build or validate the local DroidCam HTTP video endpoint.

    DroidCam's Wi-Fi stream is exposed at ``http://<phone-ip>:<port>/video``.
    Restrict this source type to a private IPv4 address and the video path so
    that a camera configuration cannot be used to open arbitrary public URLs.
    """
    value = str(source or "").strip()
    if not value:
        raise ValueError("Nhập địa chỉ IP Wi-Fi đang hiển thị trong DroidCam.")

    host = value
    selected_port = port
    if "://" in value:
        try:
            parsed = urlsplit(value)
            parsed_port = parsed.port
        except ValueError as exc:
            raise ValueError("Địa chỉ DroidCam không hợp lệ.") from exc
        if (
            parsed.scheme.lower() != "http"
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in ("", "/", "/video")
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("DroidCam cần dùng địa chỉ HTTP /video, không kèm thông tin đăng nhập.")
        host = parsed.hostname or ""
        selected_port = parsed_port if parsed_port is not None else port

    try:
        address = ipaddress.ip_address(host)
    except ValueError as exc:
        raise ValueError("IP DroidCam phải là địa chỉ IPv4 trong mạng nội bộ, ví dụ 192.168.1.50.") from exc
    if (
        not isinstance(address, ipaddress.IPv4Address)
        or not address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
    ):
        raise ValueError("Chỉ chấp nhận IP IPv4 nội bộ của điện thoại DroidCam.")
    try:
        selected_port = int(selected_port)
    except (TypeError, ValueError) as exc:
        raise ValueError("Cổng DroidCam phải là số từ 1024 đến 65535.") from exc
    if not 1024 <= selected_port <= 65535:
        raise ValueError("Cổng DroidCam phải nằm trong khoảng 1024 đến 65535.")
    return f"http://{address.compressed}:{selected_port}/video"


@dataclass
class CameraConfig:
    """Cấu hình cho từng luồng camera trong lưới 3x3 (9 camera)."""
    cam_id: str
    name: str
    source: str
    source_type: str = "VIDEO_TEST"  # "VIDEO_TEST" | "WEBCAM" | "DROIDCAM" | "IP_CAMERA"
    webcam_index: int = 0
    enabled: bool = True
    inference_fps: int = 24
    loop_video: bool = True
    auto_reconnect: bool = True
    max_reconnect_attempts: int = 5
    reconnect_interval_sec: float = 2.5
    exclusion_zones: List[Tuple[float, float, float, float]] = field(default_factory=list)
    source_reference: str = ""
    telegram_enabled: bool = True
    custom_inference_fps: bool = False
    floor: str = ""

    @property
    def zone_name(self) -> str:
        return f"{self.floor} · {self.name}" if self.floor else self.name

    @property
    def masked_source(self) -> str:
        """Trả về chuỗi nguồn đã ẩn mật khẩu RTSP (an toàn để hiển thị và ghi log)."""
        if not str(self.source).strip() or self.source_type == "UNASSIGNED":
            return "Chưa gán nguồn"
        if self.source_type == "WEBCAM" or str(self.source).strip().isdigit():
            return f"Webcam #{self.webcam_index}"
        return mask_rtsp_credentials(self.source)


def get_available_test_videos() -> Dict[str, str]:
    """Liệt kê danh sách các file video kiểm thử có sẵn trên ổ đĩa để người dùng chủ động chọn khi test cam."""
    videos: Dict[str, str] = {}
    for rel in get_available_random_test_videos():
        videos[f"🎲 [Random] {Path(rel).name} ({rel})"] = rel

    vn_dir = PROJECT_ROOT / "videovietnam"
    if vn_dir.exists():
        for p in sorted(vn_dir.glob("*.mp4")):
            rel = f"videovietnam/{p.name}"
            videos[f"🇻🇳 {p.name} ({rel})"] = rel

    pos_dir = PROJECT_ROOT / "VN_POS_21"
    if pos_dir.exists():
        for p in sorted(pos_dir.glob("*.mp4")):
            rel = f"VN_POS_21/{p.name}"
            videos[f"🔥 {p.name} ({rel})"] = rel

    neg_dir = PROJECT_ROOT / "VN_NEG_05"
    if neg_dir.exists():
        for p in sorted(neg_dir.glob("*.mp4")):
            rel = f"VN_NEG_05/{p.name}"
            videos[f"🛡️ {p.name} ({rel})"] = rel

    ds_neg_dir = PROJECT_ROOT / "datasets" / "negative_videos"
    if ds_neg_dir.exists():
        for p in sorted(ds_neg_dir.glob("*.mp4")):
            rel = f"datasets/negative_videos/{p.name}"
            videos[f"🛡️ {p.name} ({rel})"] = rel

    raw_neg_dir = PROJECT_ROOT / "negative_videos"
    if raw_neg_dir.exists():
        for p in sorted(raw_neg_dir.glob("*.mp4")):
            rel = f"negative_videos/{p.name}"
            prefix = "🔥" if "POS" in p.name.upper() else "🛡️"
            videos[f"{prefix} {p.name} ({rel})"] = rel

    fsl_dir = PROJECT_ROOT / "FireSmokeLabeler" / "videos"
    if fsl_dir.exists():
        for p in sorted(fsl_dir.iterdir()):
            if p.suffix.lower() in (".avi", ".mp4", ".mov", ".mkv"):
                rel = f"FireSmokeLabeler/videos/{p.name}"
                videos[f"🎞️ {p.name} ({rel})"] = rel

    uploads_dir = PROJECT_ROOT / "uploads"
    if uploads_dir.exists():
        for p in sorted(uploads_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if p.suffix.lower() in (".mp4", ".avi", ".mov", ".mkv"):
                rel = f"uploads/{p.name}"
                videos[f"📤 [Đã tải lên] {p.name}"] = rel

    return videos


def get_available_random_test_videos() -> List[str]:
    """Liệt kê video trong thư mục random để nút test chọn ngẫu nhiên."""
    random_dir = PROJECT_ROOT / "random"
    if not random_dir.is_dir():
        return []

    supported_extensions = {".mp4", ".avi", ".mov", ".mkv"}
    return [
        f"random/{path.name}"
        for path in sorted(random_dir.iterdir(), key=lambda item: item.name.casefold())
        if path.is_file() and path.suffix.lower() in supported_extensions
    ]


def get_default_9_cameras(auto_assign_videos: bool = True) -> List[CameraConfig]:
    """Khởi tạo cấu hình mặc định cho 9 camera (3x3).
    - Khi `auto_assign_videos=False` (dùng trên giao diện Web Dashboard): KHÔNG tự động gắn sẵn file video vào camera,
      mọi camera khởi tạo ở trạng thái trống (`source=""`, `source_type="UNASSIGNED"`) để người dùng tự chọn camera đang hoạt động
      hoặc chủ động gắn file video qua tính năng Test Cam bằng File.
    """
    candidate_videos = [
        ("CAM-01", "Khu Vực Sảnh Chính", "videovietnam/VN_POS_01.mp4"),
        ("CAM-02", "Xưởng Sản Xuất", "videovietnam/VN_POS_02.mp4"),
        ("CAM-03", "Kho Vật Liệu", "videovietnam/VN_POS_03.mp4"),
        ("CAM-04", "Hành Lang Tầng 2", "videovietnam/VN_POS_04.mp4"),
        ("CAM-05", "Trạm Biến Áp", "videovietnam/VN_POS_05.mp4"),
        ("CAM-06", "Khu Vực Nhà Xe", "videovietnam/VN_POS_06.mp4"),
        ("CAM-07", "Cổng Chính", "videovietnam/VN_POS_07.mp4"),
        ("CAM-08", "Sân Thượng", "videovietnam/VN_POS_08.mp4"),
        ("CAM-09", "Hành Lang Kỹ Thuật", "videovietnam/VN_NEG_01.mp4"),
    ]

    fallback_videos = [
        "FireSmokeLabeler/videos/testpos01.817.avi",
        "FireSmokeLabeler/videos/posVideo1.868.avi",
        "FireSmokeLabeler/videos/posVideo2.871.avi",
        "FireSmokeLabeler/videos/posVideo3.872.avi",
        "FireSmokeLabeler/videos/posVideo4.873.avi",
        "FireSmokeLabeler/videos/posVideo5.874.avi",
        "FireSmokeLabeler/videos/posVideo6.875.avi",
        "FireSmokeLabeler/videos/posVideo7.876.avi",
        "FireSmokeLabeler/videos/posVideo8.877.avi",
    ]

    configs: List[CameraConfig] = []
    for idx, (cid, cname, rel_path) in enumerate(candidate_videos):
        if not auto_assign_videos:
            src = ""
            s_type = "UNASSIGNED"
        else:
            full_p = PROJECT_ROOT / rel_path
            if full_p.exists():
                src = rel_path
            else:
                fb_rel = fallback_videos[idx % len(fallback_videos)]
                fb_full = PROJECT_ROOT / fb_rel
                src = fb_rel if fb_full.exists() else "0"
            s_type = infer_source_type(src)
        configs.append(
            CameraConfig(
                cam_id=cid,
                name=cname,
                source=src,
                source_type=s_type,
                webcam_index=int(src) if src.isdigit() else 0,
                enabled=(idx < 4),
                loop_video=True,
                auto_reconnect=True,
            )
        )
    return configs


@dataclass
class ByteTrackSettings:
    """Cấu hình tham số cho thuật toán theo dõi ByteTrack chính thức."""
    track_high_thresh: float = 0.35
    track_low_thresh: float = 0.10
    new_track_thresh: float = 0.35
    track_buffer: int = 15
    match_thresh: float = 0.8
    fuse_score: bool = False



@dataclass(frozen=True)
class VoiceSettings:
    """Station lifetime only. Setting a flag never arms audio at startup."""
    enabled: bool = False
    approved: bool = False
    auto_operational_playback: bool = False
    allow_manager: bool = False
    queue_capacity: int = 32
    playback_timeout_seconds: int = 60
    debounce_ms: int = 250
    cooldown_seconds: int = 5
    repeat_interval_seconds: int = 30

    def __post_init__(self):
        for flag in (self.enabled, self.approved, self.auto_operational_playback, self.allow_manager):
            if type(flag) is not bool:
                raise ValueError("Cấu hình bật/tắt không hợp lệ.")
        for value, low, high in ((self.queue_capacity, 1, 64), (self.playback_timeout_seconds, 20, 90),
                                 (self.debounce_ms, 0, 500), (self.cooldown_seconds, 1, 30),
                                 (self.repeat_interval_seconds, 10, 300)):
            if type(value) is not int or not low <= value <= high:
                raise ValueError("Tham số âm thanh ngoài giới hạn.")
        if self.auto_operational_playback and not (self.enabled and self.approved):
            raise ValueError("Cần bật loa và duyệt toàn bộ mẫu trước khi phát tự động.")


@dataclass
class SystemSettings:
    """Tham số vận hành và tối ưu hóa phần cứng toàn hệ thống (Đồng bộ với Operating Point chuẩn hóa)."""
    operating_mode: str = "MULTI_CAMERA"  # "MULTI_CAMERA" | "VIDEO_TEST" | "WEBCAM" | "IP_CAMERA"
    model_path: str = "best.pt"
    conf_threshold: float = 0.35
    iou_threshold: float = 0.45
    imgsz: int = 416
    high_res_video_test_demo: bool = True
    capture_width: int = 480
    target_fps_per_cam: int = 24
    display_width: int = 960
    display_fps_cap: float = 8.0
    jpeg_quality: int = 85
    ui_refresh_sec: float = 0.2
    frame_skip: int = 2
    onnx_intra_op_threads: Optional[int] = None
    onnx_inter_op_threads: int = 1
    gpu_batch_size: int = 4
    gpu_batch_wait_ms: float = 2.0
    timestamp_aware_temporal: bool = False
    window_duration_sec: float = 2.5
    window_size_n: int = 8
    confirm_frames_k: int = 2
    suspect_frames_k: int = 1
    alert_cooldown_sec: float = 5.0
    feature_threshold: float = 0.02
    event_gap_sec: float = 2.0
    model_architecture: str = ""
    inference_backend: str = "ultralytics_pt"
    device: str = "auto"
    checkpoint_sha256: Optional[str] = None
    class_mapping: Optional[Dict[int, str]] = None
    operating_point_version: str = "runtime-default-v1"
    operating_point_status: str = "PROVISIONAL"
    mute_audio: bool = False
    voice_evacuation: VoiceSettings = field(default_factory=VoiceSettings)
    bytetrack: ByteTrackSettings = field(default_factory=ByteTrackSettings)
    per_class_settings: Optional[Dict[str, Dict[str, Any]]] = None


PERFORMANCE_PROFILES: Dict[str, Dict[str, Any]] = {
    "CPU_ECO": {
        "imgsz": 416,
        "capture_width": 480,
        "display_width": 640,
        "display_fps_cap": 5.0,
        "frame_skip": 3,
        "target_fps_per_cam": 8,
        "jpeg_quality": 65,
        "ui_refresh_sec": 0.4,
        "onnx_intra_op_threads": 4,
    },
    "CPU_BALANCED": {
        "imgsz": 416,
        "capture_width": 480,
        "display_width": 800,
        "display_fps_cap": 8.0,
        "frame_skip": 2,
        "target_fps_per_cam": 12,
        "jpeg_quality": 75,
        "ui_refresh_sec": 0.25,
        "onnx_intra_op_threads": 6,
    },
    "CPU_MAX_THROUGHPUT": {
        "imgsz": 416,
        "capture_width": 480,
        "display_width": 800,
        "display_fps_cap": 8.0,
        "frame_skip": 1,
        "target_fps_per_cam": 30,
        "jpeg_quality": 70,
        "ui_refresh_sec": 0.25,
        "onnx_intra_op_threads": 8,
    },
    "GPU_REALTIME": {
        "imgsz": 416,
        "capture_width": 640,
        "display_width": 960,
        "display_fps_cap": 10.0,
        "frame_skip": 1,
        "target_fps_per_cam": 30,
        "jpeg_quality": 80,
        "ui_refresh_sec": 0.2,
        "onnx_intra_op_threads": 8,
    },
    "GPU_HIGH_ACCURACY": {
        "imgsz": 640,
        "capture_width": 640,
        "display_width": 960,
        "display_fps_cap": 10.0,
        "frame_skip": 1,
        "target_fps_per_cam": 24,
        "jpeg_quality": 85,
        "ui_refresh_sec": 0.2,
        "onnx_intra_op_threads": 8,
    },
}

LEGACY_PROFILE_ALIASES: Dict[str, str] = {
    "Low Resource": "CPU_ECO",
    "Balanced": "CPU_BALANCED",
    "High Performance": "GPU_REALTIME",
}


def resolve_effective_profile(
    profile_name: str,
    *,
    backend: str = "pytorch",
    device: str = "cpu",
    has_cuda: bool = False,
    fixed_input_size: Optional[int] = None,
) -> Dict[str, Any]:
    """Resolve and validate a backend/device-aware performance profile with separated requested vs effective fields."""
    requested = str(profile_name or "").strip() or "CPU_BALANCED"
    canonical = LEGACY_PROFILE_ALIASES.get(requested, requested)
    if canonical not in PERFORMANCE_PROFILES:
        raise ValueError(f"Unsupported performance profile: {profile_name}")

    backend_norm = str(backend or "pytorch").strip().lower()
    device_norm = str(device or "cpu").strip().lower()
    is_onnx_cpu = "onnx" in backend_norm
    is_cuda_active = (not is_onnx_cpu) and bool(has_cuda) and ("cuda" in device_norm or "gpu" in device_norm)

    warnings: List[str] = []
    effective = canonical
    if canonical.startswith("GPU_") and not is_cuda_active:
        effective = "CPU_MAX_THROUGHPUT"
        warnings.append(
            f"Requested profile '{requested}' requires active CUDA GPU; downgraded effective profile to '{effective}' "
            f"(backend={backend_norm}, device={device_norm})."
        )
    elif requested == "High Performance" and not is_cuda_active:
        effective = "CPU_MAX_THROUGHPUT"
        warnings.append(
            f"Legacy alias 'High Performance' mapped to '{effective}' because CUDA is inactive."
        )

    cfg = dict(PERFORMANCE_PROFILES[effective])
    cfg["profile_name"] = effective
    cfg["requested_profile"] = requested
    cfg["effective_profile"] = effective
    cfg["backend"] = backend_norm
    cfg["effective_backend"] = "onnx-cpu" if is_onnx_cpu else "pytorch"
    cfg["effective_device"] = "cpu" if is_onnx_cpu or not is_cuda_active else device
    cfg["high_res_video_test_demo"] = False
    if fixed_input_size is not None and not isinstance(fixed_input_size, bool) and int(fixed_input_size) > 0:
        if int(cfg["imgsz"]) != int(fixed_input_size):
            warnings.append(
                f"Backend requires fixed input size {int(fixed_input_size)}; overriding profile imgsz={cfg['imgsz']}."
            )
        cfg["imgsz"] = int(fixed_input_size)
        cfg["imgsz_locked"] = True
    else:
        cfg["imgsz_locked"] = False
    cfg["warnings"] = warnings
    return cfg

