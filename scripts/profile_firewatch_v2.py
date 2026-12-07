"""Profile FireWatch v2 inference stages, ORT threads, and multi-camera throughput."""

from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

ONNX_DEFAULT = Path(
    r"D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1\firewatch-best-416.onnx"
)
PT_DEFAULT = PROJECT_ROOT / "best.pt"


def _percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(float(s[idx]), 3)


def _rss_mib() -> float:
    try:
        import ctypes
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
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
            ]

        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        h = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.kernel32.K32GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return round(pmc.WorkingSetSize / (1024 * 1024), 2)
    except Exception:
        pass
    return 0.0


def _vram_mib() -> Optional[float]:
    try:
        import torch

        if torch.cuda.is_available():
            return round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2)
    except Exception:
        pass
    return None


def _make_synthetic_video(path: Path, *, fps: int = 30, seconds: int = 6, width: int = 640, height: int = 360) -> Path:
    fourcc = cv2.VideoWriter_fourcc(*"MJPG")
    writer = cv2.VideoWriter(str(path), fourcc, float(fps), (width, height))
    assert writer.isOpened(), f"Failed to create synthetic video {path}"
    rng = np.random.default_rng(42)
    base = rng.integers(20, 80, size=(height, width, 3), dtype=np.uint8)
    for i in range(fps * seconds):
        frame = base.copy()
        x = (i * 11) % (width - 80)
        cv2.rectangle(frame, (x, 120), (x + 60, 180), (0, 140, 255), -1)
        writer.write(frame)
    writer.release()
    return path


def profile_ort_threads(onnx_path: Path, threads_list: list[int], iters: int = 60) -> list[dict[str, Any]]:
    import onnxruntime as ort
    from ultralytics.data.augment import LetterBox

    model_bytes = onnx_path.read_bytes()
    lb = LetterBox(new_shape=(416, 416), auto=False)
    frame = np.zeros((360, 640, 3), dtype=np.uint8)
    img = lb(image=frame)
    tensor = np.ascontiguousarray(img[:, :, ::-1].transpose(2, 0, 1)[None]).astype(np.float32) / 255.0

    out = []
    for n_threads in threads_list:
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = n_threads
        opts.inter_op_num_threads = 1
        sess = ort.InferenceSession(model_bytes, sess_options=opts, providers=["CPUExecutionProvider"])
        for _ in range(10):
            sess.run(["predictions"], {"images": tensor})
        times_ms = []
        for _ in range(iters):
            t0 = time.perf_counter()
            sess.run(["predictions"], {"images": tensor})
            times_ms.append((time.perf_counter() - t0) * 1000.0)
        out.append({
            "intra_op_num_threads": n_threads,
            "mean_ms": round(statistics.mean(times_ms), 3),
            "p50_ms": _percentile(times_ms, 50),
            "p95_ms": _percentile(times_ms, 95),
            "max_theoretical_fps": round(1000.0 / statistics.mean(times_ms), 2),
        })
    return out


def profile_stages(onnx_path: Path, pt_path: Path, video_path: Path, iters: int = 50) -> dict[str, Any]:
    from src.bytetrack_adapter import ByteTrackAdapter
    from src.camera_manager import encode_rgb_to_jpeg_b64
    from src.temporal_verifier import TemporalVerifier
    import onnxruntime as ort
    import torch
    from ultralytics.data.augment import LetterBox
    from ultralytics.utils.nms import non_max_suppression

    cap = cv2.VideoCapture(str(video_path))
    decode_ms, pre_np_ms, pre_cv_ms, ort_ms, nms_ms, track_ms, tv_ms, jpeg_ms = ([] for _ in range(8))
    frames = []
    for _ in range(iters):
        t0 = time.perf_counter()
        ok, fr = cap.read()
        decode_ms.append((time.perf_counter() - t0) * 1000.0)
        if ok and fr is not None:
            frames.append(fr)
    cap.release()

    lb = LetterBox(new_shape=(416, 416), auto=False)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    sess = ort.InferenceSession(onnx_path.read_bytes(), sess_options=opts, providers=["CPUExecutionProvider"])
    tracker = ByteTrackAdapter(high_thresh=0.35, low_thresh=0.10, new_thresh=0.35, track_buffer=15, per_class=True)
    verifier = TemporalVerifier(confirm_frames_k=2, window_size_n=8, cooldown_sec=5.0)

    for idx, fr in enumerate(frames):
        t0 = time.perf_counter()
        img = lb(image=fr)
        t_np = np.ascontiguousarray(img[:, :, ::-1].transpose(2, 0, 1)[None]).astype(np.float32) / 255.0
        pre_np_ms.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        img2 = lb(image=fr)
        t_cv = cv2.dnn.blobFromImage(img2, scalefactor=1.0 / 255.0, swapRB=True, crop=False)
        pre_cv_ms.append((time.perf_counter() - t0) * 1000.0)

        if idx == 0:
            max_diff = float(np.max(np.abs(t_np - t_cv)))

        t0 = time.perf_counter()
        preds = sess.run(["predictions"], {"images": t_np})[0]
        ort_ms.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        non_max_suppression(torch.from_numpy(preds), conf_thres=0.35, iou_thres=0.45, nc=2, max_det=25)
        nms_ms.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        tracker.update([], fr)
        track_ms.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        verifier.update([], timestamp_sec=float(idx) * 0.033, tracks_assigned=True)
        tv_ms.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        encode_rgb_to_jpeg_b64(fr, quality=75)
        jpeg_ms.append((time.perf_counter() - t0) * 1000.0)

    return {
        "preprocess_max_abs_diff_np_vs_cv": max_diff,
        "decode_mean_ms": round(statistics.mean(decode_ms), 3),
        "preprocess_numpy_mean_ms": round(statistics.mean(pre_np_ms), 3),
        "preprocess_cv2_dnn_mean_ms": round(statistics.mean(pre_cv_ms), 3),
        "ort_infer_2t_mean_ms": round(statistics.mean(ort_ms), 3),
        "nms_mean_ms": round(statistics.mean(nms_ms), 3),
        "bytetrack_empty_mean_ms": round(statistics.mean(track_ms), 3),
        "temporal_verifier_mean_ms": round(statistics.mean(tv_ms), 3),
        "jpeg_encode_q75_mean_ms": round(statistics.mean(jpeg_ms), 3),
    }


