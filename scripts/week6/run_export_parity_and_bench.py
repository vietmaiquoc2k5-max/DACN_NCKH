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
import queue
import shutil
import statistics
import subprocess
import sys
import threading
import time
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


def _letterbox(img: np.ndarray, size: int = 640) -> np.ndarray:
    h, w = img.shape[:2]
    scale = min(size / h, size / w)
    nh, nw = int(round(h * scale)), int(round(w * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    dh, dw = (size - nh) / 2.0, (size - nw) / 2.0
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    bordered = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    rgb = cv2.cvtColor(bordered, cv2.COLOR_BGR2RGB)
    chw = np.transpose(rgb, (2, 0, 1)).astype(np.float32) / 255.0
    return np.ascontiguousarray(chw[None, ...])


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

    if len(ref_raws) != len(cand_raws):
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
                    inp = _letterbox(frame, imgsz)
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
                    batch_buf[s_idx] = _letterbox(frame, imgsz)[0]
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
) -> list[dict[str, Any]]:
    """Benchmark N-stream bounded-queue parallel decode/preprocess feeding batched inference."""
    proc = psutil.Process(os.getpid())
    rows: list[dict[str, Any]] = []
    batch_buf = np.zeros((streams, 3, imgsz, imgsz), dtype=np.float32)

    for rep in range(1, repeats + 1):
        for _ in range(warmup_iters):
            fn(batch_buf)
        if "cuda" in backend and torch.cuda.is_available():
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()

        stop_event = threading.Event()
        stream_queues: list[queue.Queue[np.ndarray]] = [
            queue.Queue(maxsize=queue_maxsize) for _ in range(streams)
        ]
        worker_errors: list[BaseException] = []

        def _producer(s_idx: int) -> None:
            cap = None if synthetic_mode else cv2.VideoCapture(str(videos[s_idx % len(videos)]))
            try:
                dummy_item = np.zeros((3, imgsz, imgsz), dtype=np.float32)
                while not stop_event.is_set():
                    if synthetic_mode:
                        item = dummy_item
                    else:
                        ok, frame = cap.read()
                        if not ok or frame is None:
                            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                            ok, frame = cap.read()
                            if not ok or frame is None:
                                raise RuntimeError(f"Failed reading stream {s_idx}")
                        item = _letterbox(frame, imgsz)[0]
                    while not stop_event.is_set():
                        try:
                            stream_queues[s_idx].put(item, timeout=0.05)
                            break
                        except queue.Full:
                            continue
            except BaseException as exc:
                worker_errors.append(exc)
                stop_event.set()
            finally:
                if cap is not None:
                    cap.release()

        workers = [threading.Thread(target=_producer, args=(i,), daemon=True) for i in range(streams)]
        for t in workers:
            t.start()

        # Pre-fill one frame per stream before starting clock
        for q in stream_queues:
            while not stop_event.is_set():
                try:
                    _ = q.get(timeout=0.05)
                    break
                except queue.Empty:
                    continue

        proc.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None)
        lat_ms: list[float] = []
        per_stream_counts = [0] * streams
        t_start = time.perf_counter()

        try:
            while (time.perf_counter() - t_start) < duration_s and not worker_errors:
                t0 = time.perf_counter()
                for s_idx, q in enumerate(stream_queues):
                    batch_buf[s_idx] = q.get(timeout=2.0)
                fn(batch_buf)
                if "cuda" in backend and torch.cuda.is_available():
                    torch.cuda.synchronize()
                lat_ms.append((time.perf_counter() - t0) * 1000.0)
                for s_idx in range(streams):
                    per_stream_counts[s_idx] += 1
        finally:
            stop_event.set()
            for q in stream_queues:
                while True:
                    try:
                        q.get_nowait()
                    except queue.Empty:
                        break
            for t in workers:
                t.join(timeout=5.0)

        if worker_errors:
            raise RuntimeError(f"Async decode worker failure: {worker_errors[0]}")

        elapsed = time.perf_counter() - t_start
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
            "dropped_frames": 0,
            "queue_depth": streams * queue_maxsize,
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
    args = parser.parse_args(argv)

    from ultralytics import YOLO

    args.work_dir = args.work_dir.resolve()
    args.checkpoint = args.checkpoint.resolve()
    args.work_dir.mkdir(parents=True, exist_ok=True)
    ckpt_sha = _sha256_file(args.checkpoint)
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
        sess_opts.intra_op_num_threads = max(1, os.cpu_count() // 2 if os.cpu_count() else 4)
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
            "execution_device": "CPU",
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
            "status": "BLOCKED_ENVIRONMENT" if "CUDAExecutionProvider" not in ort_providers else "AVAILABLE",
            "exit_code": 3 if "CUDAExecutionProvider" not in ort_providers else 0,
            "reason": f"Available ORT providers={ort_providers} (no CUDAExecutionProvider)",
        },
        "openvino_gpu": {
            "status": "BLOCKED_ENVIRONMENT" if "GPU" not in ov_devices else "AVAILABLE",
            "exit_code": 3 if "GPU" not in ov_devices else 0,
            "reason": f"OpenVINO available_devices={ov_devices} (no GPU device)",
        },
        "tensorrt_fp16": {
            "status": "BLOCKED_ENVIRONMENT" if not has_trt else "AVAILABLE",
            "exit_code": 3 if not has_trt else 0,
            "reason": "No module named 'tensorrt'; trtexec/nvcc unavailable on host" if not has_trt else "Available",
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
            s_opts_b4.intra_op_num_threads = max(1, os.cpu_count() // 2 if os.cpu_count() else 4)
            ort_b4_sess = ort.InferenceSession(str(onnx_b4_path), sess_options=s_opts_b4, providers=["CPUExecutionProvider"])
            ort_b4_sess.disable_fallback()
            b4_in, b4_out = ort_b4_sess.get_inputs()[0].name, ort_b4_sess.get_outputs()[0].name
            ort_b4_raws: list[np.ndarray] = []
            for batch_inp in parity_batches:
                res_b4 = ort_b4_sess.run([b4_out], {b4_in: batch_inp})[0]
                for idx in range(res_b4.shape[0]):
                    ort_b4_raws.append(res_b4[idx : idx + 1])
            ort_b4_parity = _compare_outputs(ref_raws[: len(ort_b4_raws)], ort_b4_raws)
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
                ov_b4_compiled = core_b4.compile_model(
                    core_b4.read_model(str(ov_b4_xml)), "CPU", {"PERFORMANCE_HINT": "THROUGHPUT"}
                )
                ov_b4_req = ov_b4_compiled.create_infer_request()
                ov_b4_raws: list[np.ndarray] = []
                for batch_inp in parity_batches:
                    res_b4 = np.asarray(next(iter(ov_b4_req.infer({0: batch_inp}).values())))
                    for idx in range(res_b4.shape[0]):
                        ov_b4_raws.append(res_b4[idx : idx + 1])
                ov_b4_parity = _compare_outputs(ref_raws[: len(ov_b4_raws)], ov_b4_raws)
                ov_b4_parity.update({
                    "status": "PARITY_VERIFIED" if ov_b4_parity["parity_pass_fp32"] else "PARITY_FAILED",
                    "execution_device": "CPU", "performance_hint": "THROUGHPUT",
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
    args.export_receipt.write_text(json.dumps(export_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3. 1 / 2 / 4-Camera Benchmarks (Model-Only & End-to-End Local File Playback)
    bench_paths = [ROOT / p for p in BENCH_VIDEOS]
    bench_video_hashes = {p: _sha256_file(ROOT / p) for p in BENCH_VIDEOS}
    bench_rows: list[dict[str, Any]] = []

    # PyTorch CUDA FP16
    if torch.cuda.is_available():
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
    def _run_pt_cpu(inp: np.ndarray) -> None:
        with torch.no_grad():
            pt_model_cpu(torch.from_numpy(inp))

    bench_rows.extend(_bench_callable(
        _run_pt_cpu, backend="pytorch_cpu_fp32", precision="FP32", mode="model_only",
        source_type="SYNTHETIC_TENSOR", streams=1, videos=bench_paths, imgsz=args.imgsz,
        duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
    ))
    bench_rows.extend(_bench_callable(
        _run_pt_cpu, backend="pytorch_cpu_fp32", precision="FP32", mode="file_end_to_end",
        source_type="LOCAL_AVI_FILE_PLAYBACK", streams=1, videos=bench_paths, imgsz=args.imgsz,
        duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
    ))

    # ONNX Runtime CPU FP32 (1, 2, 4 streams)
    if ort_sess is not None:
        in_name = ort_sess.get_inputs()[0].name
        out_name = ort_sess.get_outputs()[0].name

        def _run_ort_cpu(inp: np.ndarray) -> None:
            ort_sess.run([out_name], {in_name: inp})

        for mode, stype, stream_list in (
            ("model_only", "SYNTHETIC_TENSOR", [1]),
            ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK", [1, 2, 4]),
        ):
            for n_cam in stream_list:
                bench_rows.extend(_bench_callable(
                    _run_ort_cpu, backend="onnxruntime_cpu_fp32", precision="FP32", mode=mode,
                    source_type=stype, streams=n_cam, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
                ))
        if ort_b4_sess is not None:
            b4_in, b4_out = ort_b4_sess.get_inputs()[0].name, ort_b4_sess.get_outputs()[0].name
            for mode, stype in (
                ("model_only", "SYNTHETIC_TENSOR"),
                ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK"),
            ):
                bench_rows.extend(_bench_batched(
                    lambda inp: ort_b4_sess.run([b4_out], {b4_in: inp}),
                    backend="onnxruntime_cpu_fp32_b4", precision="FP32", mode=mode,
                    source_type=stype, streams=4, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
                ))
            if args.include_async_batched:
                bench_rows.extend(_bench_batched_async(
                    lambda inp: ort_b4_sess.run([b4_out], {b4_in: inp}),
                    backend="onnxruntime_cpu_fp32_b4_async", precision="FP32",
                    mode="file_end_to_end_async", source_type="LOCAL_AVI_FILE_PLAYBACK",
                    streams=4, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
                ))

    # OpenVINO CPU FP32 (1, 2, 4 streams)
    if ov_compiled is not None:
        ov_req = ov_compiled.create_infer_request()

        def _run_ov_cpu(inp: np.ndarray) -> None:
            ov_req.infer({0: inp})

        for mode, stype, stream_list in (
            ("model_only", "SYNTHETIC_TENSOR", [1]),
            ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK", [1, 2, 4]),
        ):
            for n_cam in stream_list:
                bench_rows.extend(_bench_callable(
                    _run_ov_cpu, backend="openvino_cpu_fp32", precision="FP32", mode=mode,
                    source_type=stype, streams=n_cam, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
                ))
        if ov_b4_compiled is not None:
            ov_b4_req = ov_b4_compiled.create_infer_request()
            for mode, stype in (
                ("model_only", "SYNTHETIC_TENSOR"),
                ("file_end_to_end", "LOCAL_AVI_FILE_PLAYBACK"),
            ):
                bench_rows.extend(_bench_batched(
                    lambda inp: ov_b4_req.infer({0: inp}),
                    backend="openvino_cpu_fp32_b4_throughput", precision="FP32", mode=mode,
                    source_type=stype, streams=4, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
                ))
            if args.include_async_batched:
                bench_rows.extend(_bench_batched_async(
                    lambda inp: ov_b4_req.infer({0: inp}),
                    backend="openvino_cpu_fp32_b4_throughput_async", precision="FP32",
                    mode="file_end_to_end_async", source_type="LOCAL_AVI_FILE_PLAYBACK",
                    streams=4, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=3,
                ))

    bench_report = {
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "scope_notice": "Local AVI file replay and synthetic tensor model-only benchmarks at imgsz=640. NOT physical RTSP camera evidence.",
        "environment": export_report["environment"],
        "source_checkpoint": export_report["source_checkpoint"],
        "input_videos_sha256": bench_video_hashes,
        "blocked_backends": blocked_backends,
        "benchmarks": bench_rows,
    }
    args.bench_receipt.parent.mkdir(parents=True, exist_ok=True)
    args.bench_receipt.write_text(json.dumps(bench_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote export receipt -> {args.export_receipt}")
    print(f"Wrote bench receipt  -> {args.bench_receipt} ({len(bench_rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
