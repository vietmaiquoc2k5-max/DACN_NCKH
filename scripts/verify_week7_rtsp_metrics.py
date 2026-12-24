"""Run a bounded four-stream MediaMTX/FFmpeg CameraManager measurement."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import logging
import math
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import psutil  # noqa: E402
import torch  # noqa: E402
from src.camera_manager import MultiCameraManager  # noqa: E402

LOG = logging.getLogger("week7_rtsp_metrics")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _run_checked_git(repo_root: Path, *args: str, text: bool = True) -> Any:
    res = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=text,
        timeout=10,
        check=False,
    )
    if res.returncode != 0:
        err = res.stderr if text else res.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(f"git {' '.join(args)} failed (exit {res.returncode}): {err.strip()}")
    return res.stdout


def git_provenance(repo_root: Path) -> dict[str, Any]:
    """Capture exact HEAD commit, clean/dirty state, and staged/unstaged diff SHA-256."""
    head = _run_checked_git(repo_root, "rev-parse", "HEAD", text=True).strip()
    porcelain = _run_checked_git(repo_root, "status", "--porcelain", text=True).strip()
    is_clean = not bool(porcelain)
    diff_sha256 = ""
    staged_diff_sha256 = ""
    unstaged_diff_sha256 = ""
    if not is_clean:
        diff_sha256 = hashlib.sha256(_run_checked_git(repo_root, "diff", "HEAD", text=False)).hexdigest()
        staged_bytes = _run_checked_git(repo_root, "diff", "--cached", text=False)
        unstaged_bytes = _run_checked_git(repo_root, "diff", text=False)
        staged_diff_sha256 = hashlib.sha256(staged_bytes).hexdigest() if staged_bytes else ""
        unstaged_diff_sha256 = hashlib.sha256(unstaged_bytes).hexdigest() if unstaged_bytes else ""
    return {
        "commit": head,
        "git_clean": is_clean,
        "git_diff_sha256": diff_sha256,
        "git_staged_diff_sha256": staged_diff_sha256,
        "git_unstaged_diff_sha256": unstaged_diff_sha256,
    }


def collect_dependency_provenance() -> dict[str, str | None]:
    """Record installed versions of key runtime/backend packages (including CUDA wheel aliases)."""
    package_aliases: tuple[tuple[str, tuple[str, ...]], ...] = (
        ("torch", ("torch",)),
        ("torchvision", ("torchvision",)),
        ("ultralytics", ("ultralytics",)),
        ("opencv-python", ("opencv-python", "opencv-python-headless")),
        ("numpy", ("numpy",)),
        ("psutil", ("psutil",)),
        ("onnxruntime", ("onnxruntime", "onnxruntime-gpu")),
        ("openvino", ("openvino",)),
        ("tensorrt", ("tensorrt", "tensorrt-cu12", "tensorrt-cu11", "tensorrt-cu13")),
    )
    versions: dict[str, str | None] = {}
    for canonical, candidates in package_aliases:
        found: str | None = None
        for dist_name in candidates:
            try:
                found = importlib.metadata.version(dist_name)
                break
            except importlib.metadata.PackageNotFoundError:
                continue
        versions[canonical] = found
    return versions


def check_memory_preflight(min_free_commit_gb: float = 3.5) -> dict[str, Any]:
    """Fail closed before spawning FFmpeg/MediaMTX/CUDA if OS commit memory is too low."""
    vm = psutil.virtual_memory()
    free_phys_gb = round(vm.available / (1024 ** 3), 2)
    commit_limit_gb: float | None = None
    free_commit_gb: float | None = None
    if os.name == "nt":
        try:
            ps = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "$os=Get-CimInstance Win32_OperatingSystem; "
                    "Write-Output \"$($os.TotalVirtualMemorySize),$($os.FreeVirtualMemory)\"",
                ],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if ps.returncode == 0 and "," in ps.stdout:
                tot_kb, free_kb = [float(x.strip()) for x in ps.stdout.strip().splitlines()[-1].split(",")[:2]]
                commit_limit_gb = round(tot_kb / (1024 ** 2), 2)
                free_commit_gb = round(free_kb / (1024 ** 2), 2)
        except Exception:
            pass
    if free_commit_gb is None:
        sm = psutil.swap_memory()
        free_commit_gb = round((vm.available + sm.free) / (1024 ** 3), 2)
        commit_limit_gb = round((vm.total + sm.total) / (1024 ** 3), 2)
    ok = free_commit_gb >= float(min_free_commit_gb)
    return {
        "passed": ok,
        "min_free_commit_gb": float(min_free_commit_gb),
        "commit_limit_gb": commit_limit_gb,
        "free_commit_gb": free_commit_gb,
        "free_physical_gb": free_phys_gb,
    }


def _parse_rate_fraction(rate_str: str) -> float:
    text = str(rate_str or "").strip()
    if not text or text in ("0/0", "N/A"):
        raise ValueError(f"Invalid ffprobe frame rate: {rate_str!r}")
    if "/" in text:
        num_s, den_s = text.split("/", 1)
        num, den = float(num_s), float(den_s)
        if den <= 0:
            raise ValueError(f"Zero/negative denominator in frame rate: {rate_str!r}")
        fps = num / den
    else:
        fps = float(text)
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError(f"Non-positive/non-finite frame rate: {rate_str!r}")
    return fps


def probe_source_fps(video_path: Path, ffprobe_bin: str = "ffprobe") -> dict[str, Any]:
    """Verify source video FPS via ffprobe before starting RTSP benchmark."""
    res = subprocess.run(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=avg_frame_rate,r_frame_rate,width,height,codec_name",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed (exit {res.returncode}): {res.stderr.strip()}")
    parsed = json.loads(res.stdout or "{}")
    streams = parsed.get("streams") or []
    if not streams:
        raise RuntimeError(f"No video stream found in {video_path}")
    s0 = streams[0]
    raw_rate = s0.get("avg_frame_rate") or s0.get("r_frame_rate")
    fps = _parse_rate_fraction(raw_rate)
    return {
        "fps": round(fps, 4),
        "raw_avg_frame_rate": s0.get("avg_frame_rate"),
        "raw_r_frame_rate": s0.get("r_frame_rate"),
        "width": s0.get("width"),
        "height": s0.get("height"),
        "codec_name": s0.get("codec_name"),
    }


def validate_benchmark_config(
    *,
    inference_fps: int,
    target_min_fps: float | None,
    acceptance_mode: bool,
    source_fps: float | None = None,
) -> None:
    """Enforce acceptance-mode threshold and prevent inference cap or source FPS below target."""
    if acceptance_mode and (target_min_fps is None or not math.isfinite(target_min_fps) or target_min_fps <= 0):
        raise ValueError("acceptance_mode requires a positive finite target_min_fps")
    if target_min_fps is not None:
        if not math.isfinite(target_min_fps) or target_min_fps <= 0:
            raise ValueError(f"target_min_fps must be positive and finite, got {target_min_fps!r}")
        if inference_fps < target_min_fps:
            raise ValueError(
                f"inference_fps ({inference_fps}) cannot be lower than target_min_fps ({target_min_fps})"
            )
        if source_fps is not None and source_fps + 1e-6 < target_min_fps:
            raise ValueError(
                f"source_fps ({source_fps}) is lower than target_min_fps ({target_min_fps})"
            )


def detect_actual_precision(detector: Any) -> dict[str, Any]:
    """Inspect actual runtime backend & precision rather than trusting boolean flags alone."""
    model_info = detector.get_model_info()
    backend = str(model_info.get("backend") or "unknown")
    reported_half = bool(model_info.get("half_precision", False))
    actual_dtype = "unknown"
    actual_device = str(model_info.get("device_id") or model_info.get("device") or "unknown")
    verification_method = "none"

    inner = getattr(detector, "model", None)
    if backend == "onnx-cpu" or hasattr(inner, "session"):
        session = getattr(inner, "session", inner)
        get_providers = getattr(session, "get_providers", None)
        if callable(get_providers):
            actual_device = ",".join(str(p) for p in get_providers())
            actual_dtype = "onnx_fp32_or_graph"
            verification_method = "onnxruntime.InferenceSession.get_providers"
    elif "openvino" in backend.lower() or hasattr(inner, "compiled_model"):
        actual_dtype = str(getattr(inner, "precision", "openvino_compiled"))
        actual_device = str(getattr(inner, "device", actual_device))
        verification_method = "openvino.compiled_model"
    elif "tensorrt" in backend.lower() or hasattr(inner, "engine"):
        actual_dtype = str(getattr(inner, "precision", "tensorrt_engine"))
        actual_device = str(getattr(inner, "device", actual_device))
        verification_method = "tensorrt.engine"
    else:
        nn_mod = getattr(inner, "model", inner)
        params_fn = getattr(nn_mod, "parameters", None)
        if callable(params_fn):
            try:
                first_param = next(params_fn())
                actual_dtype = str(first_param.dtype)
                actual_device = str(first_param.device)
                verification_method = "torch.nn.Module.parameters().dtype"
            except StopIteration:
                actual_dtype = "no_parameters"
            except Exception as exc:
                actual_dtype = f"inspect_error:{type(exc).__name__}"
    return {
        "backend": backend,
        "reported_half_precision": reported_half,
        "actual_parameter_dtype": actual_dtype,
        "actual_parameter_device": actual_device,
        "verification_method": verification_method,
    }


def reconcile_frame_counters(
    decoded_frames: int,
    inference_frames: int,
    dropped_counter_delta: int,
    inference_target_fps: int,
    duration_seconds: float,
) -> dict[str, Any]:
    """Keep observed counters strictly separate from estimated sampling breakdown."""
    decoded = max(0, int(decoded_frames))
    inferred = max(0, int(inference_frames))
    capture_minus_inference = max(0, decoded - inferred)
    expected_target = min(decoded, max(0, int(round(float(inference_target_fps) * float(duration_seconds)))))
    intentional_sampling_skipped = max(0, decoded - expected_target)
    contention_or_lag_unprocessed = max(0, expected_target - inferred)
    return {
        "decoded_frames": decoded,
        "inference_frames": inferred,
        "observed_counters": {
            "capture_minus_inference": capture_minus_inference,
            "dropped_counter_delta": max(0, int(dropped_counter_delta)),
        },
        "estimated_sampling_breakdown": {
            "expected_target_frames": expected_target,
            "intentional_sampling_skipped": intentional_sampling_skipped,
            "contention_or_lag_unprocessed": contention_or_lag_unprocessed,
            "is_estimate": True,
        },
        "capture_minus_inference": capture_minus_inference,
        "expected_target_frames": expected_target,
        "intentional_sampling_skipped": intentional_sampling_skipped,
        "contention_or_lag_unprocessed": contention_or_lag_unprocessed,
        "dropped_counter_delta": max(0, int(dropped_counter_delta)),
        "reconciliation_note": (
            "camera_manager.dropped_frames equals captured_frames - processed_frames "
            "(observed total combining intentional sampling and contention; breakdown is estimated)."
        ),
    }


def evaluate_statuses(
    camera_rows: list[dict[str, Any]],
    target_min_fps: float | None,
    *,
    expected_streams: int = 4,
    expected_backend: str | None = None,
    actual_backend: str | None = None,
) -> dict[str, Any]:
    """Enforce unique 4-camera count, finite positive FPS, backend match, and threshold separation."""
    unique_cam_ids = {str(row.get("camera_id")) for row in camera_rows if row.get("camera_id")}
    stream_count_ok = len(camera_rows) == expected_streams and len(unique_cam_ids) == expected_streams

    valid_fps: list[float] = []
    fps_all_valid = bool(camera_rows)
    for row in camera_rows:
        raw_fps = row.get("inference_fps")
        try:
            fps_val = float(raw_fps)
        except (TypeError, ValueError):
            fps_all_valid = False
            continue
        if not math.isfinite(fps_val) or fps_val <= 0:
            fps_all_valid = False
            continue
        valid_fps.append(fps_val)

    metrics_ok = (
        stream_count_ok
        and fps_all_valid
        and all(
            int(row.get("decoded_frames", 0)) > 0 and int(row.get("inference_frames", 0)) > 0
            for row in camera_rows
        )
    )
    metrics_status = "PASS_METRICS" if metrics_ok else "FAIL_METRICS"
    slowest_fps = min(valid_fps) if (fps_all_valid and valid_fps) else 0.0
    aggregate_fps = sum(valid_fps) if (fps_all_valid and valid_fps) else 0.0

    backend_match = True
    if expected_backend is not None:
        backend_match = str(actual_backend or "").strip().lower() == str(expected_backend).strip().lower()

    if not backend_match:
        threshold_status = "FAIL_BACKEND_MISMATCH"
        exit_code = 3
    elif target_min_fps is None:
        threshold_status = "NOT_EVALUATED"
        exit_code = 0 if metrics_ok else 1
    elif metrics_ok and slowest_fps >= float(target_min_fps):
        threshold_status = "PASS_THRESHOLD"
        exit_code = 0
    else:
        threshold_status = "FAIL_THRESHOLD"
        exit_code = 2 if metrics_ok else 1

    return {
        "metrics_status": metrics_status,
        "threshold_status": threshold_status,
        "backend_match": backend_match,
        "expected_streams": expected_streams,
        "unique_camera_ids_count": len(unique_cam_ids),
        "target_min_fps": target_min_fps,
        "slowest_stream_inference_fps": round(slowest_fps, 4),
        "aggregate_inference_fps": round(aggregate_fps, 4),
        "exit_code": exit_code,
    }


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    return round(float(np.percentile(np.asarray(values, dtype=float), pct)), 2)


def _sample_gpu_telemetry() -> tuple[float | None, float | None]:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
            text=True,
            timeout=2,
        ).strip().splitlines()[0]
        util_s, mem_s = [p.strip() for p in out.split(",")[:2]]
        return float(util_s), float(mem_s)
    except Exception:
        return None, None


def stop_process(process: subprocess.Popen[Any] | None, timeout: float = 5.0) -> bool:
    if process is None:
        return True
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                return False
    return process.poll() is not None


def wait_port(host: str, port: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.2)
    return False


def wait_readable(url: str, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
        try:
            if cap.isOpened() and cap.read()[0]:
                return True
        finally:
            cap.release()
        time.sleep(0.25)
    return False


def run(
    duration: float,
    output_root: Path,
    *,
    server: Path = ROOT / ".tools/mediamtx/mediamtx.exe",
    config: Path = ROOT / ".tools/mediamtx/mediamtx.yml",
    video: Path = ROOT / "videovietnam/VN_POS_01.mp4",
    checkpoint: Path = ROOT / "best.pt",
    inference_fps: int = 8,
    warmup_seconds: float = 5.0,
    target_min_fps: float | None = None,
    acceptance_mode: bool = False,
    expected_backend: str | None = None,
    min_free_commit_gb: float = 3.5,
) -> tuple[int, Path]:
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:8]
    artifact_dir = output_root / f"rtsp_metrics_{run_id}"
    artifact_dir.mkdir(parents=True, exist_ok=False)
    reasons: list[str] = []
    publishers: list[subprocess.Popen[Any]] = []
    mediamtx: subprocess.Popen[Any] | None = None
    manager: MultiCameraManager | None = None
    temp = tempfile.TemporaryDirectory(prefix="firewatch_rtsp_")
    started = utc_now()
    camera_rows: list[dict[str, Any]] = []
    prov = git_provenance(ROOT)
    deps = collect_dependency_provenance()
    mem_preflight = check_memory_preflight(min_free_commit_gb=min_free_commit_gb)
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    proc = psutil.Process(os.getpid())
    try:
        if not mem_preflight["passed"]:
            reasons.append(
                f"BLOCKED_INSUFFICIENT_MEMORY: free_commit_gb={mem_preflight['free_commit_gb']} "
                f"< required {mem_preflight['min_free_commit_gb']}"
            )
            (artifact_dir / "camera_metrics.json").write_text(
                json.dumps(
                    {
                        "run_id": run_id,
                        **prov,
                        "status": "BLOCKED_INSUFFICIENT_MEMORY",
                        "metrics_status": "BLOCKED",
                        "threshold_status": "BLOCKED",
                        "memory_preflight": mem_preflight,
                        "dependencies": deps,
                        "failure_reasons": reasons,
                        "cameras": [],
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            return 4, artifact_dir

        inputs = {}
        for path, label in ((server, "MediaMTX executable"), (config, "MediaMTX configuration"), (video, "test video"), (checkpoint, "checkpoint")):
            if not path.is_file():
                raise FileNotFoundError(f"Missing {label}: {path}")
            digest = hashlib.sha256()
            with path.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(chunk)
            inputs[label] = {"path": str(path), "sha256": digest.hexdigest()}
        if not ffmpeg:
            raise FileNotFoundError("ffmpeg is not available on PATH")
        if not ffprobe:
            raise FileNotFoundError("ffprobe is not available on PATH")

        source_probe = probe_source_fps(video, ffprobe)
        validate_benchmark_config(
            inference_fps=inference_fps,
            target_min_fps=target_min_fps,
            acceptance_mode=acceptance_mode,
            source_fps=source_probe["fps"],
        )

        logs = artifact_dir / "process_logs"
        logs.mkdir()
        mediamtx = subprocess.Popen(
            [str(server), str(config)],
            cwd=ROOT,
            stdout=(logs / "mediamtx.stdout.log").open("wb"),
            stderr=(logs / "mediamtx.stderr.log").open("wb"),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if not wait_port("127.0.0.1", 8554, 10):
            raise RuntimeError("MediaMTX did not bind loopback port 8554")
        urls = [f"rtsp://127.0.0.1:8554/cam{i}" for i in range(1, 5)]
        for index, url in enumerate(urls, 1):
            log = (logs / f"publisher_{index}.log").open("wb")
            publishers.append(subprocess.Popen([
                ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "warning", "-re", "-stream_loop", "-1", "-i", str(video),
                "-c", "copy", "-f", "rtsp", "-rtsp_transport", "tcp", url,
            ], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
        for url in urls:
            if not wait_readable(url, 20):
                raise RuntimeError(f"RTSP endpoint was not readable: {url}")

        os.environ["FIREWATCH_RTSP_HOSTS"] = "127.0.0.1"
        db_path = Path(temp.name) / "metrics.db"
        manager = MultiCameraManager(db_path=str(db_path), model_path=str(checkpoint), auto_assign_videos=False)
        model_info = manager.detector.get_model_info()
        if not model_info.get("loaded"):
            raise RuntimeError(f"Detector checkpoint failed to load: {model_info.get('error')}")
        precision_info = detect_actual_precision(manager.detector)
        camera_ids = []
        for index, url in enumerate(urls, 1):
            camera_id = manager.add_camera(
                f"SIMULATED_RTSP_{index}",
                url,
                source_type="IP_CAMERA",
                source_reference=url,
                auto_start=False,
                inference_fps=inference_fps,
            )
            camera_ids.append(camera_id)
            manager.start_camera(camera_id)

        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            snapshots = {item["cam_id"]: item for item in manager.get_all_snapshots()}
            if all(snapshots[cid]["processed_frames"] > 0 for cid in camera_ids):
                break
            time.sleep(0.25)
        if warmup_seconds > 0:
            time.sleep(warmup_seconds)

        initial = {cid: manager.workers[cid].get_snapshot() for cid in camera_ids}
        proc.cpu_percent(interval=None)
        infer_lat_samples: dict[str, list[float]] = {cid: [] for cid in camera_ids}
        e2e_lat_samples: dict[str, list[float]] = {cid: [] for cid in camera_ids}
        queue_peaks: dict[str, int] = {cid: 0 for cid in camera_ids}
        cpu_samples: list[float] = []
        ram_samples: list[float] = []
        gpu_util_samples: list[float] = []
        gpu_vram_samples: list[float] = []

        measurement_start = time.monotonic()
        wall_start = utc_now()
        end_target = measurement_start + duration
        while time.monotonic() < end_target:
            time.sleep(min(1.0, max(0.05, end_target - time.monotonic())))
            cpu_samples.append(proc.cpu_percent(interval=None))
            ram_samples.append(proc.memory_info().rss / (1024 * 1024))
            g_util, g_vram = _sample_gpu_telemetry()
            if g_util is not None:
                gpu_util_samples.append(g_util)
            if g_vram is not None:
                gpu_vram_samples.append(g_vram)
            for cid in camera_ids:
                snap = manager.workers[cid].get_snapshot()
                if snap.get("infer_ms") is not None:
                    infer_lat_samples[cid].append(float(snap["infer_ms"]))
                if snap.get("end_to_end_latency_ms") is not None:
                    e2e_lat_samples[cid].append(float(snap["end_to_end_latency_ms"]))
                q_depth = int(snap.get("queue_depth") or snap.get("pending_frames") or 0)
                if q_depth > queue_peaks[cid]:
                    queue_peaks[cid] = q_depth
        measurement_end = time.monotonic()
        wall_end = utc_now()
        elapsed = measurement_end - measurement_start
        final = {cid: manager.workers[cid].get_snapshot() for cid in camera_ids}

        healthy_workers: list[str] = []
        unhealthy_workers: list[str] = []
        for cid in camera_ids:
            before, after = initial[cid], final[cid]
            decoded = max(0, int(after["captured_frames"]) - int(before["captured_frames"]))
            inferred = max(0, int(after["processed_frames"]) - int(before["processed_frames"]))
            drop_delta = max(0, int(after.get("dropped_frames", 0)) - int(before.get("dropped_frames", 0)))
            reconnect_delta = max(0, int(after.get("reconnect_attempts", 0)) - int(before.get("reconnect_attempts", 0)))
            final_state = str(after.get("status") or "")
            if final_state == "CONNECTED":
                healthy_workers.append(cid)
            else:
                unhealthy_workers.append(cid)
            reconciled = reconcile_frame_counters(decoded, inferred, drop_delta, inference_fps, elapsed)
            camera_rows.append({
                "camera_id": cid,
                "source_id": f"SIMULATED_RTSP_{camera_ids.index(cid)+1}",
                "endpoint": urls[camera_ids.index(cid)],
                "measurement_start": wall_start,
                "measurement_end": wall_end,
                "duration_seconds": elapsed,
                "inference_target_fps": inference_fps,
                "capture_fps": decoded / elapsed if elapsed > 0 else None,
                "inference_fps": inferred / elapsed if elapsed > 0 else None,
                "reported_capture_fps": after.get("capture_fps"),
                "reported_inference_fps": after.get("inference_fps"),
                "sampled_inference_latency_p50_ms": _percentile(infer_lat_samples[cid], 50),
                "sampled_inference_latency_p95_ms": _percentile(infer_lat_samples[cid], 95),
                "sampled_end_to_end_latency_p50_ms": _percentile(e2e_lat_samples[cid], 50),
                "sampled_end_to_end_latency_p95_ms": _percentile(e2e_lat_samples[cid], 95),
                "latency_sampling_method": "periodic_snapshot_1hz",
                "queue_peak_sampled": queue_peaks[cid],
                "reconnect_attempts_total": after.get("reconnect_attempts"),
                "reconnect_delta": reconnect_delta,
                "final_state": final_state,
                **reconciled,
            })

        verdict = evaluate_statuses(
            camera_rows,
            target_min_fps,
            expected_streams=4,
            expected_backend=expected_backend,
            actual_backend=precision_info["backend"],
        )
        payload = {
            "run_id": run_id,
            **prov,
            "status": verdict["metrics_status"],
            "metrics_status": verdict["metrics_status"],
            "threshold_status": verdict["threshold_status"],
            "backend_match": verdict["backend_match"],
            "expected_backend": expected_backend,
            "acceptance_mode": acceptance_mode,
            "target_min_fps": target_min_fps,
            "slowest_stream_inference_fps": verdict["slowest_stream_inference_fps"],
            "aggregate_inference_fps": verdict["aggregate_inference_fps"],
            "worker_health": {
                "all_connected": len(unhealthy_workers) == 0 and len(healthy_workers) == 4,
                "healthy_workers": healthy_workers,
                "unhealthy_workers": unhealthy_workers,
            },
            "memory_preflight": mem_preflight,
            "source_probe": source_probe,
            "failure_reasons": reasons,
            "started_at": started,
            "warmup_seconds": warmup_seconds,
            "measurement_start": wall_start,
            "measurement_end": wall_end,
            "measurement_duration_seconds": elapsed,
            "inference_target_fps": inference_fps,
            "telemetry": {
                "samples": len(cpu_samples),
                "sampling_method": "periodic_snapshot_1hz",
                "process_cpu_percent_p50": _percentile(cpu_samples, 50),
                "process_cpu_percent_peak": round(max(cpu_samples), 2) if cpu_samples else None,
                "process_ram_mib_peak": round(max(ram_samples), 2) if ram_samples else None,
                "gpu_utilization_percent_p50": _percentile(gpu_util_samples, 50),
                "gpu_utilization_percent_peak": round(max(gpu_util_samples), 2) if gpu_util_samples else None,
                "gpu_vram_mib_peak": round(max(gpu_vram_samples), 2) if gpu_vram_samples else None,
            },
            "dependencies": deps,
            "environment": {
                "platform": platform.platform(),
                "python": sys.version,
                "numpy": np.__version__,
                "torch": torch.__version__,
                "cuda_available": torch.cuda.is_available(),
                "opencv": cv2.__version__,
                "mediaMTX": subprocess.check_output([str(server), "--version"], text=True, timeout=5).strip(),
                "ffmpeg": subprocess.run([ffmpeg, "-version"], capture_output=True, text=True, timeout=5).stdout.splitlines()[0],
            },
            "source_scope": "FILE_REPUBLISHED_OVER_LOOPBACK_RTSP",
            "inputs": inputs,
            "model": model_info,
            "actual_runtime": precision_info,
            "measurement_method": "counter deltas / time.monotonic; periodic 1Hz sampled latency/CPU/RAM/GPU telemetry",
            "cameras": camera_rows,
        }
        (artifact_dir / "camera_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return verdict["exit_code"], artifact_dir
    except Exception as exc:
        reasons.append(f"{type(exc).__name__}: {exc}")
        (artifact_dir / "camera_metrics.json").write_text(
            json.dumps({"run_id": run_id, **prov, "status": "BLOCKED", "metrics_status": "BLOCKED", "threshold_status": "BLOCKED", "memory_preflight": mem_preflight, "dependencies": deps, "failure_reasons": reasons, "cameras": camera_rows}, indent=2),
            encoding="utf-8",
        )
        raise
    finally:
        if manager is not None:
            manager.close()
        for process in publishers:
            stop_process(process)
        stop_process(mediamtx)
        temp.cleanup()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration-seconds", type=float, default=15.0)
    parser.add_argument("--warmup-seconds", type=float, default=5.0)
    parser.add_argument("--output-root", type=Path, default=ROOT / "runs" / "benchmarks" / "week7")
    parser.add_argument("--server", type=Path, default=ROOT / ".tools/mediamtx/mediamtx.exe")
    parser.add_argument("--config", type=Path, default=ROOT / ".tools/mediamtx/mediamtx.yml")
    parser.add_argument("--video", type=Path, default=ROOT / "videovietnam/VN_POS_01.mp4")
    parser.add_argument("--checkpoint", type=Path, default=ROOT / "best.pt")
    parser.add_argument("--inference-fps", type=int, default=8)
    parser.add_argument("--target-min-fps", type=float, default=None)
    parser.add_argument("--acceptance-mode", action="store_true")
    parser.add_argument("--expected-backend", type=str, default=None)
    parser.add_argument("--min-free-commit-gb", type=float, default=3.5)
    args = parser.parse_args()
    if args.duration_seconds <= 0 or args.duration_seconds > 3600:
        parser.error("duration must be greater than zero and at most one hour")
    if args.warmup_seconds < 0 or args.warmup_seconds > 300:
        parser.error("warmup-seconds must be between 0 and 300")
    if args.inference_fps <= 0 or args.inference_fps > 120:
        parser.error("inference-fps must be between 1 and 120")
    try:
        validate_benchmark_config(
            inference_fps=args.inference_fps,
            target_min_fps=args.target_min_fps,
            acceptance_mode=args.acceptance_mode,
        )
    except ValueError as exc:
        parser.error(str(exc))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    code, path = run(
        args.duration_seconds,
        args.output_root,
        server=args.server.resolve(),
        config=args.config.resolve(),
        video=args.video.resolve(),
        checkpoint=args.checkpoint.resolve(),
        inference_fps=args.inference_fps,
        warmup_seconds=args.warmup_seconds,
        target_min_fps=args.target_min_fps,
        acceptance_mode=args.acceptance_mode,
        expected_backend=args.expected_backend,
        min_free_commit_gb=args.min_free_commit_gb,
    )
    data = json.loads((path / "camera_metrics.json").read_text(encoding="utf-8"))
    print(
        f"metrics_status={data['metrics_status']} threshold_status={data['threshold_status']} "
        f"slowest_fps={data.get('slowest_stream_inference_fps')} artifact={path / 'camera_metrics.json'} exit_code={code}"
    )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
