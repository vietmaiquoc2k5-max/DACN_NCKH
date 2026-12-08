"""Reproducible FireWatch V2.1 profiler: model-only, quick-sweep, full-v21, and rtsp-4cam."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlsplit

from contextlib import closing
from functools import lru_cache

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _default_onnx_path() -> Optional[Path]:
    env_val = os.environ.get("FIREWATCH_ONNX_MODEL_PATH", "").strip()
    candidates = [Path(env_val)] if env_val else []
    candidates.append(PROJECT_ROOT / "firewatch-best-416.onnx")
    for cand in candidates:
        if cand and cand.is_file():
            return cand
    return candidates[0] if candidates else None


PT_DEFAULT = PROJECT_ROOT / "best.pt"


def _sha256_file(path: Path) -> Optional[str]:
    if not path or not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_provenance() -> dict[str, Any]:
    def _run(cmd: list[str]) -> str:
        try:
            return subprocess.check_output(cmd, cwd=PROJECT_ROOT, stderr=subprocess.DEVNULL, text=True).strip()
        except Exception:
            return ""

    sha = _run(["git", "rev-parse", "HEAD"])
    diff_txt = _run(["git", "diff", "HEAD"])
    dirty_sha = hashlib.sha256(diff_txt.encode("utf-8")).hexdigest() if diff_txt else None
    return {"git_sha": sha or None, "dirty_diff_sha": dirty_sha}


def _env_provenance() -> dict[str, Any]:
    info: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu_processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "opencv": cv2.__version__,
    }
    try:
        import torch

        info["torch"] = torch.__version__
        info["cuda_available"] = bool(torch.cuda.is_available())
        info["cuda_version"] = getattr(torch.version, "cuda", None)
        info["gpu_name"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except Exception as exc:
        info["torch_error"] = repr(exc)
    try:
        import onnxruntime as ort

        info["onnxruntime"] = ort.__version__
        info["ort_providers"] = ort.get_available_providers()
    except Exception as exc:
        info["onnxruntime_error"] = repr(exc)
    return info


def _percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(float(s[idx]), 3)


@lru_cache(maxsize=1)
def _windows_process_memory_reader():
    """Create the ctypes types and function prototype once per process."""
    import ctypes
    from ctypes import wintypes

    class ProcessMemoryCountersEx(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
            ("PrivateUsage", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    current_process = kernel32.GetCurrentProcess
    current_process.argtypes = ()
    current_process.restype = wintypes.HANDLE
    query = kernel32.K32GetProcessMemoryInfo
    query.argtypes = (wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCountersEx), wintypes.DWORD)
    query.restype = wintypes.BOOL
    handle = current_process()

    def read() -> tuple[Optional[float], Optional[float], Optional[str]]:
        counters = ProcessMemoryCountersEx()
        counters.cb = ctypes.sizeof(counters)
        if not query(handle, ctypes.byref(counters), counters.cb):
            return None, None, f"K32GetProcessMemoryInfo failed (last_error={ctypes.get_last_error()})"
        mib = 1024 * 1024
        return round(counters.WorkingSetSize / mib, 2), round(counters.PrivateUsage / mib, 2), None

    return read


def _process_memory_stats() -> tuple[Optional[float], Optional[float], Optional[str]]:
    """Read process RSS and Windows private commit in MiB."""
    try:
        if os.name == "nt":
            return _windows_process_memory_reader()()
        import psutil

        return round(psutil.Process().memory_info().rss / (1024 * 1024), 2), None, None
    except (OSError, ImportError, AttributeError) as exc:
        return None, None, f"Process memory measurement unavailable: {type(exc).__name__}"


def _rss_mib() -> tuple[Optional[float], Optional[str]]:
    rss, _, reason = _process_memory_stats()
    return rss, reason


def _vram_stats(*, cuda_profile: bool = True) -> dict[str, Optional[float]]:
    out: dict[str, Optional[float]] = {
        "torch_vram_allocated_mib": None,
        "torch_vram_reserved_mib": None,
        "torch_vram_allocated_peak_mib": None,
        "torch_vram_reserved_peak_mib": None,
        "device_vram_used_mib": None,
        "device_vram_total_mib": None,
        "gpu_util_pct": None,
    }
    try:
        import torch

        if cuda_profile and torch.cuda.is_available():
            out["torch_vram_allocated_mib"] = round(torch.cuda.memory_allocated() / (1024 * 1024), 2)
            out["torch_vram_reserved_mib"] = round(torch.cuda.memory_reserved() / (1024 * 1024), 2)
            out["torch_vram_allocated_peak_mib"] = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2)
            out["torch_vram_reserved_peak_mib"] = round(torch.cuda.max_memory_reserved() / (1024 * 1024), 2)
    except Exception:
        pass
    try:
        raw = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        ).strip().splitlines()[0]
        parts = [float(x.strip()) for x in raw.split(",")]
        if len(parts) >= 3:
            out["gpu_util_pct"] = parts[0]
            out["device_vram_used_mib"] = parts[1]
            out["device_vram_total_mib"] = parts[2]
    except Exception:
        pass
    return out


def _vram_mib() -> Optional[float]:
    return _vram_stats()["torch_vram_allocated_mib"]


def _make_synthetic_video(path: Path, *, fps: int = 30, seconds: int = 8, width: int = 640, height: int = 360) -> Path:
    fourcc = cv2.VideoWriter_fourcc(*"MJPG")
    writer = cv2.VideoWriter(str(path), fourcc, float(fps), (width, height))
    assert writer.isOpened(), f"Failed to create synthetic video {path}"
    rng = np.random.default_rng(42)
    base = rng.integers(20, 80, size=(height, width, 3), dtype=np.uint8)
    for i in range(fps * seconds):
        frame = base.copy()
        x = (i * 11) % (width - 80)
        y = 80 + ((i * 5) % (height - 160))
        cv2.rectangle(frame, (x, y), (x + 64, y + 64), (0, 140, 255), -1)
        writer.write(frame)
    writer.release()
    return path


def profile_model_only(*, onnx_path: Optional[Path], pt_path: Path, iters: int = 80) -> list[dict[str, Any]]:
    """Measure pure model inference latency without capture/tracking/JPEG overhead."""
    from src.detector import SharedFireSmokeDetector

    rng = np.random.default_rng(123)
    frame = rng.integers(0, 255, size=(360, 640, 3), dtype=np.uint8)
    rows: list[dict[str, Any]] = []

    if onnx_path and onnx_path.is_file():
        det = SharedFireSmokeDetector(model_path=str(onnx_path), conf_threshold=0.35, imgsz=416, iou_threshold=0.45)
        for _ in range(10):
            det.detect_frame_result(frame, imgsz=416)
        times = []
        for _ in range(iters):
            t0 = time.perf_counter()
            det.detect_frame_result(frame, imgsz=416)
            times.append((time.perf_counter() - t0) * 1000.0)
        rows.append({
            "backend": "onnx-cpu",
            "imgsz": 416,
            "iters": iters,
            "mean_ms": round(statistics.mean(times), 3),
            "p50_ms": _percentile(times, 50),
            "p95_ms": _percentile(times, 95),
            "fps": round(1000.0 / statistics.mean(times), 2),
        })

    import torch

    if torch.cuda.is_available() and pt_path.is_file():
        for sz in (416, 640, 832):
            det = SharedFireSmokeDetector(model_path=str(pt_path), conf_threshold=0.35, imgsz=sz, iou_threshold=0.45, device="cuda:0")
            for _ in range(10):
                det.detect_frame_result(frame, imgsz=sz)
            times = []
            for _ in range(iters):
                t0 = time.perf_counter()
                det.detect_frame_result(frame, imgsz=sz)
                times.append((time.perf_counter() - t0) * 1000.0)
            rows.append({
                "backend": "pytorch-cuda-fp16",
                "imgsz": sz,
                "iters": iters,
                "mean_ms": round(statistics.mean(times), 3),
                "p50_ms": _percentile(times, 50),
                "p95_ms": _percentile(times, 95),
                "fps": round(1000.0 / statistics.mean(times), 2),
            })
    return rows


def benchmark_multicam(
    *,
    backend: str,
    model_path: Path,
    cam_count: int,
    imgsz: int,
    warmup_s: float,
    measure_s: float,
    reps: int,
    inference_fps: int = 30,
    display_count: Optional[int] = None,
    gpu_batch_size: int = 4,
    gpu_batch_wait_ms: float = 2.0,
    video_path: Optional[Path] = None,
    rtsp_urls: Optional[list[str]] = None,
    exercise_reconnect: bool = False,
    ort_threads: Optional[int] = None,
    telemetry_path: Optional[Path] = None,
    require_ai_healthy_start: bool = False,
) -> dict[str, Any]:
    from src.camera_manager import MultiCameraManager
    from src.detector import SharedFireSmokeDetector

    device = "cuda:0" if backend == "pytorch-cuda-fp16" else "cpu"
    source_type = "IP_CAMERA" if rtsp_urls else "VIDEO_TEST"
    rep_rows = []
    for rep in range(1, reps + 1):
        with tempfile.TemporaryDirectory() as td:
            db_path = str(Path(td) / "bench.db")
            detector = SharedFireSmokeDetector(
                model_path=str(model_path),
                conf_threshold=0.35,
                imgsz=imgsz,
                iou_threshold=0.45,
                device=device,
                gpu_batch_size=gpu_batch_size,
                gpu_batch_wait_ms=gpu_batch_wait_ms,
                onnx_intra_op_threads=ort_threads,
            )
            info = detector.get_model_info()
            if not info["loaded"] or (device.startswith("cuda") and not info["half_precision"]):
                raise RuntimeError(f"Requested backend/precision unavailable: {backend}")
            mgr = MultiCameraManager(model_path=str(model_path), detector=detector, db_path=db_path, auto_assign_videos=False)
            mgr.settings.imgsz = imgsz
            mgr.settings.high_res_video_test_demo = False
            mgr.settings.target_fps_per_cam = inference_fps
            mgr.settings.frame_skip = 1
            cam_ids = [f"CAM-{10 + i:02d}" for i in range(cam_count)]
            for i, cid in enumerate(cam_ids):
                src = rtsp_urls[i % len(rtsp_urls)] if rtsp_urls else str(video_path)
                mgr.add_camera(
                    name=cid,
                    source=src,
                    source_type=source_type,
                    inference_fps=inference_fps,
                    camera_id=cid,
                    telegram_enabled=False,
                )
            if display_count is not None:
                mgr.set_displayed_cameras(set(cam_ids[:display_count]), client_id="bench")
            else:
                mgr.set_displayed_cameras(set(cam_ids), client_id="bench")
            started = time.monotonic()
            ready_at = {}

            def snapshots() -> dict[str, Any]:
                return {c: mgr.workers[c].get_snapshot() for c in cam_ids}

            def is_running(snapshot: dict[str, Any]) -> bool:
                return snapshot["lifecycle_state"] == "RUNNING" and snapshot["captured_frames"] > 0

            def worker_counts() -> dict[str, int]:
                workers = [mgr.workers[c] for c in cam_ids]
                scheduler = detector.get_scheduler_metrics()
                return {
                    "capture": sum(bool(w.thread and w.thread.is_alive()) for w in workers),
                    "inference": sum(bool(w.infer_thread and w.infer_thread.is_alive()) for w in workers),
                    "scheduler": int(scheduler is not None and scheduler["worker_alive"]),
                }

            elapsed = 0.0
            all_running_at_start = False
            disconnects = set()
            reconnect = None
            sqlite_integrity = None
            cleanup_workers = None
            worker_shortfall_samples = 0
            q_max = dict.fromkeys(cam_ids, 0)
            gpu_queue_max = None
            rss_peak = private_peak = device_peak = None
            device_stats = {}
            start_st = snapshots()
            try:
                mgr.start_monitoring(cam_ids)
                while time.monotonic() < started + 30.0:
                    cur = snapshots()
                    for c, snapshot in cur.items():
                        if is_running(snapshot):
                            ready_at.setdefault(c, round(time.monotonic() - started, 3))
                    if all(is_running(snapshot) for snapshot in cur.values()):
                        break
                    time.sleep(0.15)

                if len(ready_at) == cam_count:
                    time.sleep(warmup_s)
                start_st = snapshots()
                all_running_at_start = all(is_running(snapshot) for snapshot in start_st.values())
                all_ai_healthy_at_start = all(
                    snapshot.get("ai_health") == "AI_HEALTHY" and snapshot.get("inference_worker_alive") is True
                    for snapshot in start_st.values()
                )
                measurement_ready = all_running_at_start and (
                    not require_ai_healthy_start or all_ai_healthy_at_start
                )
                t0 = time.monotonic()
                if device.startswith("cuda"):
                    import torch

                    torch.cuda.reset_peak_memory_stats()
                next_device_sample = t0
                next_telemetry_sample = t0
                while measurement_ready and time.monotonic() - t0 < measure_s:
                    cur = snapshots()
                    for c, snapshot in cur.items():
                        q_max[c] = max(q_max[c], int(snapshot["queue_depth"]))
                        if not is_running(snapshot) or snapshot.get("capture_generation") != start_st[c].get("capture_generation"):
                            disconnects.add(c)
                        scheduler = snapshot.get("gpu_scheduler")
                        if scheduler is not None:
                            gpu_queue_max = max(gpu_queue_max or 0, scheduler["queue_depth"])
                    rss, private, _ = _process_memory_stats()
                    if rss is not None:
                        rss_peak = rss if rss_peak is None else max(rss_peak, rss)
                    if private is not None:
                        private_peak = private if private_peak is None else max(private_peak, private)
                    if device.startswith("cuda") and time.monotonic() >= next_device_sample:
                        device_stats = _vram_stats(cuda_profile=False)
                        device_sample = device_stats["device_vram_used_mib"]
                        if device_sample is not None:
                            device_peak = device_sample if device_peak is None else max(device_peak, device_sample)
                        next_device_sample = time.monotonic() + 2.0
                    if telemetry_path is not None and time.monotonic() >= next_telemetry_sample:
                        counts = worker_counts()
                        worker_shortfall_samples += int(
                            counts["capture"] != cam_count or counts["inference"] != cam_count
                            or (info["gpu_batch_size"] > 1 and counts["scheduler"] != 1)
                        )
                        fields = (
                            "lifecycle_state", "actual_capture_fps", "actual_inference_fps", "infer_ms",
                            "latency_p50_ms", "frame_age_at_inference_ms", "last_successful_inference_age_seconds",
                            "latency_p95_ms", "frame_coverage", "processed_frames", "captured_frames",
                            "measured_max_inference_gap_seconds", "queue_depth", "inference_failure_count",
                            "inference_timeout_count", "ai_health", "reconnect_attempts",
                        )
                        torch_memory = {}
                        if device.startswith("cuda"):
                            torch_memory = {
                                "torch_vram_allocated_mib": torch.cuda.memory_allocated() / (1024 * 1024),
                                "torch_vram_reserved_mib": torch.cuda.memory_reserved() / (1024 * 1024),
                            }
                        row = {
                            "repeat": rep, "elapsed_seconds": round(time.monotonic() - t0, 3),
                            "worker_counts": counts, "rss_mib": rss,
                            "process_private_mib": private,
                            "device_vram_used_sample_mib": device_stats.get("device_vram_used_mib"),
                            "gpu_utilization_sample_pct": device_stats.get("gpu_util_pct"),
                            **torch_memory,
                            "gpu_scheduler": cur[cam_ids[0]].get("gpu_scheduler"),
                            "cameras": {c: {key: snap.get(key) for key in fields} for c, snap in cur.items()},
                        }
                        with telemetry_path.open("a", encoding="utf-8") as stream:
                            stream.write(json.dumps(row) + "\n")
                        next_telemetry_sample += 5.0
                    time.sleep(0.25)
                elapsed = time.monotonic() - t0 if measurement_ready else 0.0
                end_st = snapshots()
                rss_val, private_val, rss_reason = _process_memory_stats()
                vstats = _vram_stats(cuda_profile=device.startswith("cuda")) if device.startswith("cuda") else None
                if exercise_reconnect and measurement_ready:
                    camera = cam_ids[0]
                    t_reconnect = time.monotonic()
                    mgr.reconnect_camera(camera)
                    current = mgr.workers[camera].get_snapshot()
                    while time.monotonic() - t_reconnect < 30.0 and current["processed_frames"] == 0:
                        time.sleep(0.1)
                        current = mgr.workers[camera].get_snapshot()
                    reconnect = {
                        "camera": camera, "method": "manual camera stop/start, publisher kept running",
                        "seconds": round(time.monotonic() - t_reconnect, 3),
                        "success": is_running(current) and current["processed_frames"] > 0,
                        "other_cameras_progress": {
                            c: snapshot["processed_frames"] - end_st[c]["processed_frames"]
                            for c, snapshot in snapshots().items() if c != camera
                        },
                    }
            finally:
                if hasattr(mgr, "close") and hasattr(detector, "close"):
                    mgr.close()
                else:
                    mgr.stop_monitoring()
                    scheduler = getattr(detector, "_batch_scheduler", None)
                    if scheduler is not None:
                        scheduler.stop()

            if telemetry_path is not None:
                cleanup_workers = worker_counts()
                with closing(sqlite3.connect(Path(db_path).as_uri() + "?mode=ro", uri=True)) as connection:
                    sqlite_integrity = [row[0] for row in connection.execute("PRAGMA integrity_check")]

            streams = []
            for c in cam_ids:
                s0, s1 = start_st[c], end_st[c]
                account0, account1 = s0["inference_accounting"], s1["inference_accounting"]
                proc = account1["inference_frames_processed"] - account0["inference_frames_processed"]
                cap = max(0, int(s1["captured_frames"]) - int(s0["captured_frames"]))
                if not is_running(s1) or s1.get("capture_generation") != s0.get("capture_generation"):
                    disconnects.add(c)
                samp_sk = int(s1["skips_sampling"]) - int(s0["skips_sampling"])
                rate_sk = int(s1["skips_rate_limit"]) - int(s0["skips_rate_limit"])
                q_ov = int(s1["skips_queue_overwrite"]) - int(s0["skips_queue_overwrite"])
                busy_sk = int(s1["skips_busy"]) - int(s0["skips_busy"])
                dec_sk = int(s1["skips_decode"]) - int(s0["skips_decode"])
                streams.append({
                    "cam_id": c,
                    "actual_fps": round(proc / elapsed, 3) if elapsed else None,
                    "startup_seconds": ready_at.get(c),
                    "state_at_start": s0["lifecycle_state"],
                    "state_at_end": s1["lifecycle_state"],
                    "inference_worker_alive_at_end": s1.get("inference_worker_alive"),
                    "ai_health_at_end": s1.get("ai_health"),
                    "timed_out": account1.get("inference_timed_out", 0) - account0.get("inference_timed_out", 0),
                    "inference_failures": account1["inference_errors"] - account0["inference_errors"],
                    "capture_fps": s1["capture_fps"],
                    "display_fps": s1.get("actual_display_fps"),
                    "frame_coverage": round(proc / cap, 4) if cap and elapsed else None,
                    "effective_imgsz": s1.get("effective_imgsz", s1.get("inference_imgsz")),
                    "captured_frames": cap,
                    "processed_frames": proc,
                    "skips_sampling": samp_sk,
                    "skips_rate_limit": rate_sk,
                    "skips_queue_overwrite": q_ov,
                    "skips_busy": busy_sk,
                    "skips_decode": dec_sk,
                    "loop_rewinds": int(s1.get("loop_rewinds", 0)) - int(s0.get("loop_rewinds", 0)),
                    "read_failures": int(s1.get("read_failures", 0)) - int(s0.get("read_failures", 0)),
                    "queue_depth_sampled_max": q_max[c] if elapsed else None,
                    "latency_p50_ms": s1.get("latency_p50_ms", 0.0),
                    "latency_p95_ms": s1.get("latency_p95_ms", 0.0),
                    "latency_sampling_method": s1.get("latency_sampling_method"),
                    "max_inference_gap_seconds": s1.get("max_inference_gap_seconds", 0.0),
                })

            measured_coverage = [row["frame_coverage"] for row in streams if row["frame_coverage"] is not None]
            valid = measurement_ready and not disconnects
            rep_rows.append({
                "rep": rep,
                "elapsed_s": round(elapsed, 3),
                "valid_steady_state": valid,
                "all_running_at_start": all_running_at_start,
                "all_ai_healthy_at_start": all_ai_healthy_at_start,
                "interrupted_cameras": sorted(disconnects),
                "starved_cameras": [row["cam_id"] for row in streams if elapsed and row["processed_frames"] == 0],
                "slowest_fps": min(row["actual_fps"] for row in streams) if elapsed else None,
                "aggregate_fps": round(sum(row["actual_fps"] for row in streams), 3) if elapsed else None,
                "frame_coverage_mean": round(statistics.mean(measured_coverage), 4) if measured_coverage else None,
                "latency_p50_max_ms": max(row["latency_p50_ms"] for row in streams) if elapsed else None,
                "latency_p95_max_ms": max(row["latency_p95_ms"] for row in streams) if elapsed else None,
                "rss_snapshot_mib": rss_val,
                "rss_sampled_max_mib": rss_peak,
                "process_private_snapshot_mib": private_val,
                "process_private_sampled_max_mib": private_peak,
                "rss_reason": rss_reason,
                "gpu_queue_sampled_max": gpu_queue_max,
                "gpu_scheduler_before": start_st[cam_ids[0]].get("gpu_scheduler"),
                "gpu_scheduler_after": end_st[cam_ids[0]].get("gpu_scheduler"),
                "device_vram_used_sampled_max_mib": device_peak,
                "vram": vstats,
                "reconnect": reconnect,
                "worker_shortfall_samples": worker_shortfall_samples if telemetry_path is not None else None,
                "cleanup_live_workers": cleanup_workers,
                "sqlite_integrity_check": sqlite_integrity,
                "backend_reported": info["backend"],
                "device_reported": info["device"],
                "gpu_batch_size": info.get("gpu_batch_size", 1),
                "gpu_batch_wait_ms": info.get("gpu_batch_wait_ms", 0.0),
                "display_count": cam_count if display_count is None else display_count,
                "ort_threads": info.get("onnx_intra_op_threads"),
                "streams": streams,
            })
            print(
                f"[REP_DONE] {backend} cams={cam_count} imgsz={imgsz} bs={info.get('gpu_batch_size', 1)} "
                f"wait={info.get('gpu_batch_wait_ms', 0.0)} disp={cam_count if display_count is None else display_count} "
                f"slowest={rep_rows[-1]['slowest_fps']} agg={rep_rows[-1]['aggregate_fps']} "
                f"p95={rep_rows[-1]['latency_p95_max_ms']}ms",
                flush=True,
            )

    valid_rows = [r for r in rep_rows if r["valid_steady_state"]]

    def mean(field: str, digits: int) -> Optional[float]:
        samples = [r[field] for r in valid_rows if r[field] is not None]
        return round(statistics.mean(samples), digits) if samples else None

    return {
        "backend": backend,
        "source_type": source_type,
        "requested_imgsz": imgsz,
        "effective_imgsz": rep_rows[0]["streams"][0]["effective_imgsz"],
        "gpu_batch_size": rep_rows[0]["gpu_batch_size"],
        "gpu_batch_wait_ms": rep_rows[0]["gpu_batch_wait_ms"],
        "display_count": rep_rows[0]["display_count"],
        "cameras": cam_count,
        "inference_cap": inference_fps,
        "warmup_s": warmup_s,
        "measure_s": measure_s,
        "reps": rep_rows,
        "valid_repeats": len(valid_rows),
        "slowest_fps_mean": mean("slowest_fps", 3),
        "aggregate_fps_mean": mean("aggregate_fps", 3),
        "frame_coverage_mean": mean("frame_coverage_mean", 4),
        "latency_p50_mean_ms": mean("latency_p50_max_ms", 2),
        "latency_p95_mean_ms": mean("latency_p95_max_ms", 2),
        "vram_mib_max": max(
            (r["vram"]["torch_vram_allocated_peak_mib"] for r in valid_rows
             if r["vram"] and r["vram"]["torch_vram_allocated_peak_mib"] is not None),
            default=None,
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("quick-sweep", "full-v21", "rtsp-4cam", "quick-v22", "full-v22", "rtsp-v23"), default="quick-sweep")
    parser.add_argument("--backend", choices=("pytorch-cuda-fp16", "onnx-cpu"))
    parser.add_argument("--cameras", choices=(1, 4, 9), type=int, default=4)
    parser.add_argument("--exercise-reconnect", action="store_true")
    parser.add_argument("--telemetry", action="store_true", help="Write progress JSONL and check SQLite and worker cleanup")
    parser.add_argument("--soak", action="store_true", help="Require a four-source 7200-second steady-state window")
    parser.add_argument("--onnx", type=Path, default=_default_onnx_path())
    parser.add_argument("--pt", type=Path, default=PT_DEFAULT)
    parser.add_argument("--gpu-imgsz", type=int, default=640)
    parser.add_argument("--gpu-batch-size", type=int, default=4)
    parser.add_argument("--gpu-batch-wait-ms", type=float, default=2.0)
    parser.add_argument("--display-count", type=int, default=None)
    parser.add_argument("--rtsp-urls", nargs="+", default=None)
    parser.add_argument("--warmup-s", type=float, default=None)
    parser.add_argument("--measure-s", type=float, default=None)
    parser.add_argument("--reps", type=int, default=None)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (args.telemetry or args.soak) and args.mode != "rtsp-v23":
        parser.error("--telemetry and --soak require --mode rtsp-v23")

    provenance = {
        "run_id": f"fw-v21-{args.mode}-{int(time.time())}",
        "mode": args.mode,
        **_git_provenance(),
        "environment": _env_provenance(),
        "models": {
            "onnx_path": str(args.onnx) if args.onnx else None,
            "onnx_sha256": _sha256_file(args.onnx) if args.onnx else None,
            "pt_path": str(args.pt),
            "pt_sha256": _sha256_file(args.pt),
        },
        "gates": {
            "scientific_gate": "BLOCKED",
            "phase_3_eligible": False,
            "operating_point": "PROVISIONAL",
            "mt5": "PARTIAL",
            "telegram": "DEFERRED_BY_USER",
            "accuracy_evaluation": "NOT_RUN",
        },
    }

    if args.mode == "rtsp-v23":
        model = args.onnx if args.backend == "onnx-cpu" else args.pt
        if not args.backend or not args.rtsp_urls or len(args.rtsp_urls) not in (1, args.cameras):
            parser.error("rtsp-v23 requires --backend and either one shared URL or one URL per camera")
        if model is None or not model.is_file():
            parser.error("requested model file is missing")
        parsed = [urlsplit(url) for url in args.rtsp_urls]
        if any(url.scheme != "rtsp" or not url.hostname for url in parsed):
            parser.error("rtsp-v23 requires valid RTSP URLs")
        if args.soak and (
            args.cameras != 4 or len(set(args.rtsp_urls)) != 4
            or (args.measure_s is not None and args.measure_s < 7200) or args.reps not in (None, 1)
        ):
            parser.error("soak requires four distinct RTSP sources, at least 7200 seconds and one repeat")
        if args.display_count is not None and not 0 <= args.display_count <= args.cameras:
            parser.error("display count must be between zero and camera count")
        if (args.warmup_s is not None and args.warmup_s < 0) or (args.measure_s is not None and args.measure_s <= 0) or (args.reps is not None and args.reps < 1):
            parser.error("expected nonnegative warm-up, positive measure time and positive repeats")
        provenance["source"] = {
            "protocol": "RTSP",
            "endpoint_count": len(set(args.rtsp_urls)),
            "shared_endpoint": len(set(args.rtsp_urls)) < args.cameras,
        }
        for info in provenance["models"].copy():
            if info.endswith("_path"):
                provenance["models"].pop(info)
        telemetry_path = None
        if args.telemetry or args.soak:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            telemetry_path = args.output.with_suffix(".telemetry.jsonl")
            telemetry_path.touch(exist_ok=False)
        result = benchmark_multicam(
            backend=args.backend, model_path=model, cam_count=args.cameras,
            imgsz=416 if args.backend == "onnx-cpu" else args.gpu_imgsz,
            warmup_s=30.0 if args.warmup_s is None else args.warmup_s,
            measure_s=(7200.0 if args.soak else 60.0) if args.measure_s is None else args.measure_s,
            reps=(1 if args.soak else 3) if args.reps is None else args.reps, display_count=args.display_count,
            gpu_batch_size=args.gpu_batch_size, gpu_batch_wait_ms=args.gpu_batch_wait_ms,
            rtsp_urls=args.rtsp_urls, exercise_reconnect=args.exercise_reconnect or args.soak,
            ort_threads=8 if args.backend == "onnx-cpu" else None, telemetry_path=telemetry_path,
            require_ai_healthy_start=args.soak,
        )
        provenance["runs"] = [result]
        valid = result["valid_repeats"] == len(result["reps"]) and not any(
            rep["starved_cameras"] or (rep["reconnect"] and not rep["reconnect"]["success"])
            for rep in result["reps"]
        )
        if telemetry_path is not None:
            provenance["telemetry_file"] = telemetry_path.name
            valid = valid and all(
                rep["sqlite_integrity_check"] == ["ok"] and not any(rep["cleanup_live_workers"].values())
                and rep["worker_shortfall_samples"] == 0 for rep in result["reps"]
            )
        if args.soak:
            rep = result["reps"][0]
            valid = valid and (
                rep["elapsed_s"] >= 7200
                and rep["reconnect"] is not None
                and all(count > 0 for count in rep["reconnect"]["other_cameras_progress"].values())
                and all(
                    row["inference_failures"] == 0 and row["timed_out"] == 0
                    and row["ai_health_at_end"] == "AI_HEALTHY" for row in rep["streams"]
                )
                and (
                    rep["gpu_scheduler_after"] is None
                    or rep["gpu_scheduler_after"]["worker_restarts"] == rep["gpu_scheduler_before"]["worker_restarts"]
                )
            )
            provenance["soak_status"] = "PASS_STAGING_2H" if valid else "INCOMPLETE_OR_FAILED"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        return 0 if valid else 2

    with tempfile.TemporaryDirectory() as td:
        video_path = _make_synthetic_video(Path(td) / "synth_30fps.avi", fps=30, seconds=8)
        if args.mode == "quick-sweep":
            runs = []
            if args.onnx and args.onnx.is_file():
                for n in (1, 4, 9):
                    runs.append(benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=n, imgsz=416, warmup_s=3.0, measure_s=8.0, reps=1, video_path=video_path))
            import torch

            if torch.cuda.is_available() and args.pt.is_file():
                for sz in (416, 640, 832):
                    for n in (1, 4, 9):
                        runs.append(benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=n, imgsz=sz, warmup_s=3.0, measure_s=8.0, reps=1, video_path=video_path))
            payload = {
                **provenance,
                "source": {"type": "VIDEO_TEST", "synthetic_fps": 30, "capture_resolution": "640x360", "sha256": _sha256_file(video_path)},
                "model_only": profile_model_only(onnx_path=args.onnx, pt_path=args.pt),
                "runs": runs,
            }
        elif args.mode == "full-v21":
            w_s = 30.0 if args.warmup_s is None else args.warmup_s
            m_s = 60.0 if args.measure_s is None else args.measure_s
            reps = 3 if args.reps is None else args.reps
            runs = []
            if args.onnx and args.onnx.is_file():
                runs.append(benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=4, imgsz=416, warmup_s=w_s, measure_s=m_s, reps=reps, video_path=video_path))
            import torch

            if torch.cuda.is_available() and args.pt.is_file():
                # Same-protocol baseline (832) + candidate (--gpu-imgsz, e.g. 416) + 640
                for sz in sorted({832, 640, int(args.gpu_imgsz)}):
                    runs.append(benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=4, imgsz=sz, warmup_s=w_s, measure_s=m_s, reps=reps, video_path=video_path))
            payload = {
                **provenance,
                "protocol": {"warmup_s": w_s, "measure_s": m_s, "reps": reps, "cameras": 4},
                "source": {"type": "VIDEO_TEST", "synthetic_fps": 30, "capture_resolution": "640x360", "sha256": _sha256_file(video_path)},
                "runs": runs,
                "limitations": [
                    "Synthetic 640x360 MJPG 30 FPS clips used for reproducible throughput stress-testing; does not establish production MT5 acceptance or detection accuracy.",
                    "OpenVINO and TensorRT are NOT_INSTALLED in this environment.",
                ],
            }
        elif args.mode == "quick-v22":
            runs = []
            import torch

            if torch.cuda.is_available() and args.pt.is_file():
                rtsp = args.rtsp_urls
                # Batching sweep on 4-cam GPU 640
                for bs, wm in ((1, 0.0), (2, 0.0), (2, 2.0), (4, 0.0), (4, 2.0), (4, 5.0)):
                    runs.append(benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=4, imgsz=640, warmup_s=5.0, measure_s=10.0, reps=1, gpu_batch_size=bs, gpu_batch_wait_ms=wm, display_count=4, video_path=None if rtsp else video_path, rtsp_urls=rtsp))
                # 1 and 9 cam at best batch=4, wait=2ms
                for n in (1, 9):
                    runs.append(benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=n, imgsz=640, warmup_s=5.0, measure_s=10.0, reps=1, gpu_batch_size=4, gpu_batch_wait_ms=2.0, display_count=n, video_path=None if rtsp else video_path, rtsp_urls=rtsp))
            payload = {**provenance, "source": {"type": "IP_CAMERA_RTSP" if args.rtsp_urls else "VIDEO_TEST", "urls": args.rtsp_urls}, "runs": runs}
        elif args.mode == "full-v22":
            if not args.rtsp_urls:
                raise SystemExit("--rtsp-urls is required for full-v22 mode")
            w_s = 30.0 if args.warmup_s is None else args.warmup_s
            m_s = 60.0 if args.measure_s is None else args.measure_s
            reps = 3 if args.reps is None else args.reps
            runs = []
            import torch

            if torch.cuda.is_available() and args.pt.is_file():
                # 1. Baseline batch=1 (all 4 visible)
                runs.append(benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=4, imgsz=640, warmup_s=w_s, measure_s=m_s, reps=reps, gpu_batch_size=1, gpu_batch_wait_ms=0.0, display_count=4, rtsp_urls=args.rtsp_urls))
                # 2. Candidate batch=4, wait=2ms (all 4 visible)
                runs.append(benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=4, imgsz=640, warmup_s=w_s, measure_s=m_s, reps=reps, gpu_batch_size=args.gpu_batch_size, gpu_batch_wait_ms=args.gpu_batch_wait_ms, display_count=4, rtsp_urls=args.rtsp_urls))
                # 3. Candidate batch=4, wait=2ms (headless display_count=0)
                runs.append(benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=4, imgsz=640, warmup_s=w_s, measure_s=m_s, reps=1, gpu_batch_size=args.gpu_batch_size, gpu_batch_wait_ms=args.gpu_batch_wait_ms, display_count=0, rtsp_urls=args.rtsp_urls))
            if args.onnx and args.onnx.is_file():
                runs.append(benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=4, imgsz=416, warmup_s=w_s, measure_s=m_s, reps=reps, display_count=4, rtsp_urls=args.rtsp_urls))
            payload = {
                **provenance,
                "protocol": {"warmup_s": w_s, "measure_s": m_s, "reps": reps, "cameras": 4},
                "source": {"type": "IP_CAMERA_RTSP", "urls": args.rtsp_urls},
                "runs": runs,
            }
        else:
            if not args.rtsp_urls:
                raise SystemExit("--rtsp-urls is required for rtsp-4cam mode")
            w_s = 10.0 if args.warmup_s is None else args.warmup_s
            m_s = 30.0 if args.measure_s is None else args.measure_s
            reps = 1 if args.reps is None else args.reps
            runs = []
            if args.onnx and args.onnx.is_file():
                runs.append(benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=len(args.rtsp_urls), imgsz=416, warmup_s=w_s, measure_s=m_s, reps=reps, rtsp_urls=args.rtsp_urls))
            import torch

            if torch.cuda.is_available() and args.pt.is_file():
                runs.append(benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=len(args.rtsp_urls), imgsz=int(args.gpu_imgsz), warmup_s=w_s, measure_s=m_s, reps=reps, rtsp_urls=args.rtsp_urls))
            payload = {
                **provenance,
                "protocol": {"warmup_s": w_s, "measure_s": m_s, "reps": reps, "cameras": len(args.rtsp_urls)},
                "source": {"type": "IP_CAMERA_RTSP", "urls": args.rtsp_urls},
                "runs": runs,
            }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
