"""Executable OpenVINO Shared-Batch and TensorRT Native backends for FireWatch.

Implements:
- Uniform BatchInferenceBackend contract with reference-counted safe shutdown
  (never frees native resources while a worker is mid-inference).
- Exact LetterBox(640x640, auto=False, pad=114) preprocessing, BGR->RGB NCHW float32/255,
  class-wise greedy NMS, and coordinate restoration back to original frame dimensions.
- OpenVINOSharedBatchBackend (real openvino.Core, preallocated shared input tensor,
  immutable copy before unlocking, supports batch 1..max_batch including partial batches).
- TensorRTNativeBatchBackend (real TensorRT 11 execute_async_v3 on dedicated CUDA stream,
  strict fail-closed GPU/compute-capability/TensorRT-version/SHA-256/checkpoint binding).
- MicroBatchBackendScheduler (1-to-1 camera_id/frame_seq mapping, per-camera cancel &
  reconnect, timeout, mid-batch error isolation, clean worker drain before backend.close()).
- Strict NO SILENT FALLBACK policy across all backends.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Tuple

import cv2
import numpy as np


DEFAULT_CLASS_NAMES: Dict[int, str] = {0: "smoke", 1: "fire"}


class BackendStatus(str, Enum):
    OK = "ok"
    ERROR = "error"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


@dataclass(frozen=True)
class EngineCompatibilitySpec:
    gpu_name: str
    cuda_compute_capability: str
    tensorrt_version: str
    engine_sha256: str
    checkpoint_sha256: str
    precision: str
    max_batch: int
    imgsz: int


@dataclass(frozen=True)
class LetterboxMeta:
    orig_w: int
    orig_h: int
    scale: float
    pad_left: int
    pad_top: int
    target_size: int


@dataclass
class BatchRequest:
    camera_id: str
    frame_seq: int
    frame_bgr: np.ndarray
    conf_thresh: float = 0.35
    iou_thresh: float = 0.70
    max_det: int = 25
    cancel_event: Optional[threading.Event] = None
    timeout_sec: float = 5.0


@dataclass(frozen=True)
class BatchDetectionItem:
    camera_id: str
    frame_seq: int
    status: BackendStatus
    detections: Tuple[Dict[str, Any], ...] = ()
    error: Optional[str] = None
    backend_name: str = ""


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_tensorrt_engine_binding(
    engine_path: Path,
    meta_path: Path,
    runtime_gpu_name: str,
    runtime_compute_cap: str,
    runtime_trt_version: str,
    expected_checkpoint_sha256: Optional[str] = None,
) -> EngineCompatibilitySpec:
    """Fail-closed verification that a TensorRT engine matches target GPU, runtime, and SHA-256."""
    if not engine_path.exists():
        raise FileNotFoundError(f"TensorRT engine not found: {engine_path}")
    if not meta_path.exists():
        raise FileNotFoundError(
            f"TensorRT sidecar metadata missing (refusing unverified engine): {meta_path}"
        )

    raw = json.loads(meta_path.read_text(encoding="utf-8"))
    spec = EngineCompatibilitySpec(**raw)

    actual_sha = compute_file_sha256(engine_path)
    if actual_sha != spec.engine_sha256:
        raise RuntimeError(
            f"TensorRT engine SHA-256 mismatch: expected={spec.engine_sha256}, actual={actual_sha}"
        )
    if expected_checkpoint_sha256 and spec.checkpoint_sha256 != expected_checkpoint_sha256:
        raise RuntimeError(
            f"TensorRT checkpoint binding mismatch: expected={expected_checkpoint_sha256}, "
            f"engine_meta={spec.checkpoint_sha256}"
        )
    if spec.gpu_name != runtime_gpu_name:
        raise RuntimeError(
            f"TensorRT engine GPU mismatch (rebuild required on target GPU): "
            f"engine={spec.gpu_name}, runtime={runtime_gpu_name}"
        )
    if spec.cuda_compute_capability != runtime_compute_cap:
        raise RuntimeError(
            f"TensorRT CUDA compute capability mismatch: "
            f"engine={spec.cuda_compute_capability}, runtime={runtime_compute_cap}"
        )

    eng_mm = ".".join(spec.tensorrt_version.split(".")[:2])
    rt_mm = ".".join(runtime_trt_version.split(".")[:2])
    if eng_mm != rt_mm:
        raise RuntimeError(
            f"TensorRT major.minor runtime mismatch: "
            f"engine={spec.tensorrt_version}, runtime={runtime_trt_version}"
        )
    return spec


def letterbox_bgr(
    frame_bgr: np.ndarray,
    target_size: int = 640,
    pad_value: int = 114,
) -> Tuple[np.ndarray, LetterboxMeta]:
    """Ultralytics-compatible LetterBox(auto=False, pad=114), BGR->RGB, NCHW float32 / 255.0."""
    if not isinstance(frame_bgr, np.ndarray) or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
        raise ValueError("Expected HxWx3 BGR numpy frame")
    orig_h, orig_w = int(frame_bgr.shape[0]), int(frame_bgr.shape[1])
    if orig_h <= 0 or orig_w <= 0:
        raise ValueError(f"Invalid frame dimensions: {orig_w}x{orig_h}")

    scale = min(target_size / orig_h, target_size / orig_w)
    new_w = int(round(orig_w * scale))
    new_h = int(round(orig_h * scale))
    dw = (target_size - new_w) / 2.0
    dh = (target_size - new_h) / 2.0
    top = int(round(dh - 0.1))
    bottom = int(round(dh + 0.1))
    left = int(round(dw - 0.1))
    right = int(round(dw + 0.1))

    if (orig_w, orig_h) != (new_w, new_h):
        resized = cv2.resize(frame_bgr, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    else:
        resized = frame_bgr

    padded = cv2.copyMakeBorder(
        resized,
        top,
        bottom,
        left,
        right,
        cv2.BORDER_CONSTANT,
        value=(pad_value, pad_value, pad_value),
    )
    rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)
    chw = np.ascontiguousarray(rgb.transpose(2, 0, 1), dtype=np.float32) * (1.0 / 255.0)
    meta = LetterboxMeta(
        orig_w=orig_w,
        orig_h=orig_h,
        scale=scale,
        pad_left=left,
        pad_top=top,
        target_size=target_size,
    )
    return chw, meta


def _nms_xyxy(boxes: np.ndarray, scores: np.ndarray, iou_thresh: float) -> List[int]:
    if len(scores) == 0:
        return []
    order = scores.argsort()[::-1]
    keep: List[int] = []
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        if order.size == 1:
            break
        rest = order[1:]
        xx1 = np.maximum(x1[i], x1[rest])
        yy1 = np.maximum(y1[i], y1[rest])
        xx2 = np.minimum(x2[i], x2[rest])
        yy2 = np.minimum(y2[i], y2[rest])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        union = areas[i] + areas[rest] - inter + 1e-7
        iou = inter / union
        order = rest[iou <= iou_thresh]
    return keep


def decode_and_nms_single(
    raw_pred: np.ndarray,
    meta: LetterboxMeta,
    conf_thresh: float = 0.35,
    iou_thresh: float = 0.70,
    max_det: int = 25,
    class_names: Optional[Dict[int, str]] = None,
) -> List[Dict[str, Any]]:
    """Decode YOLO raw output (4+nc, num_anchors) -> independent restored CPU detection dicts."""
    names = class_names or DEFAULT_CLASS_NAMES
    pred = np.asarray(raw_pred, dtype=np.float32)
    if pred.ndim != 2:
        raise ValueError(f"Expected 2D per-frame prediction tensor, got shape {pred.shape}")
    # Support both (4+nc, anchors) and (anchors, 4+nc)
    if pred.shape[0] < pred.shape[1]:
        pred = pred.T

    if pred.shape[1] < 5:
        raise ValueError(f"Invalid YOLO output channel count: {pred.shape}")

    boxes_xywh = pred[:, :4]
    cls_scores = pred[:, 4:]
    cls_ids = np.argmax(cls_scores, axis=1)
    confs = cls_scores[np.arange(len(cls_ids)), cls_ids]

    mask = confs >= float(conf_thresh)
    if not np.any(mask):
        return []

    boxes_xywh = boxes_xywh[mask]
    confs = confs[mask]
    cls_ids = cls_ids[mask]

    # xywh -> xyxy in letterbox space
    half_w = boxes_xywh[:, 2] * 0.5
    half_h = boxes_xywh[:, 3] * 0.5
    x1 = boxes_xywh[:, 0] - half_w
    y1 = boxes_xywh[:, 1] - half_h
    x2 = boxes_xywh[:, 0] + half_w
    y2 = boxes_xywh[:, 1] + half_h

    # Restore coordinates back to original frame dimensions
    x1 = np.clip((x1 - meta.pad_left) / meta.scale, 0.0, float(meta.orig_w))
    y1 = np.clip((y1 - meta.pad_top) / meta.scale, 0.0, float(meta.orig_h))
    x2 = np.clip((x2 - meta.pad_left) / meta.scale, 0.0, float(meta.orig_w))
    y2 = np.clip((y2 - meta.pad_top) / meta.scale, 0.0, float(meta.orig_h))
    boxes_xyxy = np.stack([x1, y1, x2, y2], axis=1)

    results: List[Dict[str, Any]] = []
    for cid in np.unique(cls_ids):
        cmask = cls_ids == cid
        cboxes = boxes_xyxy[cmask]
        cscores = confs[cmask]
        keep_idx = _nms_xyxy(cboxes, cscores, iou_thresh=float(iou_thresh))
        for k in keep_idx:
            bx1, by1, bx2, by2 = cboxes[k]
            results.append(
                {
                    "class_id": int(cid),
                    "class_name": str(names.get(int(cid), str(int(cid)))),
                    "confidence": float(cscores[k]),
                    "bbox": [float(bx1), float(by1), float(bx2), float(by2)],
                }
            )

    results.sort(key=lambda d: d["confidence"], reverse=True)
    return results[: int(max_det)]


class BatchInferenceBackend(ABC):
    """Uniform batched backend contract with reference-counted safe shutdown."""

    backend_name: str
    device_target: str
    max_batch: int
    fixed_imgsz: int

    def __init__(self) -> None:
        self._state_lock = threading.Lock()
        self._state_cond = threading.Condition(self._state_lock)
        self._active_calls = 0
        self._closing = False
        self._closed = False

    def _enter_call(self) -> None:
        with self._state_cond:
            if self._closing or self._closed:
                raise RuntimeError(f"Backend {self.backend_name} is closing or closed")
            self._active_calls += 1

    def _exit_call(self) -> None:
        with self._state_cond:
            self._active_calls -= 1
            if self._active_calls == 0:
                self._state_cond.notify_all()

    def is_closed(self) -> bool:
        with self._state_lock:
            return self._closed

    def infer_batch(
        self,
        frames_bgr: List[np.ndarray],
        conf_thresholds: List[float],
        iou_thresholds: Optional[List[float]] = None,
        max_dets: Optional[List[int]] = None,
    ) -> List[List[Dict[str, Any]]]:
        """Thread-safe entrypoint with lifecycle guard; never runs on a closing backend."""
        if not frames_bgr:
            return []
        if len(frames_bgr) != len(conf_thresholds):
            raise ValueError("frames_bgr and conf_thresholds must have identical length")
        if len(frames_bgr) > self.max_batch:
            raise ValueError(f"Batch size {len(frames_bgr)} exceeds max_batch={self.max_batch}")
        ious = iou_thresholds if iou_thresholds is not None else [0.70] * len(frames_bgr)
        mdets = max_dets if max_dets is not None else [25] * len(frames_bgr)

        self._enter_call()
        try:
            return self._infer_batch_impl(frames_bgr, conf_thresholds, ious, mdets)
        finally:
            self._exit_call()

    @abstractmethod
    def _infer_batch_impl(
        self,
        frames_bgr: List[np.ndarray],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        """Concrete batched inference implementation."""

    def close(self, timeout: float = 5.0) -> None:
        """Wait for all active infer_batch calls to finish before freeing native handles."""
        deadline = time.monotonic() + max(0.0, float(timeout))
        with self._state_cond:
            if self._closed:
                return
            self._closing = True
            while self._active_calls > 0:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(
                        f"Timed out waiting for {self._active_calls} active calls on {self.backend_name}"
                    )
                self._state_cond.wait(timeout=min(remaining, 0.05))
            self._release_resources()
            self._closed = True

    @abstractmethod
    def _release_resources(self) -> None:
        """Free compiled model / infer request / device buffers."""


class OpenVINOSharedBatchBackend(BatchInferenceBackend):
    """Real OpenVINO CPU backend reusing a single InferRequest + preallocated shared tensor.

    Supports batch sizes 1..max_batch (including partial batches on static B4 IR models).
    All reads/writes on the shared input/output tensors occur strictly under self._infer_lock
    and are decoded into independent Python dicts before unlocking.
    """

    def __init__(
        self,
        xml_path: Path,
        max_batch: int = 4,
        imgsz: int = 640,
        num_threads: int = 0,
        num_streams: int = 1,
        class_names: Optional[Dict[int, str]] = None,
    ) -> None:
        super().__init__()
        try:
            import openvino as ov
        except ImportError as exc:
            raise RuntimeError(
                "OpenVINO backend requested but 'openvino' is not installed (no silent fallback)"
            ) from exc

        xml_path = Path(xml_path)
        if not xml_path.exists():
            raise FileNotFoundError(f"OpenVINO IR XML not found: {xml_path}")

        self._ov = ov
        self._class_names = dict(class_names or DEFAULT_CLASS_NAMES)
        self._infer_lock = threading.Lock()

        core = ov.Core()
        model = core.read_model(str(xml_path))
        in_shape = list(model.inputs[0].partial_shape.to_shape())
        self._engine_batch = int(in_shape[0])
        self.fixed_imgsz = int(in_shape[2]) if len(in_shape) >= 4 else int(imgsz)
        self.max_batch = min(int(max_batch), self._engine_batch)
        self.backend_name = "openvino_cpu_shared_batch"
        self.device_target = "CPU"

        ov_config: Dict[str, Any] = {
            "PERFORMANCE_HINT": "LATENCY",
            "NUM_STREAMS": str(max(1, int(num_streams))),
        }
        if int(num_threads) > 0:
            ov_config["INFERENCE_NUM_THREADS"] = str(int(num_threads))

        self._compiled_model = core.compile_model(model, "CPU", ov_config)
        self._infer_request = self._compiled_model.create_infer_request()
        self._shared_input = np.zeros(
            (self._engine_batch, 3, self.fixed_imgsz, self.fixed_imgsz), dtype=np.float32
        )
        self._ov_input_tensor = ov.Tensor(self._shared_input, shared_memory=True)
        self._infer_request.set_input_tensor(self._ov_input_tensor)

    def infer_raw_tensor(self, chw_batch: np.ndarray) -> np.ndarray:
        """Run raw float32 NCHW tensor through shared InferRequest and return an independent copy."""
        self._enter_call()
        try:
            arr = np.asarray(chw_batch, dtype=np.float32)
            if arr.ndim != 4 or arr.shape[0] > self._engine_batch:
                raise ValueError(
                    f"Expected (B<={self._engine_batch}, 3, {self.fixed_imgsz}, {self.fixed_imgsz}), got {arr.shape}"
                )
            b = int(arr.shape[0])
            with self._infer_lock:
                self._shared_input[:b] = arr
                if b < self._engine_batch:
                    self._shared_input[b:] = 0.0
                self._infer_request.infer()
                raw_out = self._infer_request.get_output_tensor(0).data[:b].copy()
            return raw_out
        finally:
            self._exit_call()

    def _infer_batch_impl(
        self,
        frames_bgr: List[np.ndarray],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        b = len(frames_bgr)
        metas: List[LetterboxMeta] = []
        preprocessed: List[np.ndarray] = []
        for frame in frames_bgr:
            chw, meta = letterbox_bgr(frame, target_size=self.fixed_imgsz)
            preprocessed.append(chw)
            metas.append(meta)

        with self._infer_lock:
            for i, chw in enumerate(preprocessed):
                self._shared_input[i] = chw
            if b < self._engine_batch:
                self._shared_input[b:] = 0.0
            self._infer_request.infer()
            raw_out = self._infer_request.get_output_tensor(0).data[:b].copy()

        # Decode into fresh independent dicts off the shared tensor
        return [
            decode_and_nms_single(
                raw_out[i],
                metas[i],
                conf_thresh=conf_thresholds[i],
                iou_thresh=iou_thresholds[i],
                max_det=max_dets[i],
                class_names=self._class_names,
            )
            for i in range(b)
        ]

    def _release_resources(self) -> None:
        with self._infer_lock:
            self._infer_request = None
            self._compiled_model = None
            self._ov_input_tensor = None
            self._shared_input = None


class TensorRTNativeBatchBackend(BatchInferenceBackend):
    """Real TensorRT 11 native backend (execute_async_v3) with fail-closed compatibility binding."""

    def __init__(
        self,
        engine_path: Path,
        meta_path: Path,
        expected_checkpoint_sha256: Optional[str] = None,
        class_names: Optional[Dict[int, str]] = None,
    ) -> None:
        super().__init__()
        try:
            import tensorrt as trt
            import torch
        except ImportError as exc:
            raise RuntimeError(
                "TensorRT backend requested but tensorrt/torch is unavailable (no silent fallback)"
            ) from exc

        if not torch.cuda.is_available():
            raise RuntimeError(
                "TensorRT backend requested but CUDA is unavailable (no CPU fallback)"
            )

        gpu_name = torch.cuda.get_device_name(0)
        cc_major, cc_minor = torch.cuda.get_device_capability(0)
        self.spec = verify_tensorrt_engine_binding(
            engine_path=Path(engine_path),
            meta_path=Path(meta_path),
            runtime_gpu_name=gpu_name,
            runtime_compute_cap=f"{cc_major}.{cc_minor}",
            runtime_trt_version=str(trt.__version__),
            expected_checkpoint_sha256=expected_checkpoint_sha256,
        )

        self._trt = trt
        self._torch = torch
        self._class_names = dict(class_names or DEFAULT_CLASS_NAMES)
        self._infer_lock = threading.Lock()
        self.backend_name = f"tensorrt_{self.spec.precision}_native"
        self.device_target = f"CUDA:{gpu_name}"
        self.max_batch = int(self.spec.max_batch)
        self.fixed_imgsz = int(self.spec.imgsz)

        logger = trt.Logger(trt.Logger.WARNING)
        self._runtime = trt.Runtime(logger)
        self._engine = self._runtime.deserialize_cuda_engine(Path(engine_path).read_bytes())
        if self._engine is None:
            raise RuntimeError(f"Failed to deserialize TensorRT engine: {engine_path}")
        self._context = self._engine.create_execution_context()
        if self._context is None:
            raise RuntimeError("Failed to create TensorRT execution context")

        self._input_name: Optional[str] = None
        self._output_name: Optional[str] = None
        for idx in range(self._engine.num_io_tensors):
            tname = self._engine.get_tensor_name(idx)
            mode = self._engine.get_tensor_mode(tname)
            if mode == trt.TensorIOMode.INPUT:
                self._input_name = tname
            elif mode == trt.TensorIOMode.OUTPUT:
                self._output_name = tname

        if not self._input_name or not self._output_name:
            raise RuntimeError("TensorRT engine missing required INPUT/OUTPUT tensor bindings")

        in_shape = tuple(int(x) for x in self._engine.get_tensor_shape(self._input_name))
        out_shape = tuple(int(x) for x in self._engine.get_tensor_shape(self._output_name))
        self._engine_batch = int(in_shape[0])
        self.max_batch = min(self.max_batch, self._engine_batch)

        in_dtype = (
            torch.float16
            if self._engine.get_tensor_dtype(self._input_name) == trt.DataType.HALF
            else torch.float32
        )
        out_dtype = (
            torch.float16
            if self._engine.get_tensor_dtype(self._output_name) == trt.DataType.HALF
            else torch.float32
        )
        self._in_dtype = in_dtype
        self._d_input = torch.zeros(in_shape, dtype=in_dtype, device="cuda")
        self._d_output = torch.zeros(out_shape, dtype=out_dtype, device="cuda")
        self._stream = torch.cuda.Stream()
        self._context.set_tensor_address(self._input_name, int(self._d_input.data_ptr()))
        self._context.set_tensor_address(self._output_name, int(self._d_output.data_ptr()))

    def _infer_batch_impl(
        self,
        frames_bgr: List[np.ndarray],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        b = len(frames_bgr)
        metas: List[LetterboxMeta] = []
        host_batch = np.zeros(
            (self._engine_batch, 3, self.fixed_imgsz, self.fixed_imgsz), dtype=np.float32
        )
        for i, frame in enumerate(frames_bgr):
            chw, meta = letterbox_bgr(frame, target_size=self.fixed_imgsz)
            host_batch[i] = chw
            metas.append(meta)

        with self._infer_lock:
            t_in = self._torch.from_numpy(host_batch).to(
                device="cuda", dtype=self._in_dtype, non_blocking=False
            )
            self._d_input.copy_(t_in)
            ok = self._context.execute_async_v3(int(self._stream.cuda_stream))
            if not ok:
                raise RuntimeError("TensorRT execute_async_v3 returned False")
            self._stream.synchronize()
            raw_out = self._d_output[:b].float().cpu().numpy().copy()

        return [
            decode_and_nms_single(
                raw_out[i],
                metas[i],
                conf_thresh=conf_thresholds[i],
                iou_thresh=iou_thresholds[i],
                max_det=max_dets[i],
                class_names=self._class_names,
            )
            for i in range(b)
        ]

    def _release_resources(self) -> None:
        with self._infer_lock:
            self._context = None
            self._engine = None
            self._runtime = None
            self._d_input = None
            self._d_output = None
            self._stream = None


@dataclass
class _QueuedEntry:
    request: BatchRequest
    done_event: threading.Event = field(default_factory=threading.Event)
    result: Optional[BatchDetectionItem] = None


class MicroBatchBackendScheduler:
    """Thread-safe micro-batch scheduler wrapping any BatchInferenceBackend.

    Guarantees:
    - Exact 1-to-1 (camera_id, frame_seq) result mapping across concurrent camera threads.
    - Batch sizes 1..max_batch (including partial batches).
    - Per-camera cancel_camera() and reconnect_camera() without disrupting other cameras.
    - Mid-batch preprocessing error isolation (bad frame fails only its own request).
    - Safe shutdown(): drains worker thread before calling backend.close().
    """

    def __init__(
        self,
        backend: BatchInferenceBackend,
        max_batch_wait_ms: float = 4.0,
    ) -> None:
        self.backend = backend
        self.max_batch_wait_sec = max(0.0, float(max_batch_wait_ms) / 1000.0)
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._queue: Deque[_QueuedEntry] = deque()
        self._stop_requested = False
        self._worker = threading.Thread(
            target=self._worker_loop,
            name=f"fw-microbatch-{backend.backend_name}",
            daemon=True,
        )
        self._worker.start()

    def submit(self, request: BatchRequest) -> BatchDetectionItem:
        if request.cancel_event is not None and request.cancel_event.is_set():
            return BatchDetectionItem(
                camera_id=request.camera_id,
                frame_seq=request.frame_seq,
                status=BackendStatus.CANCELLED,
                backend_name=self.backend.backend_name,
            )

        entry = _QueuedEntry(request=request)
        with self._cond:
            if self._stop_requested:
                return BatchDetectionItem(
                    camera_id=request.camera_id,
                    frame_seq=request.frame_seq,
                    status=BackendStatus.CANCELLED,
                    error="Scheduler is shutting down",
                    backend_name=self.backend.backend_name,
                )
            self._queue.append(entry)
            self._cond.notify_all()

        finished = entry.done_event.wait(timeout=max(0.001, float(request.timeout_sec)))
        if not finished:
            with self._cond:
                try:
                    self._queue.remove(entry)
                except ValueError:
                    pass
            return BatchDetectionItem(
                camera_id=request.camera_id,
                frame_seq=request.frame_seq,
                status=BackendStatus.TIMEOUT,
                error=f"Timed out after {request.timeout_sec:.3f}s",
                backend_name=self.backend.backend_name,
            )
        assert entry.result is not None
        return entry.result

    def cancel_camera(self, camera_id: str) -> int:
        cancelled = 0
        with self._cond:
            kept: Deque[_QueuedEntry] = deque()
            while self._queue:
                entry = self._queue.popleft()
                if entry.request.camera_id == camera_id:
                    entry.result = BatchDetectionItem(
                        camera_id=entry.request.camera_id,
                        frame_seq=entry.request.frame_seq,
                        status=BackendStatus.CANCELLED,
                        error="Camera cancelled",
                        backend_name=self.backend.backend_name,
                    )
                    entry.done_event.set()
                    cancelled += 1
                else:
                    kept.append(entry)
            self._queue = kept
        return cancelled

    def reconnect_camera(self, camera_id: str) -> int:
        """Clear stale queued frames for a reconnecting camera without interrupting others."""
        return self.cancel_camera(camera_id)

    def shutdown(self, timeout: float = 5.0) -> None:
        with self._cond:
            self._stop_requested = True
            while self._queue:
                entry = self._queue.popleft()
                entry.result = BatchDetectionItem(
                    camera_id=entry.request.camera_id,
                    frame_seq=entry.request.frame_seq,
                    status=BackendStatus.CANCELLED,
                    error="Scheduler shutdown",
                    backend_name=self.backend.backend_name,
                )
                entry.done_event.set()
            self._cond.notify_all()

        self._worker.join(timeout=timeout)
        if self._worker.is_alive():
            raise TimeoutError("MicroBatchBackendScheduler worker did not stop in time")
        self.backend.close(timeout=timeout)

    def _collect_batch(self) -> List[_QueuedEntry]:
        max_b = max(1, int(self.backend.max_batch))
        with self._cond:
            while not self._queue and not self._stop_requested:
                self._cond.wait(timeout=0.05)
            if self._stop_requested and not self._queue:
                return []
            batch: List[_QueuedEntry] = [self._queue.popleft()]
            deadline = time.monotonic() + self.max_batch_wait_sec
            while len(batch) < max_b and not self._stop_requested:
                if self._queue:
                    batch.append(self._queue.popleft())
                    continue
                rem = deadline - time.monotonic()
                if rem <= 0:
                    break
                self._cond.wait(timeout=rem)
            return batch

    def _worker_loop(self) -> None:
        while True:
            batch = self._collect_batch()
            if not batch:
                with self._lock:
                    if self._stop_requested:
                        return
                continue
            self._process_batch(batch)

    def _process_batch(self, batch: List[_QueuedEntry]) -> None:
        valid_entries: List[_QueuedEntry] = []
        valid_frames: List[np.ndarray] = []
        valid_confs: List[float] = []
        valid_ious: List[float] = []
        valid_mdets: List[int] = []

        # Validate per-item so a corrupt frame cannot poison healthy cameras in the same batch
        for entry in batch:
            req = entry.request
            if req.cancel_event is not None and req.cancel_event.is_set():
                entry.result = BatchDetectionItem(
                    camera_id=req.camera_id,
                    frame_seq=req.frame_seq,
                    status=BackendStatus.CANCELLED,
                    backend_name=self.backend.backend_name,
                )
                entry.done_event.set()
                continue
            if (
                not isinstance(req.frame_bgr, np.ndarray)
                or req.frame_bgr.ndim != 3
                or req.frame_bgr.shape[2] != 3
                or req.frame_bgr.shape[0] <= 0
                or req.frame_bgr.shape[1] <= 0
            ):
                entry.result = BatchDetectionItem(
                    camera_id=req.camera_id,
                    frame_seq=req.frame_seq,
                    status=BackendStatus.ERROR,
                    error="Invalid BGR frame shape",
                    backend_name=self.backend.backend_name,
                )
                entry.done_event.set()
                continue

            valid_entries.append(entry)
            valid_frames.append(req.frame_bgr)
            valid_confs.append(req.conf_thresh)
            valid_ious.append(req.iou_thresh)
            valid_mdets.append(req.max_det)

        if not valid_entries:
            return

        try:
            outputs = self.backend.infer_batch(
                valid_frames,
                valid_confs,
                iou_thresholds=valid_ious,
                max_dets=valid_mdets,
            )
            if len(outputs) != len(valid_entries):
                raise RuntimeError(
                    f"Backend returned {len(outputs)} outputs for {len(valid_entries)} requests"
                )
            for entry, dets in zip(valid_entries, outputs):
                entry.result = BatchDetectionItem(
                    camera_id=entry.request.camera_id,
                    frame_seq=entry.request.frame_seq,
                    status=BackendStatus.OK,
                    detections=tuple(dets),
                    backend_name=self.backend.backend_name,
                )
                entry.done_event.set()
        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {exc}"
            for entry in valid_entries:
                entry.result = BatchDetectionItem(
                    camera_id=entry.request.camera_id,
                    frame_seq=entry.request.frame_seq,
                    status=BackendStatus.ERROR,
                    error=err_msg,
                    backend_name=self.backend.backend_name,
                )
                entry.done_event.set()
