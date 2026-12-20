"""Module tích hợp mô hình YOLO phát hiện Lửa (FIRE) và Khói (SMOKE) cho hệ thống đa luồng.

Đáp ứng nghiêm ngặt yêu cầu Mục 4 & Tối ưu hóa tốc độ thời gian thực:
- Ưu tiên sử dụng `best.pt` đã huấn luyện trong dự án.
- Không tự ý sử dụng model pretrained COCO (`yolov8n.pt`) để giả lập kết quả phát hiện cháy thật.
- Kiểm tra chính xác tên lớp (`0: smoke` -> `SMOKE`, `1: fire` -> `FIRE`).
- Tự động kích hoạt GPU CUDA + FP16 nếu có GPU NVIDIA, hoặc tối ưu luồng CPU.
- Hỗ trợ cơ chế suy luận không chặn (`non_blocking`) giúp luồng đọc video luôn mượt (20-30 FPS)
  ngay cả khi chạy đồng thời nhiều camera.
"""
import logging
import os
import time
import threading
import re
from collections import Counter, OrderedDict, deque
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, List, Dict, Tuple, Optional, Any

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from src.config import CANDIDATE_MODEL_PATHS, CLASS_COLORS_BGR, PROJECT_ROOT
from src.runtime_config import sha256_file
from src.temporal_verifier import DetectionBox

if TYPE_CHECKING:
    from src.onnx_cpu_model import OnnxCpuModel


def _fp16_options() -> dict[str, object]:
    """Use the precision key supported by the installed Ultralytics release."""
    try:
        from ultralytics.utils import DEFAULT_CFG_DICT
    except ImportError:
        return {"half": True}
    return {"quantize": 16} if "quantize" in DEFAULT_CFG_DICT else {"half": True}


class InferenceStatus(str, Enum):
    """Outcome of one shared-detector request."""

    PENDING = "PENDING"
    IN_FLIGHT = "IN_FLIGHT"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    SUPERSEDED = "SUPERSEDED"
    FAILED = "FAILED"
    TIMED_OUT = "TIMED_OUT"
    BUSY = "BUSY"
    UNAVAILABLE = "UNAVAILABLE"
    INVALID_INPUT = "INVALID_INPUT"


@dataclass(frozen=True)
class DetectionResult:
    """Explicit model-call outcome; an empty detection list is still completed."""

    status: InferenceStatus
    detections: Optional[List[DetectionBox]]
    inference_ms: float
    lock_wait_ms: float = 0.0
    frame_id: Optional[int] = None
    model_generation: Optional[int] = None
    batch_size: Optional[int] = None


LOGGER = logging.getLogger(__name__)


@dataclass(eq=False)
class _BatchPacket:
    cam_id: str
    frame_id: int
    frame: np.ndarray
    conf_threshold: float
    imgsz: int
    enqueued_at: float
    deadline: float
    generation: int
    queue_entered_at: float
    status: InferenceStatus = InferenceStatus.PENDING
    result: Optional[DetectionResult] = None

    @property
    def group(self) -> Tuple[int, float, int]:
        return self.imgsz, self.conf_threshold, self.generation


