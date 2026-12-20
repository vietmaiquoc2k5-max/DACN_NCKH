"""Sample the application pipeline with local video files and isolated SQLite."""

from __future__ import annotations

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import platform
import sqlite3
import sys
import time

import numpy as np
import psutil
import torch
import cv2

from scripts.week6.run_export_parity_and_bench import ROOT, _git_sha, _gpu_snapshot, _sha256_file
from src.camera_manager import MultiCameraManager
from src.runtime_config import RuntimeInferenceConfig


SOURCE_DIR = ROOT / "FireSmokeLabeler/videos"
SOURCES = tuple(SOURCE_DIR / name for name in (
    "posVideo1.868.avi", "posVideo2.871.avi", "posVideo3.872.avi", "posVideo4.873.avi",
))
PROFILE = ROOT / "configs/runtime/week7_baseline_provisional.json"
SAMPLE_PERIOD_SEC = 0.1


def _sample(manager, cameras):
    return {snap["cam_id"]: {
        key: snap[key] for key in (
            "is_connected", "status", "captured_frames", "processed_frames", "inference_accounting",
            "queue_depth", "end_to_end_latency_ms", "inference_imgsz",
        )
    } for snap in manager.get_selected_snapshots(cameras)}


def _run_repeat(output, config, sources, seconds, warmup):
    output.mkdir()
    database = output / "pipeline.sqlite"
    cwd = Path.cwd()
    os.chdir(output)
    try:
        manager = MultiCameraManager(db_path=str(database), auto_assign_videos=False, runtime_config=config)
        manager.settings.mute_audio = True
        try:
            detector = manager.detector.get_model_info()
            if not detector["loaded"]:
                raise RuntimeError("The pinned detector could not load")
            cameras = [manager.add_camera(
                f"Local file {i}", str(path), source_type="VIDEO_TEST", inference_fps=60,
                auto_reconnect=False, telegram_enabled=False,
            ) for i, path in enumerate(sources, 1)]
            for camera in cameras:
                manager.start_camera(camera)
            deadline = time.monotonic() + 30
            while True:
                start = _sample(manager, cameras)
                if all(s["is_connected"] and s["processed_frames"] >= warmup for s in start.values()):
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError(f"Local source did not complete warmup: {start}")
                time.sleep(SAMPLE_PERIOD_SEC)

            proc = psutil.Process()
            proc.cpu_percent()
            psutil.cpu_percent()
            gpu = config.device.startswith("cuda")
            if gpu:
                torch.cuda.reset_peak_memory_stats()
            begin = time.monotonic()
            traces = []
            while time.monotonic() - begin < seconds:
                time.sleep(min(SAMPLE_PERIOD_SEC, max(0, seconds - (time.monotonic() - begin))))
                traces.append({"elapsed_sec": time.monotonic() - begin, "cameras": _sample(manager, cameras)})
            elapsed = traces[-1]["elapsed_sec"]
            end = traces[-1]["cameras"]
            cpu = {"process_pct": proc.cpu_percent(), "system_pct": psutil.cpu_percent(), "rss": proc.memory_info().rss}
            gpu_usage = _gpu_snapshot() if gpu else None
            peak_vram = torch.cuda.max_memory_allocated() if gpu else None
        finally:
            manager.close()
    finally:
        os.chdir(cwd)

    with closing(sqlite3.connect(database)) as conn:
        events = dict(conn.execute("SELECT camera_name, COUNT(*) FROM alert_logs GROUP BY camera_name"))
        notification_jobs = conn.execute("SELECT COUNT(*) FROM notification_jobs").fetchone()[0]
        integrity = conn.execute("PRAGMA quick_check").fetchone()[0]
    per_camera = []
    for camera, source in zip(cameras, sources, strict=True):
        first, last = start[camera], end[camera]
        counters = {key: value - first["inference_accounting"][key] for key, value in last["inference_accounting"].items()}
        frames = last["captured_frames"] - first["captured_frames"]
        processed = last["processed_frames"] - first["processed_frames"]
        active = [row["cameras"][camera] for row in traces]
        observations = {row["processed_frames"]: row["end_to_end_latency_ms"] for row in active
                        if row["processed_frames"] > first["processed_frames"]}
        per_camera.append({
            "source": source.name, "camera": camera, "captured_frames": frames, "processed_frames": processed,
            "unprocessed_frame_delta": frames - processed, "processed_fps": processed / elapsed,
            "latency_samples": len(observations),
            "latency_sample_p50_ms": float(np.percentile(list(observations.values()), 50)) if observations else None,
            "latency_sample_p95_ms": float(np.percentile(list(observations.values()), 95)) if observations else None,
            "max_sampled_queue_depth": max(row["queue_depth"] for row in active),
            "disconnected_samples": sum(not row["is_connected"] for row in active),
            "inference_accounting": counters, "event_rows_total_including_warmup": events.get(camera, 0),
        })
    return {
        "seconds": elapsed, "per_camera": per_camera, "cpu": cpu, "gpu_util_and_mib_at_end": gpu_usage,
        "torch_peak_vram_bytes": peak_vram, "samples": traces, "sqlite_quick_check": integrity,
        "sqlite_notification_jobs": notification_jobs,
        "total_fps": sum(row["processed_fps"] for row in per_camera),
        "slowest_fps": min(row["processed_fps"] for row in per_camera),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("cpu", "cuda:0"), required=True)
    parser.add_argument("--streams", type=int, nargs="+", default=[1, 2, 4], choices=(1, 2, 4))
    parser.add_argument("--seconds", type=float, default=6)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--warmup-frames", type=int, default=8)
    args = parser.parse_args()
    if not np.isfinite(args.seconds) or args.seconds < 1 or min(args.repeats, args.warmup_frames) < 1:
        parser.error("Positive durations, repeats and warmup frames are required")
    if args.device != "cpu" and not torch.cuda.is_available():
        parser.error("CUDA was requested and is unavailable")
    source_inventory = {str(path.relative_to(ROOT)): _sha256_file(path) for path in SOURCES[:max(args.streams)]}
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    os.environ.update(ALERTS_ENABLED="false", WEB_PUSH_ENABLED="false", SDL_AUDIODRIVER="dummy")
    profile = json.loads(PROFILE.read_bytes())
    profile["inference"]["device"] = args.device
    config_path = output / "profile.json"
    config_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    config = RuntimeInferenceConfig.from_file(str(config_path))
    metadata = {
        "git_sha": _git_sha(), "runner_sha256": _sha256_file(Path(__file__)), "command": [sys.executable, *sys.argv],
        "scope": "production application workers, local files, isolated SQLite, outbound delivery disabled",
        "profile_sha256": _sha256_file(config_path), "checkpoint_sha256": config.checkpoint_sha256,
        "sources": source_inventory, "device": args.device, "warmup_frames": args.warmup_frames,
        "seconds_target": args.seconds, "sample_period_sec": SAMPLE_PERIOD_SEC,
        "environment": {
            "os": platform.platform(), "cpu": platform.processor(), "logical_cpus": os.cpu_count(),
            "python": platform.python_version(), "torch": torch.__version__, "opencv": cv2.__version__,
            "cuda": torch.version.cuda, "cudnn": torch.backends.cudnn.version(),
            "gpu": torch.cuda.get_device_name(0) if args.device != "cpu" else None,
            "torch_cpu_threads": torch.get_num_threads(),
        },
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    failed = False
    with (output / "results.jsonl").open("x", encoding="utf-8") as handle:
        for count in args.streams:
            for repeat in range(1, args.repeats + 1):
                run = _run_repeat(output / f"streams_{count}_repeat_{repeat}", config, SOURCES[:count],
                                  args.seconds, args.warmup_frames)
                row = {"streams": count, "repeat": repeat, **run}
                handle.write(json.dumps(row, allow_nan=False) + "\n")
                handle.flush()
                print(f"{args.device} {count} stream(s) repeat {repeat}: {run['slowest_fps']:.2f} slowest FPS", flush=True)
                failed |= run["sqlite_quick_check"] != "ok" or any(
                    camera["disconnected_samples"] or not camera["processed_frames"]
                    or camera["inference_accounting"]["inference_errors"] for camera in run["per_camera"]
                )
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
