"""Fresh Week 6 Export, Numerical Parity, and 1/2/4-Camera Benchmark Runner.

Exports M0 (yolov8n_seed42/weights/best.pt) into a brand-new RUN_ID directory
without mutating historical checkpoints or receipts, verifies PyTorch vs ONNX
Runtime CPU vs OpenVINO CPU numerical and post-NMS detection parity (zero silent
fallback), records BLOCKED_ENVIRONMENT with explicit exit codes for unavailable
GPU backends (TensorRT FP16, ORT CUDA EP, OpenVINO GPU), and benchmarks 1/2/4
concurrent streams (model-only and end-to-end local video playback).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import math
import shutil
import statistics
import subprocess
import sys
import threading
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import psutil
import torch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PARITY_VIDEOS = [
    "datasets/test_videos/pos/posVideo1.868.avi",
    "datasets/test_videos/pos/posVideo10.869.avi",
    "datasets/test_videos/neg/negsVideo1.858.avi",
    "datasets/test_videos/neg/negsVideo10.1072.avi",
]

BENCH_VIDEOS = [
    "datasets/test_videos/neg/negsVideo1.858.avi",
    "datasets/test_videos/neg/negsVideo10.1072.avi",
    "datasets/test_videos/neg/negsVideo11.1073.avi",
    "datasets/test_videos/neg/negsVideo12.1074.avi",
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _display_path(path: Path) -> str:
    """Return repo-relative path when inside ROOT, otherwise absolute string."""
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


def _git_sha() -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else "UNKNOWN"


def _gpu_snapshot() -> list[int] | None:
    try:
        result = subprocess.run(
            ["nvidia-smi", "--id=0", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True, timeout=5,
        )
        return [int(value) for value in result.stdout.strip().split(",")]
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _letterbox(img: np.ndarray, size: int = 640, *, fast_blob: bool = False) -> np.ndarray:
    h, w = img.shape[:2]
    scale = min(size / h, size / w)
    nh, nw = int(round(h * scale)), int(round(w * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    dh, dw = (size - nh) / 2.0, (size - nw) / 2.0
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    bordered = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    if fast_blob:
        return cv2.dnn.blobFromImage(bordered, scalefactor=1.0 / 255.0, swapRB=True, crop=False)
    rgb = cv2.cvtColor(bordered, cv2.COLOR_BGR2RGB)
    chw = np.transpose(rgb, (2, 0, 1)).astype(np.float32) / 255.0
    return np.ascontiguousarray(chw[None, ...])


def _build_openvino_cpu_properties(
    performance_hint: str = "THROUGHPUT",
    *,
    num_streams: int | None = None,
    num_threads: int | None = None,
) -> dict[str, Any]:
    """Build explicit, validated OpenVINO CPU compilation properties."""
    props: dict[str, Any] = {"PERFORMANCE_HINT": performance_hint}
    if num_streams is not None:
        if num_streams < 1:
            raise ValueError("ov_streams must be >= 1")
        props["NUM_STREAMS"] = int(num_streams)
    if num_threads is not None:
        if num_threads < 1:
            raise ValueError("ov_threads must be >= 1")
        props["INFERENCE_NUM_THREADS"] = int(num_threads)
    return props


def _apply_cpu_thread_limits(cv_threads: int | None = None, torch_threads: int | None = None) -> dict[str, int]:
    """Optionally constrain OpenCV/PyTorch worker pools to avoid oversubscription."""
    applied: dict[str, int] = {}
    if cv_threads is not None:
        if cv_threads < 0:
            raise ValueError("cv_threads must be >= 0")
        cv2.setNumThreads(int(cv_threads))
        applied["cv2_threads"] = int(cv2.getNumThreads())
    if torch_threads is not None:
        if torch_threads < 1:
            raise ValueError("torch_threads must be >= 1")
        torch.set_num_threads(int(torch_threads))
        applied["torch_num_threads"] = int(torch.get_num_threads())
    return applied


def _sample_frames(video_paths: list[Path], per_video: int = 12, imgsz: int = 640) -> tuple[list[np.ndarray], str]:
    tensors: list[np.ndarray] = []
    hasher = hashlib.sha256()
    for vp in video_paths:
        cap = cv2.VideoCapture(str(vp))
        total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
        step = max(1, total // per_video)
        count = 0
        idx = 0
        while count < per_video:
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(idx, total - 1))
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            t = _letterbox(frame, imgsz)
            tensors.append(t)
            hasher.update(t.tobytes())
            count += 1
            idx += step
        cap.release()
    return tensors, hasher.hexdigest()


def _box_iou(a: np.ndarray, b: np.ndarray) -> float:
    x1, y1 = max(float(a[0]), float(b[0])), max(float(a[1]), float(b[1]))
    x2, y2 = min(float(a[2]), float(b[2])), min(float(a[3]), float(b[3]))
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, float(a[2] - a[0])) * max(0.0, float(a[3] - a[1]))
    area_b = max(0.0, float(b[2] - b[0])) * max(0.0, float(b[3] - b[1]))
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _decode_yolo_nms(raw_np: np.ndarray, conf_thres: float = 0.35, iou_thres: float = 0.70, max_det: int = 25) -> np.ndarray:
    """Deterministic class-wise greedy NMS for YOLOv8 raw output [1, 4+nc, N]."""
    arr = raw_np[0]  # (4+nc, N)
    boxes_xywh = arr[:4].T  # (N, 4)
    scores = arr[4:].T  # (N, nc)
    cls_ids = np.argmax(scores, axis=1)
    confs = scores[np.arange(len(scores)), cls_ids]
    keep = confs >= conf_thres
    if not np.any(keep):
        return np.zeros((0, 6), dtype=np.float32)

    xywh = boxes_xywh[keep]
    confs = confs[keep]
    cls_ids = cls_ids[keep]
    x1 = xywh[:, 0] - xywh[:, 2] / 2.0
    y1 = xywh[:, 1] - xywh[:, 3] / 2.0
    x2 = xywh[:, 0] + xywh[:, 2] / 2.0
    y2 = xywh[:, 1] + xywh[:, 3] / 2.0
    dets = np.stack([x1, y1, x2, y2, confs, cls_ids.astype(np.float32)], axis=1)

    selected: list[np.ndarray] = []
    for cls_val in np.unique(cls_ids):
        sub = dets[dets[:, 5] == cls_val]
        order = np.argsort(-sub[:, 4])
        sub = sub[order]
        while len(sub) > 0:
            best = sub[0]
            selected.append(best)
            if len(sub) == 1:
                break
            rest = sub[1:]
            ious = np.array([_box_iou(best[:4], r[:4]) for r in rest], dtype=np.float32)
            sub = rest[ious < iou_thres]
    if not selected:
        return np.zeros((0, 6), dtype=np.float32)
    out = np.stack(selected, axis=0)
    out = out[np.argsort(-out[:, 4])][:max_det]
    return out


def _compare_outputs(ref_raws: list[np.ndarray], cand_raws: list[np.ndarray], conf: float = 0.35, iou_th: float = 0.70) -> dict[str, Any]:
    coord_max = 0.0
    score_max = 0.0
    ref_dets = cand_dets = matched_dets = full_frames = 0
    min_iou = 1.0
    max_conf_delta = 0.0
    shape_mismatch = False

    if not ref_raws or len(ref_raws) != len(cand_raws):
        return {
            "frames_tested": len(ref_raws),
            "fully_matched_frames": 0,
            "reference_detections": 0,
            "backend_detections": 0,
            "matched_detections": 0,
            "min_matched_iou": None,
            "max_conf_delta": None,
            "coord_max_abs_diff": None,
            "score_max_abs_diff": None,
            "shape_mismatch": True,
            "parity_pass_fp32": False,
        }

    for ref_np, cand_np in zip(ref_raws, cand_raws):
        if ref_np.shape != cand_np.shape:
            shape_mismatch = True
            return {
                "frames_tested": len(ref_raws),
                "fully_matched_frames": full_frames,
                "reference_detections": ref_dets,
                "backend_detections": cand_dets,
                "matched_detections": matched_dets,
                "min_matched_iou": None,
                "max_conf_delta": None,
                "coord_max_abs_diff": None,
                "score_max_abs_diff": None,
                "shape_mismatch": True,
                "expected_shape": list(ref_np.shape),
                "actual_shape": list(cand_np.shape),
                "parity_pass_fp32": False,
            }
        if (ref_np.ndim != 3 or ref_np.shape[:2] != (1, 6) or not ref_np.shape[2]
                or ref_np.dtype != np.float32 or cand_np.dtype != np.float32
                or not np.isfinite(ref_np).all() or not np.isfinite(cand_np).all()):
            raise ValueError("Parity requires finite FP32 [1, 6, N] outputs")
        diff = np.abs(ref_np - cand_np)
        coord_max = max(coord_max, float(diff[:, :4, :].max()))
        score_max = max(score_max, float(diff[:, 4:, :].max()))

        r_nms = _decode_yolo_nms(ref_np, conf_thres=conf, iou_thres=iou_th, max_det=25)
        c_nms = _decode_yolo_nms(cand_np, conf_thres=conf, iou_thres=iou_th, max_det=25)
        ref_dets += len(r_nms)
        cand_dets += len(c_nms)

        used: set[int] = set()
        frame_matched = 0
        for rd in r_nms:
            best_i = -1
            best_iou = 0.0
            for j, cd in enumerate(c_nms):
                if j in used or int(rd[5]) != int(cd[5]):
                    continue
                iou = _box_iou(rd[:4], cd[:4])
                if iou > best_iou:
                    best_iou = iou
                    best_i = j
            if best_i >= 0 and best_iou >= 0.99:
                used.add(best_i)
                frame_matched += 1
                min_iou = min(min_iou, best_iou)
                max_conf_delta = max(max_conf_delta, abs(float(rd[4]) - float(c_nms[best_i][4])))
        matched_dets += frame_matched
        if frame_matched == len(r_nms) == len(c_nms):
            full_frames += 1

    return {
        "frames_tested": len(ref_raws),
        "fully_matched_frames": full_frames,
        "reference_detections": ref_dets,
        "backend_detections": cand_dets,
        "matched_detections": matched_dets,
        "min_matched_iou": round(min_iou, 6) if matched_dets else None,
        "max_conf_delta": max_conf_delta,
        "coord_max_abs_diff": coord_max,
        "score_max_abs_diff": score_max,
        "parity_pass_fp32": (full_frames == len(ref_raws) and score_max <= 1e-3 and coord_max <= 1e-2),
    }


def _bench_callable(
    fn,
    *,
    backend: str,
    precision: str,
    mode: str,
    source_type: str,
    streams: int,
    videos: list[Path],
    imgsz: int,
    duration_s: float,
    repeats: int,
    warmup_iters: int,
    fast_blob: bool = False,
) -> list[dict[str, Any]]:
    proc = psutil.Process(os.getpid())
    rows: list[dict[str, Any]] = []

    for rep in range(1, repeats + 1):
        caps = [cv2.VideoCapture(str(videos[i % len(videos)])) for i in range(streams)] if mode == "file_end_to_end" else []
        dummy = np.zeros((1, 3, imgsz, imgsz), dtype=np.float32)

        for _ in range(warmup_iters):
            fn(dummy)
        if "cuda" in backend and torch.cuda.is_available():
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()

        proc.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None)
        lat_ms: list[float] = []
        per_stream_counts = [0] * streams
        dropped = 0
        t_start = time.perf_counter()

        while (time.perf_counter() - t_start) < duration_s:
            for s_idx in range(streams):
                t0 = time.perf_counter()
                if mode == "file_end_to_end":
                    ok, frame = caps[s_idx].read()
                    if not ok or frame is None:
                        caps[s_idx].set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ok, frame = caps[s_idx].read()
                        if not ok or frame is None:
                            dropped += 1
                            continue
                    inp = _letterbox(frame, imgsz, fast_blob=fast_blob)
                else:
                    inp = dummy
                fn(inp)
                if "cuda" in backend and torch.cuda.is_available():
                    torch.cuda.synchronize()
                lat_ms.append((time.perf_counter() - t0) * 1000.0)
                per_stream_counts[s_idx] += 1

        elapsed = time.perf_counter() - t_start
        for cap in caps:
            cap.release()

        per_stream_fps = [round(c / elapsed, 3) for c in per_stream_counts]
        lat_sorted = sorted(lat_ms) if lat_ms else [0.0]
        vram_mib = round(torch.cuda.max_memory_allocated() / (1024 ** 2), 2) if ("cuda" in backend and torch.cuda.is_available()) else None

        rows.append({
            "backend": backend,
            "precision": precision,
            "mode": mode,
            "source_type": source_type,
            "imgsz": imgsz,
            "streams": streams,
            "batch_size": 1,
            "repeat": rep,
            "warmup_iters": warmup_iters,
            "elapsed_sec": round(elapsed, 3),
            "frames_processed": sum(per_stream_counts),
            "dropped_frames": dropped,
            "queue_depth": 0,
            "total_fps": round(sum(per_stream_counts) / elapsed, 3),
            "per_stream_fps": per_stream_fps,
            "slowest_stream_fps": min(per_stream_fps) if per_stream_fps else 0.0,
            "p50_ms": round(lat_sorted[len(lat_sorted) // 2], 3),
            "p95_ms": round(lat_sorted[int(len(lat_sorted) * 0.95)], 3),
            "mean_ms": round(statistics.mean(lat_ms), 3) if lat_ms else 0.0,
            "sys_cpu_pct": round(psutil.cpu_percent(interval=None), 1),
            "proc_cpu_pct": round(proc.cpu_percent(interval=None), 1),
            "rss_mib": round(proc.memory_info().rss / (1024 ** 2), 1),
            "torch_peak_vram_mib": vram_mib,
        })
    return rows


def _bench_batched(
    fn,
    *,
    backend: str,
    precision: str,
    mode: str,
    source_type: str,
    streams: int,
    videos: list[Path],
    imgsz: int,
    duration_s: float,
    repeats: int,
    warmup_iters: int,
    fast_blob: bool = False,
) -> list[dict[str, Any]]:
    """Benchmark concurrent N-stream micro-batched inference with reusable buffer and CUDA sync."""
    proc = psutil.Process(os.getpid())
    rows: list[dict[str, Any]] = []
    batch_buf = np.zeros((streams, 3, imgsz, imgsz), dtype=np.float32)

    for rep in range(1, repeats + 1):
        caps = [cv2.VideoCapture(str(videos[i % len(videos)])) for i in range(streams)] if mode == "file_end_to_end" else []

        for _ in range(warmup_iters):
            fn(batch_buf)
        if "cuda" in backend and torch.cuda.is_available():
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()

        proc.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None)
        lat_ms: list[float] = []
        per_stream_counts = [0] * streams
        dropped = 0
        t_start = time.perf_counter()

        while (time.perf_counter() - t_start) < duration_s:
            t0 = time.perf_counter()
            if mode == "file_end_to_end":
                for s_idx in range(streams):
                    ok, frame = caps[s_idx].read()
                    if not ok or frame is None:
                        caps[s_idx].set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ok, frame = caps[s_idx].read()
                        if not ok or frame is None:
                            dropped += 1
                            continue
                    batch_buf[s_idx] = _letterbox(frame, imgsz, fast_blob=fast_blob)[0]
            fn(batch_buf)
            if "cuda" in backend and torch.cuda.is_available():
                torch.cuda.synchronize()
            batch_lat = (time.perf_counter() - t0) * 1000.0
            lat_ms.append(batch_lat)
            for s_idx in range(streams):
                per_stream_counts[s_idx] += 1

        elapsed = time.perf_counter() - t_start
        for cap in caps:
            cap.release()

        per_stream_fps = [round(c / elapsed, 3) for c in per_stream_counts]
        lat_sorted = sorted(lat_ms) if lat_ms else [0.0]
        vram_mib = round(torch.cuda.max_memory_allocated() / (1024 ** 2), 2) if ("cuda" in backend and torch.cuda.is_available()) else None

        rows.append({
            "backend": backend,
            "precision": precision,
            "mode": mode,
            "source_type": source_type,
            "imgsz": imgsz,
            "streams": streams,
            "batch_size": streams,
            "repeat": rep,
            "warmup_iters": warmup_iters,
            "elapsed_sec": round(elapsed, 3),
            "frames_processed": sum(per_stream_counts),
            "dropped_frames": dropped,
            "queue_depth": streams,
            "total_fps": round(sum(per_stream_counts) / elapsed, 3),
            "per_stream_fps": per_stream_fps,
            "slowest_stream_fps": min(per_stream_fps) if per_stream_fps else 0.0,
            "p50_ms": round(lat_sorted[len(lat_sorted) // 2], 3),
            "p95_ms": round(lat_sorted[int(len(lat_sorted) * 0.95)], 3),
            "mean_ms": round(statistics.mean(lat_ms), 3) if lat_ms else 0.0,
            "sys_cpu_pct": round(psutil.cpu_percent(interval=None), 1),
            "proc_cpu_pct": round(proc.cpu_percent(interval=None), 1),
            "rss_mib": round(proc.memory_info().rss / (1024 ** 2), 1),
            "torch_peak_vram_mib": vram_mib,
        })
    return rows


def _bench_batched_async(
    fn,
    *,
    backend: str,
    precision: str,
    mode: str,
    source_type: str,
    streams: int,
    videos: list[Path],
    imgsz: int,
    duration_s: float,
    repeats: int,
    warmup_iters: int,
    queue_maxsize: int = 2,
    synthetic_mode: bool = False,
    stream_timeout_s: float = 2.0,
    loop_files: bool = True,
    postprocess=None,
    fast_blob: bool = False,
) -> list[dict[str, Any]]:
    """Measure synchronized batch throughput from bounded, independently decoded streams."""
    if min(streams, queue_maxsize, repeats, imgsz) < 1 or warmup_iters < 0:
        raise ValueError("Invalid stream, queue, repeat, image or warmup count")
    if not all(math.isfinite(x) and x > 0 for x in (duration_s, stream_timeout_s)):
        raise ValueError("Duration and stream timeout must be finite and positive")
    if not synthetic_mode and not videos:
        raise ValueError("Local file playback requires at least one input video")

    proc = psutil.Process(os.getpid())
    rows: list[dict[str, Any]] = []
    batch_buf = np.zeros((streams, 3, imgsz, imgsz), dtype=np.float32)
    cuda = "cuda" in backend and torch.cuda.is_available()

    for rep in range(1, repeats + 1):
        batch_buf.fill(0)
        for _ in range(warmup_iters):
            output = fn(batch_buf)
            if postprocess is not None:
                postprocess(output, range(streams))
        if cuda:
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()

        changed = threading.Condition()
        pending = [deque() for _ in range(streams)]
        stopping = False
        active = set(range(streams))
        stats = [
            dict(frames_prepared=0, frames_processed=0, queue_high_water=0,
                 backpressure_waits=0, decode_errors=0, eof_count=0, timeout=False,
                 decode_ms=0.0, preprocess_ms=0.0, first_completion=None,
                 last_completion=None, source_status="running")
            for _ in range(streams)
        ]
        high_water = 0

        def produce(idx: int) -> None:
            nonlocal high_water
            cap = None
            source_status = "stopped"
            record = stats[idx]
            frames_read = 0
            try:
                if not synthetic_mode:
                    timeout_ms = max(1, math.ceil(stream_timeout_s * 1000))
                    cap = cv2.VideoCapture(
                        str(videos[idx % len(videos)]), cv2.CAP_FFMPEG,
                        [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, timeout_ms,
                         cv2.CAP_PROP_READ_TIMEOUT_MSEC, timeout_ms],
                    )
                    if not cap.isOpened():
                        raise RuntimeError("Video capture did not open")
                    expected_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
                else:
                    item = np.zeros((3, imgsz, imgsz), dtype=np.float32)

                while True:
                    with changed:
                        if len(pending[idx]) >= queue_maxsize and not stopping and idx in active:
                            record["backpressure_waits"] += 1
                        changed.wait_for(
                            lambda: stopping or idx not in active or len(pending[idx]) < queue_maxsize
                        )
                        if stopping or idx not in active:
                            break

                    decode_start = time.perf_counter()
                    if cap is not None:
                        ok, frame = cap.read()
                        if not ok or frame is None:
                            if expected_frames <= 0 or frames_read < expected_frames:
                                raise RuntimeError("Decode ended before a known EOF")
                            with changed:
                                if not stopping and idx in active:
                                    record["eof_count"] += 1
                            if not loop_files:
                                source_status = "eof"
                                break
                            if not cap.set(cv2.CAP_PROP_POS_FRAMES, 0):
                                raise RuntimeError("Unable to rewind local video")
                            frames_read = 0
                            continue
                        frames_read += 1
                    decode_end = time.perf_counter()
                    if cap is not None:
                        item = _letterbox(frame, imgsz, fast_blob=fast_blob)[0]
                    ready = time.perf_counter()
                    with changed:
                        if stopping or idx not in active:
                            break
                        pending[idx].append(item)
                        record["frames_prepared"] += 1
                        record["decode_ms"] += (decode_end - decode_start) * 1000
                        record["preprocess_ms"] += (ready - decode_end) * 1000
                        record["queue_high_water"] = max(record["queue_high_water"], len(pending[idx]))
                        high_water = max(high_water, sum(map(len, pending)))
                        changed.notify_all()
            except Exception as exc:
                source_status = "decode_error"
                with changed:
                    if not stopping and idx in active:
                        record["decode_errors"] += 1
                        record["error_type"] = type(exc).__name__
            finally:
                with changed:
                    if not stopping and idx in active:
                        record["source_status"] = source_status
                    changed.notify_all()
                if cap is not None:
                    cap.release()

        workers = [
            threading.Thread(target=produce, args=(idx,), name=f"week6-decode-{idx}", daemon=True)
            for idx in range(streams)
        ]
        started_workers = []
        lat_ms: list[float] = []
        infer_ms = nms_ms = queue_ms = 0.0
        proc.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None)
        start = time.perf_counter()
        deadline = start + duration_s
        try:
            for worker in workers:
                worker.start()
                started_workers.append(worker)
            while active and time.perf_counter() < deadline:
                batch_start = time.perf_counter()
                timeout_at = batch_start + stream_timeout_s
                with changed:
                    while True:
                        waiting = {
                            idx for idx in active
                            if not pending[idx] and stats[idx]["source_status"] == "running"
                        }
                        remaining = min(deadline, timeout_at) - time.perf_counter()
                        if not waiting or remaining <= 0:
                            break
                        changed.wait(remaining)
                    now = time.perf_counter()
                    if now >= deadline:
                        break
                    for idx in waiting:
                        stats[idx]["timeout"] = True
                        stats[idx]["source_status"] = "timeout"
                    active.difference_update(waiting)
                    active.intersection_update(
                        idx for idx in range(streams)
                        if pending[idx] or stats[idx]["source_status"] == "running"
                    )
                    indices = sorted(active)
                    for idx in indices:
                        batch_buf[idx] = pending[idx].popleft()
                    changed.notify_all()
                if not indices:
                    break

                if len(indices) < streams:
                    for idx in range(streams):
                        if idx not in active:
                            batch_buf[idx].fill(0)
                infer_start = time.perf_counter()
                output = fn(batch_buf)
                if cuda:
                    torch.cuda.synchronize()
                infer_end = time.perf_counter()
                if postprocess is not None:
                    postprocess(output, indices)
                completed = time.perf_counter()
                queue_ms += (infer_start - batch_start) * 1000
                infer_ms += (infer_end - infer_start) * 1000
                nms_ms += (completed - infer_end) * 1000
                lat_ms.append((completed - batch_start) * 1000)
                for idx in indices:
                    record = stats[idx]
                    record["frames_processed"] += 1
                    if record["first_completion"] is None:
                        record["first_completion"] = completed
                    record["last_completion"] = completed
        finally:
            with changed:
                end = time.perf_counter()
                stopping = True
                queued_at_end = [len(items) for items in pending]
                changed.notify_all()
            try:
                sys_cpu_pct = psutil.cpu_percent(interval=None)
                proc_cpu_pct = proc.cpu_percent(interval=None)
                rss_mib = proc.memory_info().rss / (1024 ** 2)
            finally:
                cleanup_deadline = time.perf_counter() + stream_timeout_s + 1
                for worker in started_workers:
                    worker.join(timeout=max(0, cleanup_deadline - time.perf_counter()))
                live = [worker.name for worker in started_workers if worker.is_alive()]
                if live:
                    raise RuntimeError(f"Decoder cleanup timed out: {', '.join(live)}")

        elapsed = end - start
        for idx, record in enumerate(stats):
            record["stream_index"] = idx
            record["measurement_start_monotonic_sec"] = start
            record["measurement_end_monotonic_sec"] = end
            record["measurement_elapsed_sec"] = elapsed
            record["completion_span_sec"] = (
                record["last_completion"] - record["first_completion"]
                if record["first_completion"] is not None else None
            )
            record["dropped_frames"] = record["frames_prepared"] - record["frames_processed"]
            record["queued_unprocessed_at_stop"] = queued_at_end[idx]
            record["fps"] = record["frames_processed"] / elapsed

        processed = sum(record["frames_processed"] for record in stats)
        per_stream_fps = [record["fps"] for record in stats]
        rows.append({
            "backend": backend,
            "precision": precision,
            "mode": mode,
            "source_type": source_type,
            "imgsz": imgsz,
            "streams": streams,
            "batch_size": streams,
            "repeat": rep,
            "warmup_iters": warmup_iters,
            "requested_duration_sec": duration_s,
            "stream_timeout_sec": stream_timeout_s,
            "loop_files": loop_files,
            "elapsed_sec": elapsed,
            "cleanup_sec": time.perf_counter() - end,
            "frames_processed": processed,
            "dropped_frames": sum(record["dropped_frames"] for record in stats),
            "decode_errors": sum(record["decode_errors"] for record in stats),
            "timed_out_streams": sum(record["timeout"] for record in stats),
            "status": (
                "STREAM_FAILURE" if any(r["decode_errors"] or r["timeout"] for r in stats)
                else "COMPLETED" if processed else "NO_FRAMES_PROCESSED"
            ),
            "queue_depth": high_water,
            "queue_capacity": streams * queue_maxsize,
            "throughput_scope": "synchronized_batch_stream_accounting",
            "total_fps": processed / elapsed,
            "per_stream_fps": per_stream_fps,
            "slowest_stream_fps": min(per_stream_fps),
            "stream_metrics": stats,
            "batches_processed": len(lat_ms),
            "padding_slots": streams * len(lat_ms) - processed,
            "p50_ms": float(np.percentile(lat_ms, 50)) if lat_ms else None,
            "p95_ms": float(np.percentile(lat_ms, 95)) if lat_ms else None,
            "mean_ms": statistics.mean(lat_ms) if lat_ms else None,
            "stage_ms_total": {"batch_wait_and_pack": queue_ms, "inference": infer_ms,
                               "nms": nms_ms if postprocess is not None else None},
            "sys_cpu_pct": round(sys_cpu_pct, 1),
            "proc_cpu_pct": round(proc_cpu_pct, 1),
            "rss_mib": round(rss_mib, 1),
            "system_ram_pct": psutil.virtual_memory().percent,
            "torch_peak_vram_mib": round(torch.cuda.max_memory_allocated() / (1024 ** 2), 2) if cuda else None,
        })
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fresh Week 6 Export, Parity, and 1/2/4-Cam Benchmark.")
    parser.add_argument("--run-id", default=f"week6_export_bench_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}")
    parser.add_argument("--checkpoint", type=Path, default=ROOT / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt")
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--export-receipt", type=Path, required=True)
    parser.add_argument("--bench-receipt", type=Path, required=True)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--duration", type=float, default=6.0)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--include-batched", action="store_true", help="Also export & benchmark 4-stream batch=4 runs.")
    parser.add_argument("--include-async-batched", action="store_true", help="Also benchmark 4-stream async bounded-queue batch=4 runs.")
    parser.add_argument("--export-only", action="store_true", help="Write the export/parity receipt without running benchmarks.")
    parser.add_argument("--fast-letterbox", action="store_true", help="Use OpenCV cv2.dnn.blobFromImage for BGR->RGB/NCHW/255 conversion.")
    parser.add_argument("--include-nms", action="store_true", help="Run class-wise NMS postprocessing inside async batched benchmarks.")
    parser.add_argument("--cv-threads", type=int, default=None, help="Optional cv2.setNumThreads limit.")
    parser.add_argument("--torch-threads", type=int, default=None, help="Optional torch.set_num_threads limit for CPU runtime phase.")
    parser.add_argument("--ov-streams", type=int, default=None, help="Optional OpenVINO CPU NUM_STREAMS setting.")
    parser.add_argument("--ov-threads", type=int, default=None, help="Optional OpenVINO CPU INFERENCE_NUM_THREADS setting.")
    parser.add_argument("--ov-share-batch-tensors", action="store_true",
                        help="Share the contiguous B4 input and consume the output synchronously in the replay benchmark.")
    parser.add_argument("--ort-threads", type=int, default=None, help="Optional ORT CPU intra_op_num_threads setting.")
    parser.add_argument("--backends", default="all", help="Comma-separated backends to benchmark (default: all).")
    args = parser.parse_args(argv)
    if args.include_async_batched:
        args.include_batched = True
    selected_backends = {part.strip().lower() for part in str(args.backends).split(",") if part.strip()} or {"all"}
    run_all_backends = "all" in selected_backends
    outputs = [args.export_receipt.resolve(), args.bench_receipt.resolve()]
    if outputs[0] == outputs[1] or any(path.exists() for path in outputs):
        parser.error("Receipt paths must be distinct and unused")

    from ultralytics import YOLO

    args.work_dir = args.work_dir.resolve()
    args.checkpoint = args.checkpoint.resolve()
    ckpt_sha = _sha256_file(args.checkpoint)
    args.work_dir.mkdir(parents=True, exist_ok=False)
    ckpt_copy = args.work_dir / "m0_copy.pt"
    shutil.copy2(args.checkpoint, ckpt_copy)

    # Probe available runtimes without silent fallback
    has_onnx = importlib.util.find_spec("onnx") is not None
    has_ort = importlib.util.find_spec("onnxruntime") is not None
    has_ov = importlib.util.find_spec("openvino") is not None
    has_trt = importlib.util.find_spec("tensorrt") is not None

    ort_providers: list[str] = []
    ort_ver = None
    if has_ort:
        import onnxruntime as ort
        ort_ver = ort.__version__
        ort_providers = ort.get_available_providers()

    ov_devices: list[str] = []
    ov_ver = None
    if has_ov:
        import openvino as ov
        ov_ver = ov.__version__
        ov_devices = ov.Core().available_devices

    onnx_ver = None
    if has_onnx:
        import onnx
        onnx_ver = onnx.__version__

    # Load reference PyTorch model
    yolo_ref = YOLO(str(ckpt_copy))
    class_mapping = {int(k): str(v) for k, v in yolo_ref.names.items()}
    pt_model_cpu = yolo_ref.model.eval().float().cpu()

    parity_paths = [ROOT / p for p in PARITY_VIDEOS]
    parity_tensors, parity_input_sha = _sample_frames(parity_paths, per_video=12, imgsz=args.imgsz)

    ref_raws: list[np.ndarray] = []
    with torch.no_grad():
        for inp in parity_tensors:
            out = pt_model_cpu(torch.from_numpy(inp))
            raw = out[0] if isinstance(out, (tuple, list)) else out
            ref_raws.append(raw.cpu().numpy())

    # 1. Fresh ONNX FP32 export & parity
    onnx_artifact: dict[str, Any] = {"status": "BLOCKED_ENVIRONMENT", "exit_code": 3}
    ort_cpu_parity: dict[str, Any] = {"status": "BLOCKED_ENVIRONMENT", "exit_code": 3}
    ort_sess = None

    if has_onnx and has_ort:
        import onnx
        import onnxruntime as ort

        onnx_path = args.work_dir / "m0_fp32_b1_fresh.onnx"
        dummy_pt = torch.zeros((1, 3, args.imgsz, args.imgsz), dtype=torch.float32)
        torch.onnx.export(
            pt_model_cpu,
            dummy_pt,
            str(onnx_path),
            opset_version=17,
            input_names=["images"],
            output_names=["output0"],
            do_constant_folding=True,
        )
        onnx_model = onnx.load(str(onnx_path))
        onnx.checker.check_model(onnx_model)
        onnx_sha = _sha256_file(onnx_path)

        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = args.ort_threads if args.ort_threads is not None else max(1, os.cpu_count() // 2 if os.cpu_count() else 4)
        ort_sess = ort.InferenceSession(str(onnx_path), sess_options=sess_opts, providers=["CPUExecutionProvider"])
        ort_sess.disable_fallback()
        in_name = ort_sess.get_inputs()[0].name
        out_name = ort_sess.get_outputs()[0].name

        ort_raws = [ort_sess.run([out_name], {in_name: inp})[0] for inp in parity_tensors]
        ort_cpu_parity = _compare_outputs(ref_raws, ort_raws)
        ort_cpu_parity.update({
            "status": "PARITY_VERIFIED" if ort_cpu_parity["parity_pass_fp32"] else "PARITY_FAILED",
            "active_providers": ort_sess.get_providers(),
            "exit_code": 0 if ort_cpu_parity["parity_pass_fp32"] else 1,
        })
        onnx_artifact = {
            "status": "EXPORTED_AND_VERIFIED",
            "path": _display_path(onnx_path),
            "sha256": onnx_sha,
            "size_bytes": onnx_path.stat().st_size,
            "opset": 17,
            "dtype": "float32",
            "shape_mode": "static",
            "input_shape": [1, 3, args.imgsz, args.imgsz],
            "output_shape": list(ort_raws[0].shape),
            "onnx_checker": "PASS",
            "exit_code": 0,
        }

    # 2. Fresh OpenVINO IR FP32 conversion & parity
    ov_artifact: dict[str, Any] = {"status": "BLOCKED_ENVIRONMENT", "exit_code": 3}
    ov_cpu_parity: dict[str, Any] = {"status": "BLOCKED_ENVIRONMENT", "exit_code": 3}
    ov_compiled = None

    if has_ov and onnx_artifact.get("status") == "EXPORTED_AND_VERIFIED":
        import openvino as ov

        ov_xml = args.work_dir / "m0_fp32_b1_fresh.xml"
        onnx_src_path = Path(onnx_artifact["path"])
        if not onnx_src_path.is_absolute():
            onnx_src_path = ROOT / onnx_src_path
        ov_model = ov.convert_model(str(onnx_src_path))
        ov.save_model(ov_model, str(ov_xml), compress_to_fp16=False)
        core = ov.Core()
        ov_read = core.read_model(str(ov_xml))
        ov_compiled = core.compile_model(ov_read, "CPU")
        ov_infer = ov_compiled.create_infer_request()

        ov_raws = []
        for inp in parity_tensors:
            res = ov_infer.infer({0: inp})
            ov_raws.append(np.asarray(next(iter(res.values()))))

        ov_cpu_parity = _compare_outputs(ref_raws, ov_raws)
        ov_cpu_parity.update({
            "status": "PARITY_VERIFIED" if ov_cpu_parity["parity_pass_fp32"] else "PARITY_FAILED",
            "execution_devices": ov_compiled.get_property("EXECUTION_DEVICES"),
            "available_devices": ov_devices,
            "exit_code": 0 if ov_cpu_parity["parity_pass_fp32"] else 1,
        })
        ov_artifact = {
            "status": "EXPORTED_AND_VERIFIED",
            "xml_path": _display_path(ov_xml),
            "xml_sha256": _sha256_file(ov_xml),
            "bin_sha256": _sha256_file(ov_xml.with_suffix(".bin")),
            "dtype": "float32",
            "shape_mode": "static",
            "input_shape": [1, 3, args.imgsz, args.imgsz],
            "output_shape": list(ov_raws[0].shape),
            "read_model": "PASS",
            "exit_code": 0,
        }

    # Explicit blocked GPU backends (NO silent fallback)
    blocked_backends = {
        "onnxruntime_cuda_ep": {
            "status": "NOT_RUN" if "CUDAExecutionProvider" in ort_providers else "BLOCKED_ENVIRONMENT",
            "reason": f"Enumerated ORT providers={ort_providers}. CUDA parity is not executed by this runner.",
        },
        "openvino_gpu": {
            "status": "NOT_RUN" if any(d.split(".")[0] == "GPU" for d in ov_devices) else "BLOCKED_ENVIRONMENT",
            "reason": f"Enumerated OpenVINO devices={ov_devices}. GPU parity is not executed by this runner.",
        },
        "tensorrt_fp16": {
            "status": "NOT_RUN" if has_trt else "BLOCKED_ENVIRONMENT",
            "reason": "TensorRT module detected. FP16 parity is not executed by this runner."
            if has_trt else "No importable TensorRT module",
        },
    }

    export_report = {
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "opencv": cv2.__version__,
            "onnx": onnx_ver,
            "onnxruntime": ort_ver,
            "ort_providers": ort_providers,
            "openvino": ov_ver,
            "openvino_devices": ov_devices,
            "tensorrt": None if not has_trt else "installed",
        },
        "source_checkpoint": {
            "path": _display_path(args.checkpoint),
            "sha256": ckpt_sha,
            "class_mapping": class_mapping,
        },
        "preprocessing": f"LetterBox({args.imgsz}x{args.imgsz}, auto=False, pad=114), BGR->RGB, NCHW, float32 / 255.0",
        "postprocessing": "Deterministic class-wise greedy NMS (conf=0.35, iou=0.70, max_det=25, nc=2)",
        "parity_input_videos": PARITY_VIDEOS,
        "parity_input_video_sha256": {path: _sha256_file(ROOT / path) for path in PARITY_VIDEOS},
        "parity_input_tensor_sha256": parity_input_sha,
        "exports": {
            "onnx_fp32_b1": onnx_artifact,
            "openvino_fp32_b1": ov_artifact,
        },
        "parity_results": {
            "onnxruntime_cpu_fp32": ort_cpu_parity,
            "openvino_cpu_fp32": ov_cpu_parity,
        },
        "blocked_backends": blocked_backends,
    }
    # Explicit batched (B=4) exports, parity & 4-stream throughput benchmarks when requested
    ort_b4_sess = None
    ov_b4_compiled = None
    if args.include_batched:
        parity_batches = [np.concatenate(parity_tensors[i : i + 4], axis=0) for i in range(0, len(parity_tensors) - (len(parity_tensors) % 4), 4)]
        if has_onnx and has_ort:
            import onnx
            import onnxruntime as ort

            onnx_b4_path = args.work_dir / "m0_fp32_b4_fresh.onnx"
            dummy_b4 = torch.zeros((4, 3, args.imgsz, args.imgsz), dtype=torch.float32)
            torch.onnx.export(
                pt_model_cpu, dummy_b4, str(onnx_b4_path), opset_version=17,
                input_names=["images"], output_names=["output0"], do_constant_folding=True,
            )
            onnx.checker.check_model(onnx.load(str(onnx_b4_path)))
            s_opts_b4 = ort.SessionOptions()
            s_opts_b4.intra_op_num_threads = args.ort_threads if args.ort_threads is not None else max(1, os.cpu_count() // 2 if os.cpu_count() else 4)
            ort_b4_sess = ort.InferenceSession(str(onnx_b4_path), sess_options=s_opts_b4, providers=["CPUExecutionProvider"])
            ort_b4_sess.disable_fallback()
            b4_in, b4_out = ort_b4_sess.get_inputs()[0].name, ort_b4_sess.get_outputs()[0].name
            ort_b4_raws: list[np.ndarray] = []
            for batch_inp in parity_batches:
                res_b4 = ort_b4_sess.run([b4_out], {b4_in: batch_inp})[0]
                for idx in range(res_b4.shape[0]):
                    ort_b4_raws.append(res_b4[idx : idx + 1])
            ort_b4_parity = _compare_outputs(ref_raws[: 4 * len(parity_batches)], ort_b4_raws)
            ort_b4_parity.update({
                "status": "PARITY_VERIFIED" if ort_b4_parity["parity_pass_fp32"] else "PARITY_FAILED",
                "active_providers": ort_b4_sess.get_providers(),
                "exit_code": 0 if ort_b4_parity["parity_pass_fp32"] else 1,
            })
            export_report["exports"]["onnx_fp32_b4"] = {
                "status": "EXPORTED_AND_VERIFIED", "path": _display_path(onnx_b4_path),
                "sha256": _sha256_file(onnx_b4_path), "input_shape": [4, 3, args.imgsz, args.imgsz],
                "output_shape": [4, *list(ort_b4_raws[0].shape[1:])] if ort_b4_raws else [], "exit_code": 0,
            }
            export_report["parity_results"]["onnxruntime_cpu_fp32_b4"] = ort_b4_parity

            if has_ov:
                import openvino as ov

                ov_b4_xml = args.work_dir / "m0_fp32_b4_fresh.xml"
                ov.save_model(ov.convert_model(str(onnx_b4_path)), str(ov_b4_xml), compress_to_fp16=False)
                core_b4 = ov.Core()
                ov_b4_props = _build_openvino_cpu_properties(
                    "THROUGHPUT", num_streams=args.ov_streams, num_threads=args.ov_threads
                )
                ov_b4_compiled = core_b4.compile_model(
                    core_b4.read_model(str(ov_b4_xml)), "CPU", ov_b4_props
                )
                ov_b4_req = ov_b4_compiled.create_infer_request()
                ov_b4_raws: list[np.ndarray] = []
                for batch_inp in parity_batches:
                    res_b4 = np.asarray(next(iter(ov_b4_req.infer({0: batch_inp}).values())))
                    for idx in range(res_b4.shape[0]):
                        ov_b4_raws.append(res_b4[idx : idx + 1])
                ov_b4_parity = _compare_outputs(ref_raws[: 4 * len(parity_batches)], ov_b4_raws)
                ov_b4_parity.update({
                    "status": "PARITY_VERIFIED" if ov_b4_parity["parity_pass_fp32"] else "PARITY_FAILED",
                    "execution_devices": ov_b4_compiled.get_property("EXECUTION_DEVICES"),
                    "performance_hint": "THROUGHPUT",
                    "exit_code": 0 if ov_b4_parity["parity_pass_fp32"] else 1,
                })
                export_report["exports"]["openvino_fp32_b4"] = {
                    "status": "EXPORTED_AND_VERIFIED", "xml_path": _display_path(ov_b4_xml),
                    "xml_sha256": _sha256_file(ov_b4_xml), "bin_sha256": _sha256_file(ov_b4_xml.with_suffix(".bin")),
                    "input_shape": [4, 3, args.imgsz, args.imgsz],
                    "output_shape": [4, *list(ov_b4_raws[0].shape[1:])] if ov_b4_raws else [], "exit_code": 0,
                }
                export_report["parity_results"]["openvino_cpu_fp32_b4_throughput"] = ov_b4_parity

    args.export_receipt.parent.mkdir(parents=True, exist_ok=True)
    with args.export_receipt.open("x", encoding="utf-8") as receipt:
        json.dump(export_report, receipt, indent=2, ensure_ascii=False)
        receipt.write("\n")
    parity_failed = any(result["status"] == "PARITY_FAILED" for result in export_report["parity_results"].values())
    if args.export_only:
        print(f"Wrote export receipt -> {args.export_receipt}")
        return 1 if parity_failed else 0

    # 3. 1 / 2 / 4-Camera Benchmarks (Model-Only & End-to-End Local File Playback)
    bench_paths = [ROOT / p for p in BENCH_VIDEOS]
    bench_video_hashes = {p: _sha256_file(ROOT / p) for p in BENCH_VIDEOS}
    bench_rows: list[dict[str, Any]] = []
    thread_limits = _apply_cpu_thread_limits(cv_threads=args.cv_threads, torch_threads=args.torch_threads)
    post_fn = (lambda out, idxs: [_decode_yolo_nms(out[i : i + 1], conf_thres=0.35, iou_thres=0.70, max_det=25) for i in idxs]) if args.include_nms else None

    # PyTorch CUDA FP16
    if torch.cuda.is_available() and (run_all_backends or "pytorch_cuda" in selected_backends):
        pt_cuda = YOLO(str(ckpt_copy)).model.eval().half().cuda()

        def _run_pt_cuda(inp: np.ndarray) -> None:
            with torch.no_grad():
                pt_cuda(torch.from_numpy(inp).to("cuda", dtype=torch.float16))

        for mode, stype, stream_list in (
            ("model_only", "SYNTHETIC_TENSOR", [1]),
            ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK", [1, 2, 4]),
        ):
            for n_cam in stream_list:
                bench_rows.extend(_bench_callable(
                    _run_pt_cuda, backend="pytorch_cuda_fp16", precision="FP16", mode=mode,
                    source_type=stype, streams=n_cam, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=8,
                ))
        if args.include_batched:
            for mode, stype in (
                ("model_only", "SYNTHETIC_TENSOR"),
                ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK"),
            ):
                bench_rows.extend(_bench_batched(
                    _run_pt_cuda, backend="pytorch_cuda_fp16_b4", precision="FP16", mode=mode,
                    source_type=stype, streams=4, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=8,
                ))
        if args.include_async_batched:
            pinned_host = torch.empty((4, 3, args.imgsz, args.imgsz), dtype=torch.float32, pin_memory=True)

            def _run_pt_cuda_pinned(inp: np.ndarray) -> None:
                pinned_host.copy_(torch.from_numpy(inp))
                with torch.no_grad():
                    pt_cuda(pinned_host.to("cuda", dtype=torch.float16, non_blocking=True))

            bench_rows.extend(_bench_batched_async(
                _run_pt_cuda_pinned, backend="pytorch_cuda_fp16_b4_async", precision="FP16",
                mode="file_end_to_end_async", source_type="LOCAL_AVI_FILE_PLAYBACK",
                streams=4, videos=bench_paths, imgsz=args.imgsz,
                duration_s=args.duration, repeats=args.repeats, warmup_iters=8,
            ))

    # PyTorch CPU FP32
    if run_all_backends or "pytorch_cpu" in selected_backends:
        def _run_pt_cpu(inp: np.ndarray) -> None:
            with torch.no_grad():
                pt_model_cpu(torch.from_numpy(inp))

        bench_rows.extend(_bench_callable(
            _run_pt_cpu, backend="pytorch_cpu_fp32", precision="FP32", mode="model_only",
            source_type="SYNTHETIC_TENSOR", streams=1, videos=bench_paths, imgsz=args.imgsz,
            duration_s=args.duration, repeats=args.repeats, warmup_iters=3, fast_blob=args.fast_letterbox,
        ))
        bench_rows.extend(_bench_callable(
            _run_pt_cpu, backend="pytorch_cpu_fp32", precision="FP32", mode="file_end_to_end",
            source_type="LOCAL_AVI_FILE_PLAYBACK", streams=1, videos=bench_paths, imgsz=args.imgsz,
            duration_s=args.duration, repeats=args.repeats, warmup_iters=3, fast_blob=args.fast_letterbox,
        ))

    # ONNX Runtime CPU FP32 (1, 2, 4 streams)
    if ort_sess is not None and (run_all_backends or selected_backends & {"onnxruntime_cpu", "ort_b4_async"}):
        in_name = ort_sess.get_inputs()[0].name
        out_name = ort_sess.get_outputs()[0].name

        def _run_ort_cpu(inp: np.ndarray) -> None:
            ort_sess.run([out_name], {in_name: inp})

        if run_all_backends or "onnxruntime_cpu" in selected_backends:
            for mode, stype, stream_list in (
                ("model_only", "SYNTHETIC_TENSOR", [1]),
                ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK", [1, 2, 4]),
            ):
                for n_cam in stream_list:
                    bench_rows.extend(_bench_callable(
                        _run_ort_cpu, backend="onnxruntime_cpu_fp32", precision="FP32", mode=mode,
                        source_type=stype, streams=n_cam, videos=bench_paths, imgsz=args.imgsz,
                        duration_s=args.duration, repeats=args.repeats, warmup_iters=3, fast_blob=args.fast_letterbox,
                    ))
        if ort_b4_sess is not None:
            b4_in, b4_out = ort_b4_sess.get_inputs()[0].name, ort_b4_sess.get_outputs()[0].name
            if run_all_backends or "onnxruntime_cpu" in selected_backends:
                for mode, stype in (
                    ("model_only", "SYNTHETIC_TENSOR"),
                    ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK"),
                ):
                    bench_rows.extend(_bench_batched(
                        lambda inp: ort_b4_sess.run([b4_out], {b4_in: inp}),
                        backend="onnxruntime_cpu_fp32_b4", precision="FP32", mode=mode,
                        source_type=stype, streams=4, videos=bench_paths, imgsz=args.imgsz,
                        duration_s=args.duration, repeats=args.repeats, warmup_iters=3, fast_blob=args.fast_letterbox,
                    ))
            if args.include_async_batched:
                bench_rows.extend(_bench_batched_async(
                    lambda inp: ort_b4_sess.run([b4_out], {b4_in: inp})[0],
                    backend="onnxruntime_cpu_fp32_b4_async", precision="FP32",
                    mode="file_end_to_end_async", source_type="LOCAL_AVI_FILE_PLAYBACK",
                    streams=4, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
                    postprocess=post_fn, fast_blob=args.fast_letterbox,
                ))

    # OpenVINO CPU FP32 (1, 2, 4 streams)
    if ov_compiled is not None and (run_all_backends or selected_backends & {"openvino_cpu", "openvino_b4_async"}):
        ov_req = ov_compiled.create_infer_request()

        def _run_ov_cpu(inp: np.ndarray) -> None:
            ov_req.infer({0: inp})

        if run_all_backends or "openvino_cpu" in selected_backends:
            for mode, stype, stream_list in (
                ("model_only", "SYNTHETIC_TENSOR", [1]),
                ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK", [1, 2, 4]),
            ):
                for n_cam in stream_list:
                    bench_rows.extend(_bench_callable(
                        _run_ov_cpu, backend="openvino_cpu_fp32", precision="FP32", mode=mode,
                        source_type=stype, streams=n_cam, videos=bench_paths, imgsz=args.imgsz,
                        duration_s=args.duration, repeats=args.repeats, warmup_iters=3, fast_blob=args.fast_letterbox,
                    ))
        if ov_b4_compiled is not None:
            ov_b4_req = ov_b4_compiled.create_infer_request()
            if run_all_backends or "openvino_cpu" in selected_backends:
                for mode, stype in (
                    ("model_only", "SYNTHETIC_TENSOR"),
                    ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK"),
                ):
                    bench_rows.extend(_bench_batched(
                        lambda inp: ov_b4_req.infer({0: inp}),
                        backend="openvino_cpu_fp32_b4_throughput", precision="FP32", mode=mode,
                        source_type=stype, streams=4, videos=bench_paths, imgsz=args.imgsz,
                        duration_s=args.duration, repeats=args.repeats, warmup_iters=3, fast_blob=args.fast_letterbox,
                    ))
            if args.include_async_batched:
                def run_openvino_batch(inp: np.ndarray) -> np.ndarray:
                    if args.ov_share_batch_tensors:
                        # The scheduler owns a writable contiguous buffer and completes NMS
                        # before it makes the next call on this infer request.
                        result = ov_b4_req.infer({0: inp}, share_inputs=True, share_outputs=True)
                    else:
                        result = ov_b4_req.infer({0: inp})
                    return np.asarray(next(iter(result.values())))

                bench_rows.extend(_bench_batched_async(
                    run_openvino_batch,
                    backend="openvino_cpu_fp32_b4_throughput_async", precision="FP32",
                    mode="file_end_to_end_async", source_type="LOCAL_AVI_FILE_PLAYBACK",
                    streams=4, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
                    postprocess=post_fn, fast_blob=args.fast_letterbox,
                ))

    bench_report = {
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "scope_notice": "Local AVI file replay and synthetic tensor model-only benchmarks at imgsz=640. NOT physical RTSP camera evidence.",
        "environment": export_report["environment"],
        "cpu_tuning": {
            "fast_letterbox": bool(args.fast_letterbox),
            "include_nms": bool(args.include_nms),
            "ov_streams": args.ov_streams,
            "ov_threads": args.ov_threads,
            "ov_share_batch_tensors": args.ov_share_batch_tensors,
            "ort_threads": args.ort_threads,
            "thread_limits_applied": thread_limits,
            "backends_filter": sorted(selected_backends),
        },
        "source_checkpoint": export_report["source_checkpoint"],
        "input_videos_sha256": bench_video_hashes,
        "blocked_backends": blocked_backends,
        "benchmarks": bench_rows,
    }
    args.bench_receipt.parent.mkdir(parents=True, exist_ok=True)
    with args.bench_receipt.open("x", encoding="utf-8") as receipt:
        json.dump(bench_report, receipt, indent=2, ensure_ascii=False)
        receipt.write("\n")
    print(f"Wrote export receipt -> {args.export_receipt}")
    print(f"Wrote bench receipt  -> {args.bench_receipt} ({len(bench_rows)} rows)")
    failed_stream = any(row.get("status") in {"STREAM_FAILURE", "NO_FRAMES_PROCESSED"} for row in bench_rows)
    return 1 if parity_failed or failed_stream else 0


if __name__ == "__main__":
    raise SystemExit(main())