class GpuMicroBatchScheduler:
    """Serve the oldest camera first, with at most one queued frame per camera."""

    def __init__(
        self,
        detector: "SharedFireSmokeDetector",
        max_batch_size: int = 4,
        max_wait_ms: float = 2.0,
        *,
        queue_capacity: int = 9,
        request_timeout: float = 5.0,
    ):
        self.detector = detector
        self.max_batch_size = max(1, int(max_batch_size))
        self.max_wait_sec = max(0.0, float(max_wait_ms)) / 1000.0
        self.queue_capacity = max(1, int(queue_capacity))
        self.request_timeout = max(0.001, float(request_timeout))
        self._cond = threading.Condition()
        self._pending: OrderedDict[str, _BatchPacket] = OrderedDict()
        self._active: List[_BatchPacket] = []
        self._outcomes: Counter[str] = Counter()
        self._batch_sizes: Counter[int] = Counter()
        self._last_queue_wait_ms: Optional[float] = None
        self._stopping = False
        self._worker_restarts = 0
        self._thread = self._start_worker()

    def _start_worker(self) -> threading.Thread:
        thread = threading.Thread(target=self._worker_loop, name="fw-gpu-microbatch", daemon=True)
        thread.start()
        return thread

    def _finish(self, packet: _BatchPacket, result: DetectionResult) -> None:
        if packet.result is None:
            packet.status = result.status
            packet.result = result
            self._outcomes[result.status.value] += 1

    def _terminate(self, packet: _BatchPacket, status: InferenceStatus) -> None:
        if self._pending.get(packet.cam_id) is packet:
            del self._pending[packet.cam_id]
        self._finish(packet, DetectionResult(
            status, None, 0.0, (time.perf_counter() - packet.enqueued_at) * 1000.0,
            packet.frame_id, packet.generation,
        ))

    def _cancel(self, camera: Optional[str]) -> None:
        for packet in [*self._pending.values(), *self._active]:
            if camera is None or packet.cam_id == camera:
                self._terminate(packet, InferenceStatus.CANCELLED)
        self._cond.notify_all()

    def cancel_camera(self, camera: str) -> None:
        """Release waiters for a disconnected camera and discard eventual results."""
        with self._cond:
            self._cancel(camera)

    def cancel_all(self) -> None:
        """Invalidate requests while retaining the worker for the next generation."""
        with self._cond:
            self._cancel(None)

    def stop(self, timeout: float = 2.0) -> bool:
        """Cancel all requests and wait a bounded time for the native call to return."""
        with self._cond:
            self._stopping = True
            self._cancel(None)
            thread = self._thread
        if thread is not threading.current_thread():
            thread.join(timeout=max(0.0, timeout))
        if thread.is_alive():
            LOGGER.error("gpu_batch_shutdown_timeout")
            return False
        return True

    def snapshot(self) -> Dict[str, Any]:
        """Read queue, outcome and watchdog metrics without acquiring the model lock."""
        with self._cond:
            now = time.perf_counter()
            return {
                "queue_depth": len(self._pending),
                "queue_capacity": self.queue_capacity,
                "in_flight": len(self._active),
                "worker_alive": self._thread.is_alive(),
                "stalled": any(p.deadline <= now for p in self._active),
                "worker_restarts": self._worker_restarts,
                "outcomes": dict(self._outcomes),
                "batch_sizes": dict(self._batch_sizes),
                "last_queue_wait_ms": self._last_queue_wait_ms,
            }

    def submit(
        self,
        *,
        cam_id: str,
        frame_id: int,
        frame: np.ndarray,
        conf_threshold: float,
        imgsz: int,
        non_blocking: bool = False,
        generation: int = 0,
        cancel_event: Optional[threading.Event] = None,
    ) -> DetectionResult:
        """Wait for a terminal outcome, with a deadline covering queue and inference."""
        now = time.perf_counter()
        packet = _BatchPacket(cam_id, frame_id, frame, conf_threshold, imgsz, now,
                              now + self.request_timeout, generation, now)
        with self._cond:
            if self._stopping or (cancel_event is not None and cancel_event.is_set()):
                self._terminate(packet, InferenceStatus.CANCELLED)
                return packet.result
            if getattr(self.detector, "_model_reloading", False) or (
                generation != getattr(self.detector, "model_generation", generation)
            ):
                self._terminate(packet, InferenceStatus.CANCELLED)
                return packet.result
            if not self._thread.is_alive():
                self._worker_restarts += 1
                LOGGER.warning("gpu_batch_worker_restart count=%s", self._worker_restarts)
                self._thread = self._start_worker()
            prior = self._pending.get(cam_id)
            if prior is not None:
                packet.queue_entered_at = prior.queue_entered_at
                self._finish(prior, DetectionResult(
                    InferenceStatus.SUPERSEDED, None, 0.0, frame_id=prior.frame_id,
                    model_generation=prior.generation,
                ))
            elif len(self._pending) >= self.queue_capacity:
                self._terminate(packet, InferenceStatus.BUSY)
                return packet.result
            # OrderedDict assignment retains the camera's place when its frame changes.
            self._pending[cam_id] = packet
            self._cond.notify_all()
            if not self._cond.wait_for(lambda: packet.result is not None, timeout=max(0, packet.deadline - time.perf_counter())):
                self._terminate(packet, InferenceStatus.TIMED_OUT)
                self._cond.notify_all()
                LOGGER.warning("gpu_batch_request_timeout camera=%s frame=%s", cam_id, frame_id)
            return packet.result

    def _next_batch(self) -> List[_BatchPacket]:
        with self._cond:
            while not self._stopping:
                now = time.perf_counter()
                for packet in list(self._pending.values()):
                    if packet.deadline <= now:
                        self._terminate(packet, InferenceStatus.TIMED_OUT)
                        self._cond.notify_all()
                if not self._pending:
                    self._cond.wait()
                    continue
                head = next(iter(self._pending.values()))
                batch = [p for p in self._pending.values() if p.group == head.group][:self.max_batch_size]
                remaining = min(head.queue_entered_at + self.max_wait_sec, *(p.deadline for p in batch)) - now
                if len(batch) < self.max_batch_size and remaining > 0:
                    self._cond.wait(timeout=remaining)
                    continue
                for packet in batch:
                    del self._pending[packet.cam_id]
                    packet.status = InferenceStatus.IN_FLIGHT
                self._active = batch
                return batch
            return []

    def _worker_loop(self) -> None:
        try:
            while batch := self._next_batch():
                self._run_batch(batch)
        finally:
            with self._cond:
                for packet in [*self._pending.values(), *self._active]:
                    self._terminate(packet, InferenceStatus.FAILED)
                self._active = []
                self._cond.notify_all()

    def _run_batch(self, batch: List[_BatchPacket]) -> None:
        started = time.perf_counter()
        head = batch[0]
        try:
            scheduled = getattr(self.detector, "_detect_scheduled_batch", None)
            if scheduled is not None:
                results = scheduled(batch)
            else:
                results = self.detector.detect_batch_result(
                    [p.frame for p in batch], conf_threshold=head.conf_threshold, imgsz=head.imgsz,
                )
            if len(results) != len(batch) or any(not isinstance(r, DetectionResult) for r in results):
                raise ValueError("invalid batch result count or result type")
        except Exception:
            LOGGER.exception("gpu_batch_inference_failed batch_size=%s", len(batch))
            results = [DetectionResult(InferenceStatus.FAILED, None, 0.0)] * len(batch)
        with self._cond:
            finished = time.perf_counter()
            actual_size = max((res.batch_size or 0 for res in results), default=0)
            if actual_size:
                self._batch_sizes[actual_size] += 1
            # Result cardinality was validated above, including error outcomes.
            for packet, result in zip(batch, results):
                if packet.result is not None:
                    continue
                if finished >= packet.deadline:
                    self._terminate(packet, InferenceStatus.TIMED_OUT)
                    continue
                if packet.generation != getattr(self.detector, "model_generation", packet.generation):
                    self._terminate(packet, InferenceStatus.CANCELLED)
                    continue
                wait_ms = (started - packet.enqueued_at) * 1000.0 + result.lock_wait_ms
                self._last_queue_wait_ms = wait_ms
                self._finish(packet, DetectionResult(
                    result.status, result.detections, result.inference_ms, wait_ms,
                    packet.frame_id, packet.generation, result.batch_size,
                ))
            self._active = []
            self._cond.notify_all()


