"""Reproducible FireWatch V2.1 profiler: model-only, quick-sweep, full-v21, and rtsp-4cam."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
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


def _rss_mib() -> tuple[Optional[float], Optional[str]]:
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

        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        kernel32.K32GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        kernel32.K32GetProcessMemoryInfo.restype = wintypes.BOOL

        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        h = kernel32.GetCurrentProcess()
        if kernel32.K32GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return round(pmc.WorkingSetSize / (1024 * 1024), 2), None
        return None, f"K32GetProcessMemoryInfo returned False (last_error={ctypes.get_last_error()})"
    except Exception as exc:
        return None, f"RSS measurement unavailable: {type(exc).__name__}: {exc}"


def _vram_mib() -> Optional[float]:
    try:
        import torch

        if torch.cuda.is_available():
            return round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2)
    except Exception:
        pass
    return None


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
    video_path: Optional[Path] = None,
    rtsp_urls: Optional[list[str]] = None,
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
            )
            info = detector.get_model_info()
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
            mgr.start_monitoring(cam_ids)

            deadline = time.monotonic() + 20.0
            while time.monotonic() < deadline:
                st = {c: mgr.workers[c].get_snapshot() for c in cam_ids}
                if all(st[c]["lifecycle_state"] == "RUNNING" and st[c]["processed_frames"] >= 1 for c in cam_ids):
                    break
                time.sleep(0.15)

            time.sleep(warmup_s)
            t0 = time.monotonic()
            start_st = {c: mgr.workers[c].get_snapshot() for c in cam_ids}
            q_samples: dict[str, list[int]] = {c: [] for c in cam_ids}
            while time.monotonic() - t0 < measure_s:
                cur = {c: mgr.workers[c].get_snapshot() for c in cam_ids}
                for c in cam_ids:
                    q_samples[c].append(int(cur[c].get("queue_depth", 0)))
                time.sleep(0.25)
            elapsed = time.monotonic() - t0
            end_st = {c: mgr.workers[c].get_snapshot() for c in cam_ids}
            mgr.stop_monitoring()

            streams = []
            for c in cam_ids:
                s0, s1 = start_st[c], end_st[c]
                proc = int(s1["processed_frames"]) - int(s0["processed_frames"])
                cap = int(s1["captured_frames"]) - int(s0["captured_frames"])
                samp_sk = int(s1["skips_sampling"]) - int(s0["skips_sampling"])
                rate_sk = int(s1["skips_rate_limit"]) - int(s0["skips_rate_limit"])
                q_ov = int(s1["skips_queue_overwrite"]) - int(s0["skips_queue_overwrite"])
                busy_sk = int(s1["skips_busy"]) - int(s0["skips_busy"])
                dec_sk = int(s1["skips_decode"]) - int(s0["skips_decode"])
                streams.append({
                    "cam_id": c,
                    "actual_fps": round(proc / elapsed, 3),
                    "capture_fps": s1["capture_fps"],
                    "display_fps": s1["display_fps"],
                    "effective_imgsz": s1.get("effective_imgsz", s1.get("inference_imgsz")),
                    "captured_frames": cap,
                    "processed_frames": proc,
                    "skips_sampling": samp_sk,
                    "skips_rate_limit": rate_sk,
                    "skips_queue_overwrite": q_ov,
                    "skips_busy": busy_sk,
                    "skips_decode": dec_sk,
                    "queue_depth_max": max(q_samples[c]) if q_samples[c] else 0,
                    "latency_p50_ms": s1.get("latency_p50_ms", 0.0),
                    "latency_p95_ms": s1.get("latency_p95_ms", 0.0),
                    "latency_sampling_method": s1.get("latency_sampling_method"),
                    "max_inference_gap_seconds": s1.get("max_inference_gap_seconds", 0.0),
                })

            rss_val, rss_reason = _rss_mib()
            rep_rows.append({
                "rep": rep,
                "elapsed_s": round(elapsed, 3),
                "slowest_fps": min(s["actual_fps"] for s in streams),
                "aggregate_fps": round(sum(s["actual_fps"] for s in streams), 3),
                "latency_p50_max_ms": max(s["latency_p50_ms"] for s in streams),
                "latency_p95_max_ms": max(s["latency_p95_ms"] for s in streams),
                "rss_mib": rss_val,
                "rss_reason": rss_reason,
                "vram_mib": _vram_mib(),
                "backend_reported": info["backend"],
                "device_reported": info["device"],
                "ort_threads": info.get("onnx_intra_op_threads"),
                "streams": streams,
            })

    rss_vals = [r["rss_mib"] for r in rep_rows if r["rss_mib"] is not None]
    return {
        "backend": backend,
        "source_type": source_type,
        "requested_imgsz": imgsz,
        "effective_imgsz": rep_rows[0]["streams"][0]["effective_imgsz"],
        "cameras": cam_count,
        "inference_cap": inference_fps,
        "warmup_s": warmup_s,
        "measure_s": measure_s,
        "reps": rep_rows,
        "slowest_fps_mean": round(statistics.mean(r["slowest_fps"] for r in rep_rows), 3),
        "aggregate_fps_mean": round(statistics.mean(r["aggregate_fps"] for r in rep_rows), 3),
        "latency_p50_mean_ms": round(statistics.mean(r["latency_p50_max_ms"] for r in rep_rows), 2),
        "latency_p95_mean_ms": round(statistics.mean(r["latency_p95_max_ms"] for r in rep_rows), 2),
        "rss_mib_max": max(rss_vals) if rss_vals else None,
        "rss_reason": None if rss_vals else rep_rows[0]["rss_reason"],
        "vram_mib_max": max((r["vram_mib"] or 0.0) for r in rep_rows) if any(r["vram_mib"] is not None for r in rep_rows) else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("quick-sweep", "full-v21", "rtsp-4cam"), default="quick-sweep")
    parser.add_argument("--onnx", type=Path, default=_default_onnx_path())
    parser.add_argument("--pt", type=Path, default=PT_DEFAULT)
    parser.add_argument("--gpu-imgsz", type=int, default=416)
    parser.add_argument("--rtsp-urls", nargs="+", default=None)
    parser.add_argument("--warmup-s", type=float, default=None)
    parser.add_argument("--measure-s", type=float, default=None)
    parser.add_argument("--reps", type=int, default=None)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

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