def benchmark_multicam(
    *,
    backend: str,
    model_path: Path,
    cam_count: int,
    warmup_s: float,
    measure_s: float,
    reps: int,
    inference_fps: int,
    display_count: Optional[int],
    video_path: Path,
) -> dict[str, Any]:
    from src.camera_manager import MultiCameraManager
    from src.detector import SharedFireSmokeDetector

    rep_rows = []
    for rep in range(1, reps + 1):
        with tempfile.TemporaryDirectory() as td:
            db_path = str(Path(td) / f"prof_{backend}_{cam_count}_{rep}.db")
            detector = SharedFireSmokeDetector(
                model_path=str(model_path),
                conf_threshold=0.35,
                imgsz=416,
                iou_threshold=None if backend == "onnx-cpu" else 0.45,
                device="cpu" if backend == "pytorch-cpu" else "auto",
            )
            info = detector.get_model_info()
            mgr = MultiCameraManager(model_path=str(model_path), detector=detector, db_path=db_path, auto_assign_videos=False)
            mgr.settings.imgsz = 416
            mgr.settings.target_fps_per_cam = inference_fps
            mgr.settings.frame_skip = 1
            cam_ids = [f"CAM-{10 + i:02d}" for i in range(cam_count)]
            for cid in cam_ids:
                mgr.add_camera(
                    name=cid,
                    source=str(video_path),
                    source_type="VIDEO_TEST",
                    inference_fps=inference_fps,
                    camera_id=cid,
                    telegram_enabled=False,
                )
            if display_count is not None and hasattr(mgr, "set_displayed_cameras"):
                mgr.set_displayed_cameras(set(cam_ids[:display_count]))
            mgr.start_monitoring(cam_ids)

            deadline = time.monotonic() + 15.0
            while time.monotonic() < deadline:
                st = {c: mgr.workers[c].get_snapshot() for c in cam_ids}
                if all(st[c]["lifecycle_state"] == "RUNNING" and st[c]["processed_frames"] >= 1 for c in cam_ids):
                    break
                time.sleep(0.15)

            time.sleep(warmup_s)
            t0 = time.monotonic()
            start_st = {c: mgr.workers[c].get_snapshot() for c in cam_ids}
            lat_samples: dict[str, list[float]] = {c: [] for c in cam_ids}
            q_samples: dict[str, list[int]] = {c: [] for c in cam_ids}
            while time.monotonic() - t0 < measure_s:
                cur = {c: mgr.workers[c].get_snapshot() for c in cam_ids}
                for c in cam_ids:
                    if cur[c].get("end_to_end_latency_ms", 0) > 0:
                        lat_samples[c].append(float(cur[c]["end_to_end_latency_ms"]))
                    q_samples[c].append(int(cur[c].get("queue_depth", 0)))
                time.sleep(0.25)
            elapsed = time.monotonic() - t0
            end_st = {c: mgr.workers[c].get_snapshot() for c in cam_ids}
            mgr.stop_monitoring()

            streams = []
            for c in cam_ids:
                proc = int(end_st[c]["processed_frames"]) - int(start_st[c]["processed_frames"])
                drop = int(end_st[c]["dropped_frames"]) - int(start_st[c]["dropped_frames"])
                streams.append({
                    "cam_id": c,
                    "actual_fps": round(proc / elapsed, 3),
                    "capture_fps": end_st[c]["capture_fps"],
                    "processed_frames": proc,
                    "frame_skips": drop,
                    "queue_depth_max": max(q_samples[c]) if q_samples[c] else 0,
                    "latency_p50_ms": _percentile(lat_samples[c], 50),
                    "latency_p95_ms": _percentile(lat_samples[c], 95),
                })

            rep_rows.append({
                "rep": rep,
                "elapsed_s": round(elapsed, 3),
                "slowest_fps": min(s["actual_fps"] for s in streams),
                "aggregate_fps": round(sum(s["actual_fps"] for s in streams), 3),
                "latency_p95_max_ms": max(s["latency_p95_ms"] for s in streams),
                "total_skips": sum(s["frame_skips"] for s in streams),
                "rss_mib": _rss_mib(),
                "vram_mib": _vram_mib(),
                "backend_reported": info["backend"],
                "device_reported": info["device"],
            })

    return {
        "backend": backend,
        "cameras": cam_count,
        "inference_cap": inference_fps,
        "warmup_s": warmup_s,
        "measure_s": measure_s,
        "reps": rep_rows,
        "slowest_fps_mean": round(statistics.mean(r["slowest_fps"] for r in rep_rows), 3),
        "aggregate_fps_mean": round(statistics.mean(r["aggregate_fps"] for r in rep_rows), 3),
        "latency_p95_mean_ms": round(statistics.mean(r["latency_p95_max_ms"] for r in rep_rows), 2),
        "rss_mib_max": max(r["rss_mib"] for r in rep_rows),
        "vram_mib_max": max((r["vram_mib"] or 0.0) for r in rep_rows) if any(r["vram_mib"] is not None for r in rep_rows) else None,
        "total_skips_mean": round(statistics.mean(r["total_skips"] for r in rep_rows), 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("quick-baseline", "full-4cam"), default="quick-baseline")
    parser.add_argument("--onnx", type=Path, default=ONNX_DEFAULT)
    parser.add_argument("--pt", type=Path, default=PT_DEFAULT)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--display-count", type=int, default=None)
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as td:
        video_path = _make_synthetic_video(Path(td) / "synth_30fps.avi", fps=30, seconds=8)
        if args.mode == "quick-baseline":
            payload: dict[str, Any] = {
                "run_id": f"fw-v2-quick-{int(time.time())}",
                "mode": args.mode,
                "ort_thread_sweep": profile_ort_threads(args.onnx, [1, 2, 4, 6, 8]),
                "stage_breakdown": profile_stages(args.onnx, args.pt, video_path),
                "runs": [
                    benchmark_multicam(backend="pytorch-cpu", model_path=args.pt, cam_count=1, warmup_s=3.0, measure_s=8.0, reps=1, inference_fps=30, display_count=args.display_count, video_path=video_path),
                    benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=1, warmup_s=3.0, measure_s=8.0, reps=1, inference_fps=30, display_count=args.display_count, video_path=video_path),
                    benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=4, warmup_s=3.0, measure_s=8.0, reps=1, inference_fps=30, display_count=args.display_count, video_path=video_path),
                    benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=4, warmup_s=3.0, measure_s=8.0, reps=1, inference_fps=30, display_count=0, video_path=video_path),
                    benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=9, warmup_s=3.0, measure_s=8.0, reps=1, inference_fps=30, display_count=args.display_count, video_path=video_path),
                ],
            }
            import torch

            if torch.cuda.is_available():
                for n in (1, 4, 9):
                    payload["runs"].append(
                        benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=n, warmup_s=3.0, measure_s=8.0, reps=1, inference_fps=30, display_count=args.display_count, video_path=video_path)
                    )
        else:
            payload = {
                "run_id": f"fw-v2-full4cam-{int(time.time())}",
                "mode": args.mode,
                "protocol": {"warmup_s": 30.0, "measure_s": 60.0, "reps": 3, "cameras": 4},
                "gates": {
                    "scientific_gate": "BLOCKED",
                    "phase_3_eligible": False,
                    "operating_point": "PROVISIONAL",
                    "mt5": "PARTIAL",
                    "telegram": "DEFERRED_BY_USER",
                    "accuracy_evaluation": "NOT_RUN",
                },
                "runs": [
                    benchmark_multicam(backend="onnx-cpu", model_path=args.onnx, cam_count=4, warmup_s=30.0, measure_s=60.0, reps=3, inference_fps=30, display_count=args.display_count, video_path=video_path),
                ],
            }
            import torch

            if torch.cuda.is_available():
                payload["runs"].append(
                    benchmark_multicam(backend="pytorch-cuda-fp16", model_path=args.pt, cam_count=4, warmup_s=30.0, measure_s=60.0, reps=3, inference_fps=30, display_count=args.display_count, video_path=video_path)
                )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