class SharedFireSmokeDetector:
    """Bộ phát hiện Lửa & Khói dùng chung an toàn đa luồng cho tối đa 9 camera."""

    def __init__(
        self,
        model_path: str = "best.pt",
        conf_threshold: float = 0.35,
        imgsz: int = 416,
        iou_threshold: Optional[float] = None,
        backend: str = "ultralytics_pt",
        device: str = "auto",
        expected_sha256: Optional[str] = None,
        expected_class_mapping: Optional[Dict[int, str]] = None,
        architecture: str = "",
        onnx_intra_op_threads: Optional[int] = None,
        onnx_inter_op_threads: int = 1,
        gpu_batch_size: int = 4,
        gpu_batch_wait_ms: float = 2.0,
    ):
        self.requested_path = model_path
        self.resolved_path: str = ""
        self.conf_threshold = float(conf_threshold)
        self.imgsz = int(imgsz)
        self.iou_threshold = None if iou_threshold is None else float(iou_threshold)
        if backend != "ultralytics_pt":
            raise ValueError("Unsupported inference backend '%s'; supported: ultralytics_pt" % backend)
        if device not in ("auto", "cpu", "cuda") and not re.fullmatch(r"cuda:\d+", str(device)):
            raise ValueError("Device must be auto, cpu, cuda, or cuda:N")
        if self.iou_threshold is not None and not 0.0 <= self.iou_threshold <= 1.0:
            raise ValueError("NMS IoU threshold must be between 0 and 1")
        if expected_sha256 is not None and not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
            raise ValueError("Expected checkpoint SHA-256 must contain 64 hexadecimal characters")
        self.backend = backend
        self.requested_device = device
        self.expected_sha256 = expected_sha256.lower() if expected_sha256 else None
        self.expected_class_mapping = (
            {int(key): str(value).upper() for key, value in expected_class_mapping.items()}
            if expected_class_mapping is not None else None
        )
        self.architecture = architecture
        self.checkpoint_sha256: str = ""
        self.precision_fallback_reason: str = ""

        # An explicit device request fails closed. Only "auto" selects the
        # available device; no CUDA request silently falls back to CPU.
        self.has_cuda: bool = bool(torch.cuda.is_available())
        if device == "auto":
            self.device = "cuda:0" if self.has_cuda else "cpu"
        elif device == "cpu":
            self.device = "cpu"
        else:
            requested_cuda = "cuda:0" if device == "cuda" else device
            if not self.has_cuda:
                raise RuntimeError("CUDA device '%s' was requested but CUDA is unavailable" % requested_cuda)
            cuda_index = int(requested_cuda.split(":", 1)[1])
            if cuda_index >= torch.cuda.device_count():
                raise RuntimeError("CUDA device '%s' does not exist" % requested_cuda)
            self.device = requested_cuda
        self.use_half: bool = self.device.startswith("cuda")
        if self.device.startswith("cuda"):
            try:
                gpu_name = torch.cuda.get_device_name(int(self.device.split(":", 1)[1]))
                self.device_label = f"GPU: {gpu_name} (FP16)"
                torch.backends.cudnn.benchmark = True
            except Exception:
                self.device_label = "GPU CUDA (FP16)"
        else:
            cpu_threads = max(2, min(8, (os.cpu_count() or 4) // 2))
            try:
                torch.set_num_threads(cpu_threads)
            except Exception:
                pass
            self.device_label = f"CPU ({cpu_threads} threads)"

        self._native_runtime = (self.device, self.device_label, self.use_half)
        self._uses_onnx_cpu = False
        self.model: Optional["YOLO | OnnxCpuModel"] = None
        self.model_loaded: bool = False
        self.error_message: str = ""
        self.class_map: Dict[int, str] = {}  # {0: 'SMOKE', 1: 'FIRE'}
        self.infer_lock = threading.Lock()
        self._inference_condition = threading.Condition()
        self._inference_waiters = deque()
        self.last_infer_ms: float = 0.0
        self.last_lock_wait_ms: float = 0.0
        self.onnx_intra_op_threads = onnx_intra_op_threads
        self.onnx_inter_op_threads = max(1, int(onnx_inter_op_threads))
        self.gpu_batch_size = max(1, int(gpu_batch_size))
        self.gpu_batch_wait_ms = max(0.0, float(gpu_batch_wait_ms))
        self._batch_scheduler: Optional[GpuMicroBatchScheduler] = None

        self.model_generation = 0
        self._model_reloading = False
        self._closed = False
        self._model_reload_lock = threading.Lock()
        self._scheduler_state_lock = threading.Lock()
        self.load_model(model_path)

    def _resolve_model_path(self, custom_path: Optional[str] = None) -> Optional[str]:
        """Tìm kiếm đường dẫn file trọng số model đã huấn luyện của dự án."""
        search_list = []
        if custom_path:
            p = Path(custom_path)
            search_list.append(str(p))
            if not p.is_absolute():
                search_list.append(str(PROJECT_ROOT / custom_path))
        else:
            search_list.extend(CANDIDATE_MODEL_PATHS)

        for candidate in search_list:
            if candidate and os.path.exists(candidate) and os.path.isfile(candidate):
                return os.path.abspath(candidate)
        return None

    def load_model(self, custom_path: Optional[str] = None) -> Tuple[bool, str]:
        """Cancel queued work around a serialized model replacement."""
        with self._model_reload_lock:
            if self._closed:
                return False, "Detector is closed"
            self._model_reloading = True
            scheduler = self._batch_scheduler
            if scheduler is not None:
                scheduler.cancel_all()
            try:
                ok, message = self._load_model(custom_path)
                if ok:
                    self.model_generation += 1
                with self._scheduler_state_lock:
                    wants_batch = (
                        not self._closed and self.model_loaded and self.device.startswith("cuda")
                        and not self._uses_onnx_cpu and self.gpu_batch_size > 1
                    )
                    if wants_batch and scheduler is None:
                        self._batch_scheduler = GpuMicroBatchScheduler(
                            self, max_batch_size=self.gpu_batch_size, max_wait_ms=self.gpu_batch_wait_ms,
                        )
                if not wants_batch and scheduler is not None and scheduler.stop():
                    with self._scheduler_state_lock:
                        self._batch_scheduler = None
                return ok, message
            finally:
                self._model_reloading = False

    def cancel_camera_inference(self, camera: str) -> None:
        """Cancel queued and in-flight results for a camera generation."""
        scheduler = self._batch_scheduler
        if scheduler is not None:
            scheduler.cancel_camera(camera)

    def close(self) -> bool:
        """Close scheduler admission immediately even if native CUDA is still active."""
        with self._scheduler_state_lock:
            self._closed = True
            scheduler = self._batch_scheduler
        return scheduler is None or scheduler.stop()

    def _load_model(self, custom_path: Optional[str] = None) -> Tuple[bool, str]:
        """Tải, xác thực và khởi động (warmup) mô hình YOLO chuyên dụng phát hiện Lửa & Khói."""
        if not self.infer_lock.acquire(timeout=5.0):
            LOGGER.error("model_reload_wait_timeout")
            return False, "Timed out waiting for the active model call"
        try:
            target = custom_path if custom_path else self.requested_path
            previous = {
                "model": self.model,
                "model_loaded": self.model_loaded,
                "requested_path": self.requested_path,
                "resolved_path": self.resolved_path,
                "class_map": self.class_map,
                "checkpoint_sha256": self.checkpoint_sha256,
                "error_message": self.error_message,
                "use_half": self.use_half,
                "device_label": self.device_label,
                "device": self.device,
                "uses_onnx_cpu": self._uses_onnx_cpu,
                "precision_fallback_reason": self.precision_fallback_reason,
            }

            def fail(message: str) -> Tuple[bool, str]:
                if previous["model_loaded"]:
                    self.model = previous["model"]
                    self.model_loaded = True
                    self.requested_path = previous["requested_path"]
                    self.resolved_path = previous["resolved_path"]
                    self.class_map = previous["class_map"]
                    self.checkpoint_sha256 = previous["checkpoint_sha256"]
                    self.error_message = previous["error_message"]
                    self.use_half = previous["use_half"]
                    self.device_label = previous["device_label"]
                    self.device = previous["device"]
                    self._uses_onnx_cpu = previous["uses_onnx_cpu"]
                    self.precision_fallback_reason = previous["precision_fallback_reason"]
                else:
                    self.model = None
                    self.model_loaded = False
                    self.requested_path = target
                    self.resolved_path = ""
                    self.class_map = {}
                    self.checkpoint_sha256 = ""
                    self.error_message = message
                return False, message

            found = self._resolve_model_path(target)

            if not found:
                return fail(
                    f"Không tìm thấy file mô hình '{target}'. Vui lòng đặt file 'best.pt' tại thư mục gốc "
                    f"({PROJECT_ROOT}) hoặc cấu hình đường dẫn hợp lệ trong mục Cấu hình Model."
                )

            actual_sha256 = sha256_file(Path(found))
            if self.expected_sha256 and actual_sha256.lower() != self.expected_sha256:
                return fail(
                    "Checkpoint SHA-256 mismatch for '%s' (expected %s, found %s)"
                    % (found, self.expected_sha256, actual_sha256)
                )

            if Path(found).suffix.casefold() == ".onnx":
                if not getattr(self, "_uses_onnx_cpu", False):
                    self._native_runtime = (self.device, self.device_label, self.use_half)
                loaded, message = self._load_onnx_cpu_model(found)
                if not loaded:
                    return fail(message)
                self.requested_path = target
                self.checkpoint_sha256 = actual_sha256
                self.precision_fallback_reason = ""
                return True, message
            if getattr(self, "_uses_onnx_cpu", False):
                native_runtime = getattr(self, "_native_runtime", (self.device, self.device_label, self.use_half))
                self.device, self.device_label, self.use_half = native_runtime
                self._uses_onnx_cpu = False

            try:
                loaded_model = YOLO(found)
                raw_names = loaded_model.names or {}

                # Kiểm tra chặt chẽ các lớp của model có phải là fire/smoke hay không
                mapped: Dict[int, str] = {}
                for cid, cname in raw_names.items():
                    low = str(cname).strip().lower()
                    if low in ("fire", "lua", "lửa", "chay", "cháy"):
                        mapped[int(cid)] = "FIRE"
                    elif low in ("smoke", "khoi", "khói"):
                        mapped[int(cid)] = "SMOKE"

                if not mapped:
                    return fail(
                        f"Mô hình '{found}' có các lớp {raw_names} không phải là mô hình phát hiện Lửa/Khói "
                        f"(`fire` / `smoke`). Hệ thống từ chối dùng model không hợp lệ để tránh báo cáo sai."
                    )
                if self.expected_class_mapping is not None and mapped != self.expected_class_mapping:
                    return fail(
                        "Checkpoint class mapping mismatch (expected %s, found %s)"
                        % (self.expected_class_mapping, mapped)
                    )

                # Fuse Conv+BN và warmup sẵn trên thiết bị đích để không bị trễ ở khung hình đầu tiên
                try:
                    loaded_model.fuse()
                except Exception:
                    pass

                dummy = np.zeros((320, 320, 3), dtype=np.uint8)
                precision_fallback_reason = ""
                try:
                    predict_kwargs: Dict[str, Any] = {
                        "conf": 0.5,
                        "imgsz": 320,
                        "device": self.device,
                        "verbose": False,
                    }
                    if self.iou_threshold is not None:
                        predict_kwargs["iou"] = self.iou_threshold
                    if self.use_half:
                        predict_kwargs.update(_fp16_options())
                    loaded_model.predict(dummy, **predict_kwargs)
                except Exception as warmup_error:
                    if self.use_half:
                        retry_kwargs = dict(predict_kwargs)
                        retry_kwargs.pop("half", None)
                        retry_kwargs.pop("quantize", None)
                        try:
                            loaded_model.predict(dummy, **retry_kwargs)
                        except Exception as retry_error:
                            return fail(
                                "Model warmup failed on %s in FP16 (%s) and FP32 (%s)"
                                % (self.device, type(warmup_error).__name__, type(retry_error).__name__)
                            )
                        self.use_half = False
                        self.device_label = "%s (FP32; FP16 warmup unavailable)" % self.device
                        precision_fallback_reason = type(warmup_error).__name__
                    else:
                        return fail(
                            "Model warmup failed on %s (%s)"
                            % (self.device, type(warmup_error).__name__)
                        )

                self.model = loaded_model
                self.requested_path = target
                self.resolved_path = found
                self.class_map = mapped
                self.checkpoint_sha256 = actual_sha256
                self.precision_fallback_reason = precision_fallback_reason
                self.model_loaded = True
                self.error_message = ""
                return True, f"Đã nạp thành công mô hình: {found} trên {self.device_label} (Lớp: {self.class_map})"

            except Exception as e:
                return fail(f"Lỗi khi nạp mô hình '{found}': {e}")
        finally:
            self.infer_lock.release()

    def _load_onnx_cpu_model(self, path: str) -> Tuple[bool, str]:
        """Load the explicitly selected FireWatch ONNX export on CPU."""
        self.device = "cpu"
        self.device_label = "CPU (ONNX Runtime CPUExecutionProvider)"
        self.use_half = False
        self._uses_onnx_cpu = True
        self.resolved_path = ""
        try:
            from src.onnx_cpu_model import INPUT_SIZE, OnnxCpuModel

            if self.imgsz != INPUT_SIZE:
                raise ValueError(f"The FireWatch ONNX export requires imgsz={INPUT_SIZE}")
            model = OnnxCpuModel(
                path,
                intra_op_num_threads=self.onnx_intra_op_threads,
                inter_op_num_threads=self.onnx_inter_op_threads,
            )
            dummy = np.zeros((320, 320, 3), dtype=np.uint8)
            model.predict(dummy, conf=0.5, imgsz=self.imgsz, device=self.device)
        except Exception as exc:
            self.model = None
            self.model_loaded = False
            self.class_map = {}
            self.error_message = f"Cannot load explicit ONNX CPU model: {exc}"
            return False, self.error_message

        self.model = model
        self.resolved_path = path
        self.model_loaded = True
        self.class_map = {0: "SMOKE", 1: "FIRE"}
        self.error_message = ""
        return True, f"Loaded FireWatch ONNX model with CPUExecutionProvider: {path}"

    def get_model_info(self) -> Dict[str, Any]:
        """Trả về thông tin trạng thái của mô hình và phần cứng hiện tại."""
        active_onnx_intra = getattr(self.model, "intra_op_num_threads", self.onnx_intra_op_threads)
        active_onnx_inter = getattr(self.model, "inter_op_num_threads", self.onnx_inter_op_threads)
        return {
            "loaded": self.model_loaded,
            "requested_path": self.requested_path,
            "path": self.resolved_path or self.requested_path,
            "names": self.class_map,
            "raw_names": self.model.names if self.model is not None else {},
            "device": self.device_label,
            "device_id": getattr(self, "device", "cpu"),
            "backend": "onnx-cpu" if getattr(self, "_uses_onnx_cpu", False) else "pytorch",
            "backend_api": getattr(self, "backend", "ultralytics_pt"),
            "architecture": getattr(self, "architecture", ""),
            "checkpoint_sha256": getattr(self, "checkpoint_sha256", ""),
            "nms_iou_threshold": getattr(self, "iou_threshold", None),
            "half_precision": getattr(self, "use_half", False),
            "precision_fallback_reason": getattr(self, "precision_fallback_reason", ""),
            "has_cuda": self.has_cuda,
            "onnx_intra_op_threads": active_onnx_intra,
            "onnx_inter_op_threads": active_onnx_inter,
            "error": self.error_message,
            "last_infer_ms": round(self.last_infer_ms, 2),
            "last_lock_wait_ms": round(getattr(self, "last_lock_wait_ms", 0.0), 2),
            "fixed_input_size": self.get_fixed_input_size(),
            "model_generation": getattr(self, "model_generation", 0),
            "gpu_scheduler": self.get_scheduler_metrics(),
            "gpu_batch_size": self.gpu_batch_size if self.uses_gpu_micro_batch() else 1,
            "gpu_batch_wait_ms": self.gpu_batch_wait_ms if self.uses_gpu_micro_batch() else 0.0,
        }

    def get_scheduler_metrics(self) -> Optional[Dict[str, Any]]:
        """Return scheduler diagnostics, when the active backend has a scheduler."""
        scheduler = getattr(self, "_batch_scheduler", None)
        return scheduler.snapshot() if scheduler is not None else None

    def uses_gpu_micro_batch(self) -> bool:
        """Return True when bounded CUDA micro-batching scheduler is active."""
        return bool(
            self.model_loaded
            and self.device.startswith("cuda")
            and not getattr(self, "_uses_onnx_cpu", False)
            and getattr(self, "gpu_batch_size", 1) > 1
            and getattr(self, "_batch_scheduler", None) is not None
        )

    def submit_frame_result(
        self,
        frame: np.ndarray,
        *,
        cam_id: str,
        frame_id: int = 0,
        conf_threshold: Optional[float] = None,
        imgsz: Optional[int] = None,
        non_blocking: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ) -> DetectionResult:
        """Submit a frame via micro-batching on CUDA when enabled, else fallback cleanly to batch=1."""
        if frame is None:
            return DetectionResult(InferenceStatus.INVALID_INPUT, None, 0.0, 0.0)
        try:
            h, w = frame.shape[:2]
        except (AttributeError, TypeError, ValueError):
            return DetectionResult(InferenceStatus.INVALID_INPUT, None, 0.0, 0.0)
        if h <= 0 or w <= 0:
            return DetectionResult(InferenceStatus.INVALID_INPUT, None, 0.0, 0.0)

        conf_val = float(conf_threshold) if conf_threshold is not None else self.conf_threshold
        run_imgsz = int(imgsz) if imgsz is not None else self.imgsz
        if self._closed or self._model_reloading or (cancel_event is not None and cancel_event.is_set()):
            return DetectionResult(InferenceStatus.CANCELLED, None, 0.0, frame_id=frame_id)
        generation = self.model_generation
        scheduler = self._batch_scheduler
        if self.uses_gpu_micro_batch() and scheduler is not None:
            return scheduler.submit(
                cam_id=cam_id,
                frame_id=frame_id,
                frame=frame,
                conf_threshold=conf_val,
                imgsz=run_imgsz,
                non_blocking=non_blocking,
                generation=generation,
                cancel_event=cancel_event,
            )
        return self.detect_frame_result(
            frame,
            conf_threshold=conf_val,
            imgsz=run_imgsz,
            non_blocking=non_blocking,
        )

    def reconfigure_onnx_threads(
        self,
        intra_op_threads: Optional[int],
        inter_op_threads: Optional[int] = None,
    ) -> bool:
        """Safely reload the active ONNX Runtime session ONLY when thread counts actually change."""
        if not getattr(self, "_uses_onnx_cpu", False) or not self.model_loaded or self.model is None:
            return False
        cpu_total = max(1, int(os.cpu_count() or 4))
        default_intra = min(8, max(2, cpu_total))
        target_intra = default_intra if intra_op_threads is None else max(1, min(cpu_total, int(intra_op_threads)))
        target_inter = self.onnx_inter_op_threads if inter_op_threads is None else max(1, min(4, int(inter_op_threads)))
        cur_intra = getattr(self.model, "intra_op_num_threads", None)
        cur_inter = getattr(self.model, "inter_op_num_threads", None)
        if cur_intra == target_intra and cur_inter == target_inter:
            return False

        model_path = self.resolved_path or self.requested_path
        from src.onnx_cpu_model import OnnxCpuModel

        with self.infer_lock:
            new_model = OnnxCpuModel(
                model_path,
                intra_op_num_threads=target_intra,
                inter_op_num_threads=target_inter,
            )
            dummy = np.zeros((320, 320, 3), dtype=np.uint8)
            new_model.predict(dummy, conf=0.5, imgsz=self.imgsz, device="cpu")
            self.model = new_model
            self.onnx_intra_op_threads = target_intra
            self.onnx_inter_op_threads = target_inter
        return True

    def get_fixed_input_size(self) -> Optional[int]:
        """Return fixed model input resolution when required by the active backend (e.g., 416 for ONNX)."""
        if getattr(self, "_uses_onnx_cpu", False):
            from src.onnx_cpu_model import INPUT_SIZE

            return int(INPUT_SIZE)
        return None

    def acquire_inference_slot(
        self,
        timeout: float = 5.0,
        cancel_event: Optional[threading.Event] = None,
    ) -> bool:
        """Acquire the shared model lock in FIFO order for a camera worker."""
        deadline = time.monotonic() + max(0.0, float(timeout))
        condition = getattr(self, "_inference_condition", None)
        waiters = getattr(self, "_inference_waiters", None)
        if condition is None or waiters is None:
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    return False
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                if self.infer_lock.acquire(timeout=min(remaining, 0.05)):
                    if cancel_event is not None and cancel_event.is_set():
                        self.infer_lock.release()
                        return False
                    return True

        waiter = object()
        with condition:
            waiters.append(waiter)
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    waiters.remove(waiter)
                    condition.notify_all()
                    return False

                is_first = bool(waiters) and waiters[0] is waiter
                if is_first and self.infer_lock.acquire(blocking=False):
                    waiters.popleft()
                    condition.notify_all()
                    return True

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    waiters.remove(waiter)
                    condition.notify_all()
                    return False
                condition.wait(timeout=min(remaining, 0.05))

    def release_inference_slot(self) -> None:
        """Release a camera worker's slot and wake the next FIFO waiter."""
        self.infer_lock.release()
        condition = getattr(self, "_inference_condition", None)
        if condition is not None:
            with condition:
                condition.notify_all()

    def detect_frame(
        self,
        frame: np.ndarray,
        conf_threshold: Optional[float] = None,
        imgsz: Optional[int] = None,
        non_blocking: bool = False,
    ) -> Tuple[Optional[List[DetectionBox]], float]:
        """Run YOLO while preserving the legacy tuple API.

        `None` detections continues to mean the bounded non-blocking lock was
        busy. Use :meth:`detect_frame_result` when callers need to distinguish
        that outcome from unavailable models and completed empty detections.
        """
        result = self.detect_frame_result(
            frame, conf_threshold=conf_threshold, imgsz=imgsz, non_blocking=non_blocking
        )
        if result.status == InferenceStatus.BUSY:
            return None, result.inference_ms
        return result.detections or [], result.inference_ms

    def detect_frame_result(
        self,
        frame: np.ndarray,
        conf_threshold: Optional[float] = None,
        imgsz: Optional[int] = None,
        non_blocking: bool = False,
        lock_already_acquired: bool = False,
    ) -> DetectionResult:
        """Run one inference and report completion, contention or availability.

        Non-blocking mode waits at most 4 ms for the shared model lock. A
        completed request may contain zero detections; busy and unavailable
        requests are represented by distinct statuses.
        """
        if not self.model_loaded or self.model is None:
            return DetectionResult(InferenceStatus.UNAVAILABLE, None, 0.0)
        if frame is None:
            return DetectionResult(InferenceStatus.INVALID_INPUT, None, 0.0)

        try:
            h, w = frame.shape[:2]
        except (AttributeError, TypeError, ValueError):
            return DetectionResult(InferenceStatus.INVALID_INPUT, None, 0.0)
        if h <= 0 or w <= 0:
            return DetectionResult(InferenceStatus.INVALID_INPUT, None, 0.0)

        conf_val = float(conf_threshold) if conf_threshold is not None else self.conf_threshold
        run_imgsz = int(imgsz) if imgsz is not None else self.imgsz

        wait_t0 = time.perf_counter()
        if lock_already_acquired:
            acquired = True
        elif non_blocking:
            acquired = self.infer_lock.acquire(blocking=True, timeout=0.004)
            if not acquired:
                lock_wait_ms = (time.perf_counter() - wait_t0) * 1000.0
                self.last_lock_wait_ms = lock_wait_ms
                return DetectionResult(InferenceStatus.BUSY, None, 0.0, lock_wait_ms)
        else:
            self.infer_lock.acquire()
        lock_wait_ms = (time.perf_counter() - wait_t0) * 1000.0
        self.last_lock_wait_ms = lock_wait_ms

        try:
            # Model replacement uses this same lock, so validate after acquiring
            # it as well as before attempting the bounded wait.
            if getattr(self, "_closed", False) or getattr(self, "_model_reloading", False):
                return DetectionResult(InferenceStatus.CANCELLED, None, 0.0, lock_wait_ms)
            if not self.model_loaded or self.model is None:
                return DetectionResult(InferenceStatus.UNAVAILABLE, None, 0.0, lock_wait_ms)
            t0 = time.perf_counter()
            predict_kwargs: Dict[str, Any] = {
                "conf": conf_val,
                "imgsz": run_imgsz,
                "device": self.device,
                "max_det": 25,
                "verbose": False,
            }
            iou_threshold = getattr(self, "iou_threshold", None)
            if iou_threshold is not None:
                predict_kwargs["iou"] = iou_threshold
            if self.use_half:
                predict_kwargs.update(_fp16_options())
            with torch.inference_mode():
                results = self.model.predict(frame, **predict_kwargs)
            infer_ms = (time.perf_counter() - t0) * 1000.0
            self.last_infer_ms = infer_ms
        finally:
            if not lock_already_acquired:
                self.infer_lock.release()
                condition = getattr(self, "_inference_condition", None)
                if condition is not None:
                    with condition:
                        condition.notify_all()

        detections: List[DetectionBox] = []
        if not results:
            return DetectionResult(InferenceStatus.COMPLETED, detections, infer_ms, lock_wait_ms)

        return self._parse_prediction_result(results[0], (h, w), infer_ms, lock_wait_ms)

    def _parse_prediction_result(
        self,
        result_obj: Any,
        frame_hw: Tuple[int, int],
        infer_ms: float,
        lock_wait_ms: float,
    ) -> DetectionResult:
        h, w = frame_hw
        detections: List[DetectionBox] = []
        boxes = getattr(result_obj, "boxes", None)
        if boxes is None or len(boxes) == 0:
            return DetectionResult(InferenceStatus.COMPLETED, detections, infer_ms, lock_wait_ms)

        # Chuyển toàn bộ tensor sang CPU/numpy trong 1 lần gọi duy nhất thay vì lặp từng box.cpu()
        xyxy_arr = boxes.xyxy.detach().cpu().numpy()
        conf_arr = boxes.conf.detach().cpu().numpy()
        cls_arr = boxes.cls.detach().cpu().numpy()

        inv_w = 1.0 / float(w)
        inv_h = 1.0 / float(h)

        for i in range(len(xyxy_arr)):
            cls_id = int(cls_arr[i])
            if cls_id not in self.class_map:
                continue

            label = self.class_map[cls_id]  # "FIRE" hoặc "SMOKE"
            conf = float(conf_arr[i])
            coords = xyxy_arr[i]
            x1 = max(0, int(coords[0]))
            y1 = max(0, int(coords[1]))
            x2 = min(w - 1, int(coords[2]))
            y2 = min(h - 1, int(coords[3]))
            if x2 <= x1 or y2 <= y1:
                continue

            bw = (x2 - x1) * inv_w
            bh = (y2 - y1) * inv_h
            xc = (x1 + x2) * 0.5 * inv_w
            yc = (y1 + y2) * 0.5 * inv_h

            detections.append(
                DetectionBox(
                    cls_id=cls_id,
                    label=label,
                    confidence=conf,
                    xyxy=(x1, y1, x2, y2),
                    norm_xywh=(xc, yc, bw, bh),
                )
            )

        return DetectionResult(InferenceStatus.COMPLETED, detections, infer_ms, lock_wait_ms)

    def _detect_scheduled_batch(self, packets: List[_BatchPacket]) -> List[DetectionResult]:
        """Recheck request validity after taking the model lock."""
        head = packets[0]
        return self.detect_batch_result(
            [p.frame for p in packets], conf_threshold=head.conf_threshold,
            imgsz=head.imgsz, _packets=packets,
        )

    def detect_batch_result(
        self,
        frames: List[np.ndarray],
        *,
        conf_threshold: Optional[float] = None,
        imgsz: Optional[int] = None,
        _packets: Optional[List[_BatchPacket]] = None,
    ) -> List[DetectionResult]:
        """Run a CUDA/PyTorch batch and associate results by submitted frame order."""
        if not frames:
            return []
        conf_val = float(conf_threshold) if conf_threshold is not None else self.conf_threshold
        run_imgsz = int(imgsz) if imgsz is not None else self.imgsz
        wait_t0 = time.perf_counter()
        self.infer_lock.acquire()
        lock_wait_ms = (time.perf_counter() - wait_t0) * 1000.0
        self.last_lock_wait_ms = lock_wait_ms
        try:
            if not self.model_loaded or self.model is None or getattr(self, "_closed", False):
                return [DetectionResult(InferenceStatus.UNAVAILABLE, None, 0.0, lock_wait_ms) for _ in frames]
            output = [DetectionResult(InferenceStatus.CANCELLED, None, 0.0, lock_wait_ms) for _ in frames]
            indices = list(range(len(frames)))
            if _packets is not None:
                now = time.perf_counter()
                indices = [
                    i for i, packet in enumerate(_packets)
                    if packet.status is InferenceStatus.IN_FLIGHT and now < packet.deadline
                    and packet.generation == self.model_generation and not self._model_reloading
                ]
            if not indices:
                return output
            t0 = time.perf_counter()
            predict_kwargs: Dict[str, Any] = {
                "conf": conf_val,
                "imgsz": run_imgsz,
                "device": self.device,
                "max_det": 25,
                "verbose": False,
            }
            if self.iou_threshold is not None:
                predict_kwargs["iou"] = self.iou_threshold
            if self.use_half:
                predict_kwargs.update(_fp16_options())
            with torch.inference_mode():
                results = self.model.predict([frames[i] for i in indices], **predict_kwargs)
            per_frame_ms = (time.perf_counter() - t0) * 1000.0 / len(indices)
            self.last_infer_ms = per_frame_ms
            if len(results) != len(indices) or any(result is None for result in results):
                raise ValueError("model prediction count or content does not match batch")
            # The explicit count check above also supports Python 3.9.
            for index, prediction in zip(indices, results):
                result = self._parse_prediction_result(prediction, frames[index].shape[:2], per_frame_ms, lock_wait_ms)
                output[index] = DetectionResult(
                    result.status, result.detections, result.inference_ms, lock_wait_ms, batch_size=len(indices),
                )
            return output
        except Exception:
            LOGGER.exception("gpu_model_batch_failed requested_size=%s", len(frames))
            return [DetectionResult(InferenceStatus.FAILED, None, 0.0, lock_wait_ms) for _ in frames]
        finally:
            self.infer_lock.release()
            condition = getattr(self, "_inference_condition", None)
            if condition is not None:
                with condition:
                    condition.notify_all()

    @staticmethod
    def draw_annotations(
        frame: np.ndarray,
        boxes: List[DetectionBox],
        cam_name: str = "",
        alert_level: str = "SAFE",
        fps: float = 0.0,
        exclusion_zones: Optional[List[Tuple[float, float, float, float]]] = None,
        inplace: bool = False,
    ) -> np.ndarray:
        """Vẽ bounding box, nhãn FIRE/SMOKE, confidence và trạng thái lên khung hình."""
        annotated = frame if inplace else frame.copy()
        h, w = annotated.shape[:2]

        # Vẽ các vùng loại trừ (Exclusion Zones) nếu có
        if exclusion_zones:
            for rx1, ry1, rx2, ry2 in exclusion_zones:
                px1, py1 = int(rx1 * w), int(ry1 * h)
                px2, py2 = int(rx2 * w), int(ry2 * h)
                cv2.rectangle(annotated, (px1, py1), (px2, py2), (128, 128, 128), 1)
                cv2.putText(
                    annotated,
                    "ROI MASK",
                    (px1 + 4, max(14, py1 + 14)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.4,
                    (180, 180, 180),
                    1,
                )

        # Vẽ từng bounding box phát hiện (kèm tên camera, loại đối tượng FIRE/SMOKE và confidence)
        short_cam = cam_name.split("-")[0].strip() if "-" in cam_name else cam_name[:10]
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy
            color = CLASS_COLORS_BGR.get(box.label, (0, 0, 255))
            thickness = 2 if max(w, h) < 800 else 3

            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, thickness)

            trk_str = f"#{box.track_id} " if box.track_id > 0 else ""
            cam_prefix = f"[{short_cam}] " if short_cam else ""
            caption = f"{cam_prefix}{trk_str}{box.label} {int(round(box.confidence * 100))}%"

            font_scale = 0.50 if max(w, h) < 800 else 0.65
            (tw, th), baseline = cv2.getTextSize(caption, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 2)
            lbl_y1 = max(0, y1 - th - baseline - 6)
            lbl_y2 = y1 if y1 - th - baseline - 6 >= 0 else min(h, y1 + th + baseline + 6)
            lbl_x2 = min(w, x1 + tw + 10)

            cv2.rectangle(annotated, (x1, lbl_y1), (lbl_x2, lbl_y2), color, -1)
            text_y = lbl_y2 - baseline - 3 if y1 - th - baseline - 6 >= 0 else lbl_y2 - baseline - 2
            cv2.putText(
                annotated,
                caption,
                (x1 + 5, text_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

        # Vẽ header mờ hiển thị tên camera trên góc trái trên của khung hình
        if cam_name:
            overlay_text = f"{cam_name[:32]}"
            cv2.rectangle(annotated, (6, 6), (min(w - 6, 12 + len(overlay_text) * 8), 26), (15, 23, 42), -1)
            cv2.putText(
                annotated,
                overlay_text,
                (10, 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.44,
                (226, 232, 240),
                1,
                cv2.LINE_AA,
            )

        # Vẽ viền cảnh báo trên khung hình khi có SUSPECT hoặc FIRE
        if alert_level == "FIRE":
            cv2.rectangle(annotated, (0, 0), (w - 1, h - 1), (36, 36, 239), 5)
        elif alert_level == "SUSPECT":
            cv2.rectangle(annotated, (0, 0), (w - 1, h - 1), (11, 158, 245), 3)

        return annotated
