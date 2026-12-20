"""Executable OpenVINO Shared-Batch and TensorRT Native backends for FireWatch (V10.4).

Implements:
- Uniform BatchInferenceBackend contract with reference-counted safe shutdown
  (never frees native resources while a worker is mid-inference).
- Exact LetterBox(640x640, auto=False, pad=114) preprocessing (with optional C++ SIMD
  fast_blob mode), BGR->RGB NCHW float32/255, class-wise greedy NMS, and coordinate
  restoration back to original frame dimensions.
- OpenVINOSharedBatchBackend (real openvino.Core, preallocated shared input tensor with
  shared_memory=True, immutable copy before unlocking, supports batch 1..max_batch).
- TensorRTNativeBatchBackend (real TensorRT 11 execute_async_v3, strict single-stream
  H2D -> execute_async_v3 -> D2H -> event/stream synchronize chain using pinned host
  buffers to eliminate cross-stream races and stale buffer bleed, full multi-output
  tensor binding, optimization profile & dynamic-batch handling, mandatory checkpoint
  SHA-256 binding in official deployment).
- MicroBatchBackendScheduler (bounded queue with explicit backpressure policies,
  camera generation/session ID invalidating both queued AND in-flight results on
  cancel/reconnect even when frame_seq resets, pre- and post-inference timeout checks,
  mid-batch error isolation, thread-safe concurrent shutdown, full telemetry counters).
- Strict NO SILENT FALLBACK policy across all backends.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Tuple

import cv2
import numpy as np


DEFAULT_CLASS_NAMES: Dict[int, str] = {0: "smoke", 1: "fire"}
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


class BackendStatus(str, Enum):
    OK = "ok"
    ERROR = "error"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    OVERFLOW = "overflow"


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
    camera_generation: Optional[int] = None


@dataclass(frozen=True)
class BatchDetectionItem:
    camera_id: str
    frame_seq: int
    status: BackendStatus
    detections: Tuple[Dict[str, Any], ...] = ()
    error: Optional[str] = None
    backend_name: str = ""
    camera_generation: int = 0
    latency_ms: float = 0.0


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
    *,
    require_checkpoint_binding: bool = True,
) -> EngineCompatibilitySpec:
    """Fail-closed verification that a TensorRT engine matches target GPU, runtime, SHA-256, and checkpoint."""
    if not engine_path.exists():
        raise FileNotFoundError(f"TensorRT engine not found: {engine_path}")
    if not meta_path.exists():
        raise FileNotFoundError(
            f"TensorRT sidecar metadata missing (refusing unverified engine): {meta_path}"
        )

    raw = json.loads(meta_path.read_text(encoding="utf-8"))
    spec = EngineCompatibilitySpec(**raw)

    if not _SHA256_RE.match(spec.checkpoint_sha256 or ""):
        raise RuntimeError(
            f"TensorRT engine metadata has invalid checkpoint_sha256: {spec.checkpoint_sha256!r}"
        )
    if require_checkpoint_binding and not expected_checkpoint_sha256:
        raise RuntimeError(
            "Official TensorRT deployment requires explicit expected_checkpoint_sha256 binding"
        )

    actual_sha = compute_file_sha256(engine_path)
    if actual_sha.lower() != spec.engine_sha256.lower():
        raise RuntimeError(
            f"TensorRT engine SHA-256 mismatch: expected={spec.engine_sha256}, actual={actual_sha}"
        )
    if expected_checkpoint_sha256 and spec.checkpoint_sha256.lower() != expected_checkpoint_sha256.lower():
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
    *,
    fast_blob: bool = False,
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
    if fast_blob:
        chw = cv2.dnn.blobFromImage(padded, scalefactor=1.0 / 255.0, swapRB=True, crop=False)[0]
    else:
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

    half_w = boxes_xywh[:, 2] * 0.5
    half_h = boxes_xywh[:, 3] * 0.5
    x1 = boxes_xywh[:, 0] - half_w
    y1 = boxes_xywh[:, 1] - half_h
    x2 = boxes_xywh[:, 0] + half_w
    y2 = boxes_xywh[:, 1] + half_h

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

    def infer_preprocessed_batch(
        self,
        chws: List[np.ndarray],
        metas: List[LetterboxMeta],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        """Optional fast path when caller threads already computed letterbox_bgr."""
        if not chws:
            return []
        if not (len(chws) == len(metas) == len(conf_thresholds) == len(iou_thresholds) == len(max_dets)):
            raise ValueError("Preprocessed batch parameter lengths must match")
        if len(chws) > self.max_batch:
            raise ValueError(f"Batch size {len(chws)} exceeds max_batch={self.max_batch}")
        self._enter_call()
        try:
            return self._infer_preprocessed_impl(chws, metas, conf_thresholds, iou_thresholds, max_dets)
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

    def _infer_preprocessed_impl(
        self,
        chws: List[np.ndarray],
        metas: List[LetterboxMeta],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        """Default fallback for custom test subclasses implementing only _infer_batch_impl."""
        raise NotImplementedError

    def supports_preprocessed_input(self) -> bool:
        return False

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
    """Real OpenVINO CPU backend reusing a single InferRequest + preallocated shared tensor."""

    def __init__(
        self,
        xml_path: Path,
        max_batch: int = 4,
        imgsz: int = 640,
        num_threads: int = 0,
        num_streams: int = 1,
        performance_hint: str = "LATENCY",
        fast_letterbox: bool = False,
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
        self._fast_letterbox = bool(fast_letterbox)
        self._class_names = dict(class_names or DEFAULT_CLASS_NAMES)
        self._infer_lock = threading.Lock()

        core = ov.Core()
        model = core.read_model(str(xml_path))
        if len(model.inputs) != 1:
            raise RuntimeError(f"Expected 1 OpenVINO input tensor, got {len(model.inputs)}")
        pshape = model.inputs[0].partial_shape
        if pshape.rank.is_dynamic or pshape.rank.get_length() != 4:
            raise RuntimeError(f"Expected 4D OpenVINO input shape, got {pshape}")
        if pshape[1].is_dynamic or pshape[1].get_length() != 3:
            raise RuntimeError(f"Expected 3-channel RGB input, got {pshape}")
        if pshape[2].is_dynamic or pshape[3].is_dynamic:
            raise RuntimeError(f"Dynamic spatial shapes are unsupported in OpenVINO backend: {pshape}")

        self.fixed_imgsz = int(pshape[2].get_length())
        if int(pshape[3].get_length()) != self.fixed_imgsz:
            raise RuntimeError(f"Square input required, got {pshape}")

        if pshape[0].is_dynamic:
            # Reshape dynamic batch IR explicitly to fixed max_batch for zero-allocation shared tensor
            self._engine_batch = max(1, int(max_batch))
            model.reshape([self._engine_batch, 3, self.fixed_imgsz, self.fixed_imgsz])
        else:
            self._engine_batch = int(pshape[0].get_length())

        self.max_batch = min(max(1, int(max_batch)), self._engine_batch)
        self.backend_name = "openvino_cpu_shared_batch"
        self.device_target = "CPU"

        n_slots = max(1, int(num_streams))
        ov_config: Dict[str, Any] = {
            "PERFORMANCE_HINT": str(performance_hint),
            "NUM_STREAMS": n_slots,
        }
        if int(num_threads) > 0:
            ov_config["INFERENCE_NUM_THREADS"] = int(num_threads)

        self._compiled_model = core.compile_model(model, "CPU", ov_config)
        self._slot_cond = threading.Condition(self._infer_lock)
        self._slots: Deque[Tuple[Any, np.ndarray]] = deque()
        for _ in range(n_slots):
            req = self._compiled_model.create_infer_request()
            buf = np.zeros(
                (self._engine_batch, 3, self.fixed_imgsz, self.fixed_imgsz), dtype=np.float32
            )
            self._slots.append((req, buf))

    def _acquire_slot(self) -> Tuple[Any, np.ndarray]:
        with self._slot_cond:
            while not self._slots:
                self._slot_cond.wait(timeout=0.05)
            return self._slots.popleft()

    def _release_slot(self, slot: Tuple[Any, np.ndarray]) -> None:
        with self._slot_cond:
            if self._compiled_model is not None:
                self._slots.append(slot)
            self._slot_cond.notify()

    def supports_preprocessed_input(self) -> bool:
        return True

    def infer_raw_tensor(self, chw_batch: np.ndarray) -> np.ndarray:
        """Run raw float32 NCHW tensor through shared InferRequest and return an independent copy."""
        self._enter_call()
        try:
            arr = np.asarray(chw_batch, dtype=np.float32)
            if (
                arr.ndim != 4
                or arr.shape[0] < 1
                or arr.shape[0] > self._engine_batch
                or arr.shape[1:] != (3, self.fixed_imgsz, self.fixed_imgsz)
            ):
                raise ValueError(
                    f"Expected (1..{self._engine_batch}, 3, {self.fixed_imgsz}, {self.fixed_imgsz}), got {arr.shape}"
                )
            b = int(arr.shape[0])
            slot = self._acquire_slot()
            try:
                req, buf = slot
                buf[:b] = arr
                if b < self._engine_batch:
                    buf[b:] = 0.0
                res = req.infer({0: buf}, share_inputs=True, share_outputs=True)
                raw_out = np.asarray(next(iter(res.values())))[:b].copy()
            finally:
                self._release_slot(slot)
            return raw_out
        finally:
            self._exit_call()

    def _infer_preprocessed_impl(
        self,
        chws: List[np.ndarray],
        metas: List[LetterboxMeta],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        b = len(chws)
        slot = self._acquire_slot()
        try:
            req, buf = slot
            for i, chw in enumerate(chws):
                buf[i] = chw
            if b < self._engine_batch:
                buf[b:] = 0.0
            res = req.infer({0: buf}, share_inputs=True, share_outputs=True)
            raw_out = np.asarray(next(iter(res.values())))[:b].copy()
        finally:
            self._release_slot(slot)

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

    def _infer_batch_impl(
        self,
        frames_bgr: List[np.ndarray],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        metas: List[LetterboxMeta] = []
        chws: List[np.ndarray] = []
        for frame in frames_bgr:
            chw, meta = letterbox_bgr(
                frame, target_size=self.fixed_imgsz, fast_blob=self._fast_letterbox
            )
            chws.append(chw)
            metas.append(meta)
        return self._infer_preprocessed_impl(chws, metas, conf_thresholds, iou_thresholds, max_dets)

    def _release_resources(self) -> None:
        with self._slot_cond:
            self._slots.clear()
            self._compiled_model = None
            self._slot_cond.notify_all()


class TensorRTNativeBatchBackend(BatchInferenceBackend):
    """Real TensorRT 11 native CUDA backend with race-free single-stream execution.

    CUDA Stream Safety Invariants:
    1. Dedicated non-default CUDA stream (`self._stream`) + CUDA events (`_h2d_event`,
       `_infer_event`, `_d2h_event`) on explicit `cuda:{device_index}`.
    2. Page-locked (`pin_memory=True`) host staging buffers (`_h_input_pinned`, `_h_output_pinned`)
       with explicit zeroing of unused batch slots and output slots before every launch.
    3. H2D async copy, `context.execute_async_v3(self._stream.cuda_stream)`, and D2H async copy
       are all enqueued onto THE EXACT SAME `self._stream`, guaranteeing strict FIFO dependency
       ordering without default-stream races.
    4. `self._d2h_event.synchronize()` + `self._stream.synchronize()` complete BEFORE CPU reads
       `_h_output_pinned`, and outputs are copied into independent float32 numpy arrays BEFORE
       releasing `self._infer_lock`.
    5. All engine output tensors (including auxiliary multi-scale YOLO heads) are bound to
       valid CUDA buffers; supports both static batch and dynamic batch optimization profiles
       (while explicitly rejecting dynamic spatial dimensions).
    """

    def __init__(
        self,
        engine_path: Path,
        meta_path: Path,
        expected_checkpoint_sha256: Optional[str] = None,
        *,
        require_checkpoint_binding: bool = True,
        device_index: int = 0,
        profile_index: int = 0,
        fast_letterbox: bool = False,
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
        if device_index < 0 or device_index >= torch.cuda.device_count():
            raise RuntimeError(
                f"Invalid CUDA device_index={device_index} (device_count={torch.cuda.device_count()})"
            )

        self._device = torch.device("cuda", int(device_index))
        gpu_name = torch.cuda.get_device_name(self._device)
        cc_major, cc_minor = torch.cuda.get_device_capability(self._device)
        self.spec = verify_tensorrt_engine_binding(
            engine_path=Path(engine_path),
            meta_path=Path(meta_path),
            runtime_gpu_name=gpu_name,
            runtime_compute_cap=f"{cc_major}.{cc_minor}",
            runtime_trt_version=str(trt.__version__),
            expected_checkpoint_sha256=expected_checkpoint_sha256,
            require_checkpoint_binding=require_checkpoint_binding,
        )

        self._trt = trt
        self._torch = torch
        self._fast_letterbox = bool(fast_letterbox)
        self._class_names = dict(class_names or DEFAULT_CLASS_NAMES)
        self._infer_lock = threading.Lock()
        self.backend_name = f"tensorrt_{self.spec.precision}_native"
        self._stream_failed = False
        self.device_target = f"CUDA:{device_index}:{gpu_name}"
        self.fixed_imgsz = int(self.spec.imgsz)

        trt_to_torch_dtype = {
            trt.DataType.FLOAT: torch.float32,
            trt.DataType.HALF: torch.float16,
        }

        with torch.cuda.device(self._device):
            logger = trt.Logger(trt.Logger.WARNING)
            self._runtime = trt.Runtime(logger)
            self._engine = self._runtime.deserialize_cuda_engine(Path(engine_path).read_bytes())
            if self._engine is None:
                raise RuntimeError(f"Failed to deserialize TensorRT engine: {engine_path}")

            num_profiles = int(self._engine.num_optimization_profiles)
            if num_profiles < 1 or profile_index < 0 or profile_index >= num_profiles:
                raise RuntimeError(
                    f"Invalid TensorRT optimization profile_index={profile_index} "
                    f"(num_optimization_profiles={num_profiles})"
                )
            self._profile_index = int(profile_index)

            self._context = self._engine.create_execution_context()
            if self._context is None:
                raise RuntimeError("Failed to create TensorRT execution context")

            self._stream = torch.cuda.Stream(device=self._device)
            self._h2d_event = torch.cuda.Event()
            self._infer_event = torch.cuda.Event()
            self._d2h_event = torch.cuda.Event()

            if num_profiles > 1 or self._profile_index != 0:
                if not self._context.set_optimization_profile_async(
                    self._profile_index, int(self._stream.cuda_stream)
                ):
                    raise RuntimeError(
                        f"Failed to activate TensorRT optimization profile {self._profile_index}"
                    )
                self._stream.synchronize()

            inputs: List[str] = []
            outputs: List[str] = []
            for idx in range(self._engine.num_io_tensors):
                tname = self._engine.get_tensor_name(idx)
                mode = self._engine.get_tensor_mode(tname)
                if mode == trt.TensorIOMode.INPUT:
                    inputs.append(tname)
                elif mode == trt.TensorIOMode.OUTPUT:
                    outputs.append(tname)

            if len(inputs) != 1:
                raise RuntimeError(
                    f"TensorRT engine must have exactly 1 INPUT tensor, found {len(inputs)}: {inputs}"
                )
            if not outputs:
                raise RuntimeError("TensorRT engine has 0 OUTPUT tensors")

            self._input_name = inputs[0]
            in_trt_dtype = self._engine.get_tensor_dtype(self._input_name)
            if in_trt_dtype not in trt_to_torch_dtype:
                raise RuntimeError(f"Unsupported TensorRT input dtype: {in_trt_dtype}")
            self._in_dtype = trt_to_torch_dtype[in_trt_dtype]

            raw_in_shape = tuple(int(x) for x in self._engine.get_tensor_shape(self._input_name))
            if len(raw_in_shape) != 4:
                raise RuntimeError(f"Expected 4D NCHW TensorRT input, got shape {raw_in_shape}")
            if raw_in_shape[1] != 3:
                raise RuntimeError(f"Expected 3-channel TensorRT input, got shape {raw_in_shape}")
            if raw_in_shape[2] <= 0 or raw_in_shape[3] <= 0:
                raise RuntimeError(
                    f"Dynamic spatial dimensions are unsupported in TensorRTNativeBatchBackend: {raw_in_shape}"
                )
            if raw_in_shape[2] != self.fixed_imgsz or raw_in_shape[3] != self.fixed_imgsz:
                raise RuntimeError(
                    f"TensorRT input spatial size {raw_in_shape[2:]} != spec.imgsz {self.fixed_imgsz}"
                )

            if raw_in_shape[0] == -1:
                self._is_dynamic_batch = True
                min_s, _opt_s, max_s = self._engine.get_tensor_profile_shape(
                    self._input_name, self._profile_index
                )
                self._min_batch = int(min_s[0])
                self._engine_batch = int(max_s[0])
                if self._min_batch < 1 or self._engine_batch < 1:
                    raise RuntimeError(
                        f"Invalid dynamic batch profile bounds: min={min_s}, max={max_s}"
                    )
                if not self._context.set_input_shape(
                    self._input_name,
                    (self._engine_batch, 3, self.fixed_imgsz, self.fixed_imgsz),
                ):
                    raise RuntimeError("Failed to set initial max input shape on dynamic TensorRT context")
            elif raw_in_shape[0] > 0:
                self._is_dynamic_batch = False
                self._min_batch = int(raw_in_shape[0])
                self._engine_batch = int(raw_in_shape[0])
            else:
                raise RuntimeError(f"Invalid TensorRT input batch dimension: {raw_in_shape}")

            if int(self.spec.max_batch) > self._engine_batch:
                raise RuntimeError(
                    f"spec.max_batch ({self.spec.max_batch}) exceeds engine max batch ({self._engine_batch})"
                )
            self.max_batch = min(max(1, int(self.spec.max_batch)), self._engine_batch)

            # Resolve all output shapes at max batch and select unique primary detection tensor
            self._d_outputs: Dict[str, Any] = {}
            det_candidates: List[str] = []
            for oname in outputs:
                odtype_trt = self._engine.get_tensor_dtype(oname)
                if odtype_trt not in trt_to_torch_dtype:
                    raise RuntimeError(f"Unsupported TensorRT output dtype for {oname}: {odtype_trt}")
                oshape = tuple(int(x) for x in self._context.get_tensor_shape(oname))
                if any(d <= 0 for d in oshape):
                    raise RuntimeError(
                        f"Unresolved dynamic output tensor shape for {oname}: {oshape}"
                    )
                buf = torch.zeros(oshape, dtype=trt_to_torch_dtype[odtype_trt], device=self._device)
                self._d_outputs[oname] = buf
                if len(oshape) == 3 and oshape[0] == self._engine_batch and 5 <= oshape[1] < oshape[2]:
                    det_candidates.append(oname)

            if "output0" in det_candidates:
                self._det_output_name = "output0"
            elif len(det_candidates) == 1:
                self._det_output_name = det_candidates[0]
            else:
                raise RuntimeError(
                    f"Could not uniquely identify primary 3D detection output tensor among "
                    f"outputs={outputs}, candidates={det_candidates}"
                )

            self._d_det_output = self._d_outputs[self._det_output_name]
            self._out_dtype = self._d_det_output.dtype
            det_out_shape = tuple(int(x) for x in self._d_det_output.shape)

            self._d_input = torch.zeros(
                (self._engine_batch, 3, self.fixed_imgsz, self.fixed_imgsz),
                dtype=self._in_dtype,
                device=self._device,
            )
            self._h_input_pinned = torch.zeros(
                (self._engine_batch, 3, self.fixed_imgsz, self.fixed_imgsz),
                dtype=self._in_dtype,
                pin_memory=True,
            )
            self._h_output_pinned = torch.zeros(
                det_out_shape,
                dtype=self._out_dtype,
                pin_memory=True,
            )

            if not self._context.set_tensor_address(self._input_name, int(self._d_input.data_ptr())):
                raise RuntimeError(f"Failed to bind TensorRT input tensor {self._input_name}")
            for oname, obuf in self._d_outputs.items():
                if not self._context.set_tensor_address(oname, int(obuf.data_ptr())):
                    raise RuntimeError(f"Failed to bind TensorRT output tensor {oname}")

    def supports_preprocessed_input(self) -> bool:
        return True

    def _execute_locked(self, b: int) -> np.ndarray:
        """Execute strictly ordered H2D -> TRT -> D2H on self._stream under self._infer_lock."""
        exec_b = max(self._min_batch, b) if self._is_dynamic_batch else self._engine_batch
        if b < exec_b:
            self._h_input_pinned[b:exec_b].zero_()
        # Clear output staging slots before launch so stale output can never survive
        self._h_output_pinned[:exec_b].zero_()

        try:
            with self._torch.cuda.device(self._device), self._torch.cuda.stream(self._stream):
                if self._is_dynamic_batch and not self._context.set_input_shape(
                    self._input_name, (exec_b, 3, self.fixed_imgsz, self.fixed_imgsz)
                ):
                    raise RuntimeError(f"Failed to set dynamic input batch={exec_b}")
                self._d_input[:exec_b].copy_(self._h_input_pinned[:exec_b], non_blocking=True)
                self._h2d_event.record(self._stream)
                if not self._context.execute_async_v3(int(self._stream.cuda_stream)):
                    raise RuntimeError("TensorRT execute_async_v3 returned False")
                self._infer_event.record(self._stream)
                self._h_output_pinned[:b].copy_(self._d_det_output[:b], non_blocking=True)
                self._d2h_event.record(self._stream)
        finally:
            # A failed launch can leave H2D work queued. Drain before releasing the
            # lock so another call cannot overwrite the pinned staging buffers.
            try:
                self._stream.synchronize()
            except Exception:
                self._stream_failed = True
                raise
        return self._h_output_pinned[:b].float().numpy().copy()

    def infer_raw_tensor(self, chw_batch: np.ndarray) -> np.ndarray:
        """Run raw float32 NCHW tensor (1..max_batch) on TensorRT and return independent float32 copy."""
        self._enter_call()
        try:
            arr = np.asarray(chw_batch, dtype=np.float32)
            if (
                arr.ndim != 4
                or arr.shape[0] < 1
                or arr.shape[0] > self.max_batch
                or arr.shape[1:] != (3, self.fixed_imgsz, self.fixed_imgsz)
            ):
                raise ValueError(
                    f"Expected (1..{self.max_batch}, 3, {self.fixed_imgsz}, {self.fixed_imgsz}), got {arr.shape}"
                )
            b = int(arr.shape[0])
            src_t = self._torch.from_numpy(np.ascontiguousarray(arr))
            with self._infer_lock:
                if self._stream_failed:
                    raise RuntimeError("TensorRT CUDA stream synchronization failed; recreate the backend")
                self._h_input_pinned[:b].copy_(src_t.to(dtype=self._in_dtype), non_blocking=False)
                return self._execute_locked(b)
        finally:
            self._exit_call()

    def _infer_preprocessed_impl(
        self,
        chws: List[np.ndarray],
        metas: List[LetterboxMeta],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        b = len(chws)
        with self._infer_lock:
            if self._stream_failed:
                raise RuntimeError("TensorRT CUDA stream synchronization failed; recreate the backend")
            for i, chw in enumerate(chws):
                src_t = self._torch.from_numpy(np.ascontiguousarray(chw))
                self._h_input_pinned[i].copy_(src_t.to(dtype=self._in_dtype), non_blocking=False)
            raw_out = self._execute_locked(b)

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

    def _infer_batch_impl(
        self,
        frames_bgr: List[np.ndarray],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        metas: List[LetterboxMeta] = []
        chws: List[np.ndarray] = []
        for frame in frames_bgr:
            chw, meta = letterbox_bgr(
                frame, target_size=self.fixed_imgsz, fast_blob=self._fast_letterbox
            )
            chws.append(chw)
            metas.append(meta)
        return self._infer_preprocessed_impl(chws, metas, conf_thresholds, iou_thresholds, max_dets)

    def _release_resources(self) -> None:
        with self._infer_lock:
            if getattr(self, "_stream", None) is not None:
                try:
                    self._stream.synchronize()
                except Exception:
                    pass
            self._context = None
            self._engine = None
            self._runtime = None
            self._d_outputs = {}
            self._d_det_output = None
            self._d_input = None
            self._h_input_pinned = None
            self._h_output_pinned = None
            self._h2d_event = None
            self._infer_event = None
            self._d2h_event = None
            self._stream = None


@dataclass(eq=False)
class _QueuedEntry:
    request: BatchRequest
    submitted_generation: int
    enqueue_ts: float
    deadline: float
    preprocessed_chw: Optional[np.ndarray] = None
    letterbox_meta: Optional[LetterboxMeta] = None
    done_event: threading.Event = field(default_factory=threading.Event)
    result: Optional[BatchDetectionItem] = None


class BatchFuture:
    """Lightweight handle returned by MicroBatchBackendScheduler.submit_async()."""

    def __init__(
        self,
        scheduler: "MicroBatchBackendScheduler",
        entry: Optional[_QueuedEntry] = None,
        immediate: Optional[BatchDetectionItem] = None,
    ) -> None:
        self._scheduler = scheduler
        self._entry = entry
        self._immediate = immediate

    def done(self) -> bool:
        if self._immediate is not None:
            return True
        assert self._entry is not None
        return self._entry.done_event.is_set()

    def result(self) -> BatchDetectionItem:
        if self._immediate is not None:
            return self._immediate
        assert self._entry is not None
        return self._scheduler._await_entry(self._entry)


class MicroBatchBackendScheduler:
    """Thread-safe bounded micro-batch scheduler wrapping any BatchInferenceBackend.

    Safety Guarantees:
    - Bounded queue (`max_queue_size`) with explicit `overflow_policy` (`"reject_new"` or
      `"drop_oldest_per_camera"`).
    - Monotonic per-camera generation/session ID (`camera_generation`): `cancel_camera()` and
      `reconnect_camera()` bump the camera's generation so BOTH queued AND currently in-flight
      inferences from the old session are invalidated before returning, preventing stale boxes
      from entering ByteTrack or TemporalVerifier even if `frame_seq` resets to 0/1.
    - Pre-inference AND post-inference timeout validation (`timeout_before_infer_count`,
      `timeout_during_infer_count`).
    - Parallel caller-thread letterbox preprocessing when `preprocess_on_submit=True` and
      backend supports preprocessed inputs.
    - Idempotent, concurrency-safe `shutdown()` that drains the worker thread before closing
      the underlying backend.
    """

    VALID_OVERFLOW_POLICIES = {"reject_new", "drop_oldest_per_camera"}

    def __init__(
        self,
        backend: BatchInferenceBackend,
        max_batch_wait_ms: float = 4.0,
        max_queue_size: int = 32,
        overflow_policy: str = "reject_new",
        preprocess_on_submit: bool = True,
        fast_letterbox: bool = False,
        num_workers: int = 1,
    ) -> None:
        if int(max_queue_size) < 1:
            raise ValueError(f"max_queue_size must be >= 1, got {max_queue_size}")
        if int(num_workers) < 1:
            raise ValueError(f"num_workers must be >= 1, got {num_workers}")
        if overflow_policy not in self.VALID_OVERFLOW_POLICIES:
            raise ValueError(
                f"Invalid overflow_policy={overflow_policy!r}; expected one of {self.VALID_OVERFLOW_POLICIES}"
            )

        self.backend = backend
        self.max_batch_wait_sec = max(0.0, float(max_batch_wait_ms) / 1000.0)
        self.max_queue_size = int(max_queue_size)
        self.overflow_policy = overflow_policy
        self.preprocess_on_submit = bool(preprocess_on_submit and backend.supports_preprocessed_input())
        self.fast_letterbox = bool(fast_letterbox)
        self.num_workers = int(num_workers)

        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._shutdown_lock = threading.Lock()
        self._queue: Deque[_QueuedEntry] = deque()
        self._camera_generations: Dict[str, int] = {}
        self._stop_requested = False
        self._shutdown_complete = False

        # Telemetry counters (protected by self._lock)
        self._submitted_total = 0
        self._completed_ok = 0
        self._queue_overflow_count = 0
        self._dropped_frames_count = 0
        self._timeout_before_infer_count = 0
        self._timeout_during_infer_count = 0
        self._cancelled_queued_count = 0
        self._cancelled_inflight_count = 0
        self._error_count = 0
        self._high_water_queue_depth = 0

        self._workers = [
            threading.Thread(
                target=self._worker_loop,
                name=f"fw-microbatch-{backend.backend_name}-{idx}",
                daemon=True,
            )
            for idx in range(self.num_workers)
        ]
        for w in self._workers:
            w.start()

    def get_camera_generation(self, camera_id: str) -> int:
        with self._lock:
            return int(self._camera_generations.get(camera_id, 0))

    def get_metrics(self) -> Dict[str, int]:
        with self._lock:
            return {
                "submitted_total": self._submitted_total,
                "completed_ok": self._completed_ok,
                "queue_overflow_count": self._queue_overflow_count,
                "dropped_frames_count": self._dropped_frames_count,
                "timeout_before_infer_count": self._timeout_before_infer_count,
                "timeout_during_infer_count": self._timeout_during_infer_count,
                "timeout_total": self._timeout_before_infer_count + self._timeout_during_infer_count,
                "cancelled_queued_count": self._cancelled_queued_count,
                "cancelled_inflight_count": self._cancelled_inflight_count,
                "cancelled_total": self._cancelled_queued_count + self._cancelled_inflight_count,
                "error_count": self._error_count,
                "current_queue_depth": len(self._queue),
                "high_water_queue_depth": self._high_water_queue_depth,
                "max_queue_size": self.max_queue_size,
            }

    def _validate_frame_shape(self, frame: Any) -> bool:
        return (
            isinstance(frame, np.ndarray)
            and frame.ndim == 3
            and frame.shape[2] == 3
            and frame.shape[0] > 0
            and frame.shape[1] > 0
        )

    def submit(self, request: BatchRequest) -> BatchDetectionItem:
        return self.submit_async(request).result()

    def submit_async(self, request: BatchRequest) -> BatchFuture:
        t_start = time.monotonic()
        request = replace(request)
        timeout_sec = max(0.001, float(request.timeout_sec))
        deadline = t_start + timeout_sec
        with self._lock:
            generation_at_submit = self._camera_generations.get(request.camera_id, 0)
        submitted_generation = (generation_at_submit if request.camera_generation is None
                                else int(request.camera_generation))

        # Quick pre-checks before touching shared lock
        if not self._validate_frame_shape(request.frame_bgr):
            with self._lock:
                self._submitted_total += 1
                self._error_count += 1
                gen = int(self._camera_generations.get(request.camera_id, 0))
            return BatchFuture(
                self,
                immediate=BatchDetectionItem(
                    camera_id=request.camera_id,
                    frame_seq=request.frame_seq,
                    status=BackendStatus.ERROR,
                    error="Invalid BGR frame shape",
                    backend_name=self.backend.backend_name,
                    camera_generation=gen,
                    latency_ms=(time.monotonic() - t_start) * 1000.0,
                ),
            )

        pre_chw: Optional[np.ndarray] = None
        pre_meta: Optional[LetterboxMeta] = None
        if self.preprocess_on_submit:
            if request.cancel_event is not None and request.cancel_event.is_set():
                with self._lock:
                    self._submitted_total += 1
                    self._cancelled_queued_count += 1
                    self._dropped_frames_count += 1
                    gen = int(self._camera_generations.get(request.camera_id, 0))
                return BatchFuture(
                    self,
                    immediate=BatchDetectionItem(
                        camera_id=request.camera_id,
                        frame_seq=request.frame_seq,
                        status=BackendStatus.CANCELLED,
                        error="Cancelled before submit",
                        backend_name=self.backend.backend_name,
                        camera_generation=gen,
                        latency_ms=(time.monotonic() - t_start) * 1000.0,
                    ),
                )
            pre_chw, pre_meta = letterbox_bgr(
                request.frame_bgr,
                target_size=self.backend.fixed_imgsz,
                fast_blob=self.fast_letterbox,
            )
        else:
            # A capture loop may reuse its buffer as soon as submit_async returns.
            request = replace(request, frame_bgr=request.frame_bgr.copy())

        with self._cond:
            self._submitted_total += 1
            cur_gen = int(self._camera_generations.get(request.camera_id, 0))

            if self._stop_requested:
                self._cancelled_queued_count += 1
                self._dropped_frames_count += 1
                return BatchFuture(
                    self,
                    immediate=BatchDetectionItem(
                        camera_id=request.camera_id,
                        frame_seq=request.frame_seq,
                        status=BackendStatus.CANCELLED,
                        error="Scheduler is shutting down",
                        backend_name=self.backend.backend_name,
                        camera_generation=cur_gen,
                        latency_ms=(time.monotonic() - t_start) * 1000.0,
                    ),
                )

            if request.cancel_event is not None and request.cancel_event.is_set():
                self._cancelled_queued_count += 1
                self._dropped_frames_count += 1
                return BatchFuture(
                    self,
                    immediate=BatchDetectionItem(
                        camera_id=request.camera_id,
                        frame_seq=request.frame_seq,
                        status=BackendStatus.CANCELLED,
                        error="Request cancel_event set",
                        backend_name=self.backend.backend_name,
                        camera_generation=cur_gen,
                        latency_ms=(time.monotonic() - t_start) * 1000.0,
                    ),
                )

            if submitted_generation != cur_gen:
                self._cancelled_queued_count += 1
                self._dropped_frames_count += 1
                return BatchFuture(
                    self,
                    immediate=BatchDetectionItem(
                        camera_id=request.camera_id,
                        frame_seq=request.frame_seq,
                        status=BackendStatus.CANCELLED,
                        error=(
                            f"Stale camera_generation={submitted_generation} "
                            f"(active={cur_gen})"
                        ),
                        backend_name=self.backend.backend_name,
                        camera_generation=submitted_generation,
                        latency_ms=(time.monotonic() - t_start) * 1000.0,
                    ),
                )

            if time.monotonic() >= deadline:
                self._timeout_before_infer_count += 1
                self._dropped_frames_count += 1
                return BatchFuture(
                    self,
                    immediate=BatchDetectionItem(
                        camera_id=request.camera_id,
                        frame_seq=request.frame_seq,
                        status=BackendStatus.TIMEOUT,
                        error="Timed out before enqueue",
                        backend_name=self.backend.backend_name,
                        camera_generation=cur_gen,
                        latency_ms=(time.monotonic() - t_start) * 1000.0,
                    ),
                )

            if len(self._queue) >= self.max_queue_size:
                if self.overflow_policy == "drop_oldest_per_camera":
                    evicted: Optional[_QueuedEntry] = None
                    for idx, q_entry in enumerate(self._queue):
                        if q_entry.request.camera_id == request.camera_id:
                            evicted = q_entry
                            del self._queue[idx]
                            break
                    if evicted is None:
                        self._queue_overflow_count += 1
                        self._dropped_frames_count += 1
                        return BatchFuture(
                            self,
                            immediate=BatchDetectionItem(
                                camera_id=request.camera_id,
                                frame_seq=request.frame_seq,
                                status=BackendStatus.OVERFLOW,
                                error=f"Queue full (max_queue_size={self.max_queue_size})",
                                backend_name=self.backend.backend_name,
                                camera_generation=cur_gen,
                                latency_ms=(time.monotonic() - t_start) * 1000.0,
                            ),
                        )
                    self._queue_overflow_count += 1
                    self._dropped_frames_count += 1
                    evicted.result = BatchDetectionItem(
                        camera_id=evicted.request.camera_id,
                        frame_seq=evicted.request.frame_seq,
                        status=BackendStatus.OVERFLOW,
                        error="Evicted oldest queued frame for same camera due to backpressure",
                        backend_name=self.backend.backend_name,
                        camera_generation=evicted.submitted_generation,
                        latency_ms=(time.monotonic() - evicted.enqueue_ts) * 1000.0,
                    )
                    evicted.done_event.set()
                else:
                    self._queue_overflow_count += 1
                    self._dropped_frames_count += 1
                    return BatchFuture(
                        self,
                        immediate=BatchDetectionItem(
                            camera_id=request.camera_id,
                            frame_seq=request.frame_seq,
                            status=BackendStatus.OVERFLOW,
                            error=f"Queue full (max_queue_size={self.max_queue_size})",
                            backend_name=self.backend.backend_name,
                            camera_generation=cur_gen,
                            latency_ms=(time.monotonic() - t_start) * 1000.0,
                        ),
                    )

            entry = _QueuedEntry(
                request=request,
                submitted_generation=cur_gen,
                enqueue_ts=t_start,
                deadline=deadline,
                preprocessed_chw=pre_chw,
                letterbox_meta=pre_meta,
            )
            self._queue.append(entry)
            if len(self._queue) > self._high_water_queue_depth:
                self._high_water_queue_depth = len(self._queue)
            self._cond.notify_all()
            return BatchFuture(self, entry=entry)

    def _await_entry(self, entry: _QueuedEntry) -> BatchDetectionItem:
        request = entry.request
        rem_wait = max(0.0005, entry.deadline - time.monotonic())
        finished = entry.done_event.wait(timeout=rem_wait)
        if not finished:
            with self._cond:
                if entry.result is not None:
                    return self._current_result_locked(entry)
                was_queued = False
                try:
                    self._queue.remove(entry)
                    was_queued = True
                except ValueError:
                    was_queued = False
                if was_queued:
                    self._timeout_before_infer_count += 1
                else:
                    self._timeout_during_infer_count += 1
                self._dropped_frames_count += 1
                entry.result = BatchDetectionItem(
                    camera_id=request.camera_id,
                    frame_seq=request.frame_seq,
                    status=BackendStatus.TIMEOUT,
                    error=f"Timed out after {request.timeout_sec:.3f}s",
                    backend_name=self.backend.backend_name,
                    camera_generation=entry.submitted_generation,
                    latency_ms=(time.monotonic() - entry.enqueue_ts) * 1000.0,
                )
                entry.done_event.set()
                return entry.result

        with self._lock:
            return self._current_result_locked(entry)

    def _current_result_locked(self, entry: _QueuedEntry) -> BatchDetectionItem:
        result = entry.result
        assert result is not None
        if (result.status == BackendStatus.OK and
                self._camera_generations.get(result.camera_id, 0) != entry.submitted_generation):
            self._completed_ok -= 1
            self._cancelled_inflight_count += 1
            self._dropped_frames_count += 1
            result = replace(result, status=BackendStatus.CANCELLED, detections=(),
                             error="Camera session changed before results were collected")
            entry.result = result
        return result

    def _invalidate_camera_locked(self, camera_id: str, reason: str) -> Tuple[int, int]:
        new_gen = int(self._camera_generations.get(camera_id, 0)) + 1
        self._camera_generations[camera_id] = new_gen
        cancelled = 0
        now = time.monotonic()
        kept: Deque[_QueuedEntry] = deque()
        while self._queue:
            entry = self._queue.popleft()
            if entry.request.camera_id == camera_id:
                self._cancelled_queued_count += 1
                self._dropped_frames_count += 1
                entry.result = BatchDetectionItem(
                    camera_id=entry.request.camera_id,
                    frame_seq=entry.request.frame_seq,
                    status=BackendStatus.CANCELLED,
                    error=reason,
                    backend_name=self.backend.backend_name,
                    camera_generation=entry.submitted_generation,
                    latency_ms=(now - entry.enqueue_ts) * 1000.0,
                )
                entry.done_event.set()
                cancelled += 1
            else:
                kept.append(entry)
        self._queue = kept
        return new_gen, cancelled

    def cancel_camera(self, camera_id: str) -> int:
        """Advance camera generation (invalidating in-flight results too) and cancel queued frames."""
        with self._cond:
            _new_gen, cancelled = self._invalidate_camera_locked(camera_id, "Camera cancelled")
            return cancelled

    def reconnect_camera(self, camera_id: str) -> int:
        """Bump camera session generation and purge stale frames; returns the new generation ID."""
        with self._cond:
            new_gen, _cancelled = self._invalidate_camera_locked(camera_id, "Camera reconnected")
            return new_gen

    def shutdown(self, timeout: float = 5.0) -> None:
        """Idempotent, thread-safe shutdown draining active worker before backend.close()."""
        with self._shutdown_lock:
            with self._cond:
                if self._shutdown_complete:
                    return
                self._stop_requested = True
                now = time.monotonic()
                while self._queue:
                    entry = self._queue.popleft()
                    self._cancelled_queued_count += 1
                    self._dropped_frames_count += 1
                    entry.result = BatchDetectionItem(
                        camera_id=entry.request.camera_id,
                        frame_seq=entry.request.frame_seq,
                        status=BackendStatus.CANCELLED,
                        error="Scheduler shutdown",
                        backend_name=self.backend.backend_name,
                        camera_generation=entry.submitted_generation,
                        latency_ms=(now - entry.enqueue_ts) * 1000.0,
                    )
                    entry.done_event.set()
                self._cond.notify_all()

            cur_t = threading.current_thread()
            for w in self._workers:
                if cur_t is not w:
                    w.join(timeout=timeout)
                    if w.is_alive():
                        raise TimeoutError("MicroBatchBackendScheduler worker did not stop in time")
            self.backend.close(timeout=timeout)
            with self._lock:
                self._shutdown_complete = True

    def _collect_batch(self) -> List[_QueuedEntry]:
        max_b = max(1, int(self.backend.max_batch))
        with self._cond:
            while not self._queue and not self._stop_requested:
                self._cond.wait(timeout=0.05)
            if self._stop_requested and not self._queue:
                return []

            first = self._queue.popleft()
            batch: List[_QueuedEntry] = [first]
            seen_cams = {first.request.camera_id}
            deadline = time.monotonic() + self.max_batch_wait_sec

            while len(batch) < max_b and not self._stop_requested:
                # Pass 1: prioritize queued entries from cameras not yet in this batch
                picked_distinct = False
                for idx, q_entry in enumerate(self._queue):
                    if q_entry.request.camera_id not in seen_cams:
                        del self._queue[idx]
                        batch.append(q_entry)
                        seen_cams.add(q_entry.request.camera_id)
                        picked_distinct = True
                        break
                if picked_distinct:
                    continue

                rem = deadline - time.monotonic()
                if rem > 0:
                    self._cond.wait(timeout=rem)
                    continue

                # Batch wait window expired: fill any remaining capacity FIFO
                while len(batch) < max_b and self._queue:
                    batch.append(self._queue.popleft())
                break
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
        valid_chws: List[np.ndarray] = []
        valid_metas: List[LetterboxMeta] = []
        valid_confs: List[float] = []
        valid_ious: List[float] = []
        valid_mdets: List[int] = []
        use_pre = self.preprocess_on_submit

        now = time.monotonic()
        with self._lock:
            for entry in batch:
                if entry.result is not None:
                    # Caller thread already finalized via wait-timeout
                    continue
                req = entry.request
                cur_gen = int(self._camera_generations.get(req.camera_id, 0))
                if self._stop_requested:
                    self._cancelled_queued_count += 1
                    self._dropped_frames_count += 1
                    entry.result = BatchDetectionItem(
                        camera_id=req.camera_id,
                        frame_seq=req.frame_seq,
                        status=BackendStatus.CANCELLED,
                        error="Scheduler stopping",
                        backend_name=self.backend.backend_name,
                        camera_generation=entry.submitted_generation,
                        latency_ms=(now - entry.enqueue_ts) * 1000.0,
                    )
                    entry.done_event.set()
                    continue
                if (req.cancel_event is not None and req.cancel_event.is_set()) or (
                    cur_gen != entry.submitted_generation
                ):
                    self._cancelled_queued_count += 1
                    self._dropped_frames_count += 1
                    entry.result = BatchDetectionItem(
                        camera_id=req.camera_id,
                        frame_seq=req.frame_seq,
                        status=BackendStatus.CANCELLED,
                        error="Cancelled or camera session invalidated before inference",
                        backend_name=self.backend.backend_name,
                        camera_generation=entry.submitted_generation,
                        latency_ms=(now - entry.enqueue_ts) * 1000.0,
                    )
                    entry.done_event.set()
                    continue
                if now >= entry.deadline:
                    self._timeout_before_infer_count += 1
                    self._dropped_frames_count += 1
                    entry.result = BatchDetectionItem(
                        camera_id=req.camera_id,
                        frame_seq=req.frame_seq,
                        status=BackendStatus.TIMEOUT,
                        error="Timed out in queue before inference",
                        backend_name=self.backend.backend_name,
                        camera_generation=entry.submitted_generation,
                        latency_ms=(now - entry.enqueue_ts) * 1000.0,
                    )
                    entry.done_event.set()
                    continue

                valid_entries.append(entry)
                if use_pre and entry.preprocessed_chw is not None and entry.letterbox_meta is not None:
                    valid_chws.append(entry.preprocessed_chw)
                    valid_metas.append(entry.letterbox_meta)
                else:
                    use_pre = False
                    valid_frames.append(req.frame_bgr)
                valid_confs.append(req.conf_thresh)
                valid_ious.append(req.iou_thresh)
                valid_mdets.append(req.max_det)

        if not valid_entries:
            return

        try:
            if use_pre:
                outputs = self.backend.infer_preprocessed_batch(
                    valid_chws,
                    valid_metas,
                    valid_confs,
                    valid_ious,
                    valid_mdets,
                )
            else:
                if not valid_frames:
                    valid_frames = [e.request.frame_bgr for e in valid_entries]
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

            done_ts = time.monotonic()
            with self._lock:
                for entry, dets in zip(valid_entries, outputs):
                    if entry.result is not None:
                        # Caller thread timed out while inference was running
                        continue
                    req = entry.request
                    cur_gen = int(self._camera_generations.get(req.camera_id, 0))
                    if cur_gen != entry.submitted_generation or (
                        req.cancel_event is not None and req.cancel_event.is_set()
                    ):
                        self._cancelled_inflight_count += 1
                        self._dropped_frames_count += 1
                        entry.result = BatchDetectionItem(
                            camera_id=req.camera_id,
                            frame_seq=req.frame_seq,
                            status=BackendStatus.CANCELLED,
                            detections=(),
                            error="Invalidated during in-flight inference by cancel/reconnect",
                            backend_name=self.backend.backend_name,
                            camera_generation=entry.submitted_generation,
                            latency_ms=(done_ts - entry.enqueue_ts) * 1000.0,
                        )
                    elif done_ts > entry.deadline:
                        self._timeout_during_infer_count += 1
                        self._dropped_frames_count += 1
                        entry.result = BatchDetectionItem(
                            camera_id=req.camera_id,
                            frame_seq=req.frame_seq,
                            status=BackendStatus.TIMEOUT,
                            detections=(),
                            error="Timed out during inference execution",
                            backend_name=self.backend.backend_name,
                            camera_generation=entry.submitted_generation,
                            latency_ms=(done_ts - entry.enqueue_ts) * 1000.0,
                        )
                    else:
                        self._completed_ok += 1
                        entry.result = BatchDetectionItem(
                            camera_id=req.camera_id,
                            frame_seq=req.frame_seq,
                            status=BackendStatus.OK,
                            detections=tuple(dets),
                            backend_name=self.backend.backend_name,
                            camera_generation=entry.submitted_generation,
                            latency_ms=(done_ts - entry.enqueue_ts) * 1000.0,
                        )
                    entry.done_event.set()
        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {exc}"
            done_ts = time.monotonic()
            with self._lock:
                for entry in valid_entries:
                    if entry.result is not None:
                        continue
                    self._error_count += 1
                    entry.result = BatchDetectionItem(
                        camera_id=entry.request.camera_id,
                        frame_seq=entry.request.frame_seq,
                        status=BackendStatus.ERROR,
                        detections=(),
                        error=err_msg,
                        backend_name=self.backend.backend_name,
                        camera_generation=entry.submitted_generation,
                        latency_ms=(done_ts - entry.enqueue_ts) * 1000.0,
                    )
                    entry.done_event.set()
