"""Benchmark the pinned model on local files, without GT, tuning, alerts, or production writes."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import threading
import time

import cv2
import numpy as np
import psutil
import torch
from ultralytics import YOLO, __version__ as ultralytics_version
from ultralytics.data.augment import LetterBox
from ultralytics.utils import ops
from ultralytics.utils.nms import non_max_suppression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.bytetrack_adapter import ByteTrackAdapter
from src.temporal_features import TemporalFeatureExtractor
from src.temporal_verifier import DetectionBox, TemporalVerifier

CHECKPOINT = ROOT / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
EXPECTED_SHA = "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6"
SOURCES = [ROOT / "FireSmokeLabeler/videos" / p for p in (
    "posVideo1.868.avi", "posVideo2.871.avi", "posVideo3.872.avi", "posVideo4.873.avi",
)]
IMGSZ = 640
CONF = 0.35


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for chunk in iter(lambda: handle.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def gpu_snapshot():
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True, timeout=8,
        )
        return [int(cell.strip()) for cell in result.stdout.splitlines()[0].split(",")]
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


class Backend:
    def __init__(self, device: str) -> None:
        self.device = torch.device(device)
        self.half = self.device.type == "cuda"
        self.net = YOLO(str(CHECKPOINT)).model.to(self.device).eval().fuse(verbose=False)
        if self.half:
            self.net.half()
        self.names = {int(k): str(v).upper() for k, v in self.net.names.items()}
        if self.names != {0: "SMOKE", 1: "FIRE"}:
            raise ValueError(f"Unexpected class mapping: {self.names}")
        self.letterbox = LetterBox(new_shape=(IMGSZ, IMGSZ), auto=False)
        self.lock = threading.Lock()

    def synchronize(self) -> None:
        if self.half:
            torch.cuda.synchronize(self.device)

    def preprocess(self, frame):
        image = self.letterbox(image=frame)
        chw = np.ascontiguousarray(image[:, :, ::-1].transpose(2, 0, 1)[None])
        tensor = torch.from_numpy(chw).to(self.device)
        tensor = tensor.half() if self.half else tensor.float()
        return tensor.div_(255.0)

    @torch.inference_mode()
    def timed_forward(self, tensor):
        queued = time.perf_counter()
        with self.lock:
            start = time.perf_counter()
            pred = self.net(tensor)
            self.synchronize()
            return (pred[0] if isinstance(pred, (list, tuple)) else pred,
                    (time.perf_counter() - start) * 1000, (start - queued) * 1000)

    def forward(self, tensor):
        prediction, forward_ms, _ = self.timed_forward(tensor)
        return prediction, forward_ms

    @torch.inference_mode()
    def postprocess(self, pred, frame, tensor):
        raw = non_max_suppression(pred, CONF, 0.70, max_det=25, nc=len(self.names))[0]
        if raw.numel() == 0:
            return []
        raw[:, :4] = ops.scale_boxes(tensor.shape[2:], raw[:, :4], frame.shape)
        results = []
        h, w = frame.shape[:2]
        for x1, y1, x2, y2, conf, cls in raw.float().cpu().tolist():
            if not (x1 < x2 and y1 < y2):
                continue
            class_id = int(cls)
            results.append(DetectionBox(
                cls_id=class_id, label=self.names[class_id], confidence=conf,
                xyxy=(int(x1), int(y1), int(x2), int(y2)),
                norm_xywh=((x1 + x2) / (2*w), (y1+y2) / (2*h), (x2-x1)/w, (y2-y1)/h),
            ))
        return results


def statistics_ms(values):
    if not values:
        return None
    return dict(zip(
        ("mean", "p50", "p95", "p99"),
        (float(np.mean(values)), *map(float, np.percentile(values, [50, 95, 99]))),
    ))


def first_frame(path):
    cap = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
    try:
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError(f"Cannot read {path}")
        return frame
    finally:
        cap.release()


def model_only(backend, seconds, warmup):
    tensor = backend.preprocess(first_frame(SOURCES[0]))
    for _ in range(warmup):
        backend.forward(tensor)
    start = time.perf_counter()
    latencies = []
    while time.perf_counter() - start < seconds:
        _, elapsed = backend.forward(tensor)
        latencies.append(elapsed)
    duration = time.perf_counter() - start
    return [{"stream": 1, "samples": len(latencies), "seconds": duration,
             "fps": len(latencies) / duration, "ms": {"inference": statistics_ms(latencies)},
             "dropped_frames": None, "queue_backlog": None, "source_loops": None}]


def stream_worker(index, source, backend, warmup, barrier, clock):
    cap = cv2.VideoCapture(str(source), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 1])
    start = None
    try:
        tracker = ByteTrackAdapter(per_class=True)
        features = TemporalFeatureExtractor()
        verifier = TemporalVerifier(window_size_n=8, confirm_frames_k=3, suspect_frames_k=1,
                                    cooldown_sec=5, feature_threshold=0.02)
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or fps <= 0:
            raise RuntimeError(f"Invalid source: {source}")
        position = 0
        prep_frames = 0
        source_loops = 0
        durations_by_stage = [[] for _ in range(7)]
        while prep_frames < warmup or time.perf_counter() < clock["end"]:
            begin = time.perf_counter()
            ok, frame = cap.read()
            if not ok:
                source_loops += int(start is not None)
                if not cap.set(cv2.CAP_PROP_POS_FRAMES, 0):
                    raise RuntimeError(f"Cannot seek source {source}")
                tracker.reset()
                verifier.reset()
                features = TemporalFeatureExtractor()
                ok, frame = cap.read()
                if not ok:
                    raise RuntimeError(f"Cannot replay source {source}")
                position = 0
            decoded = time.perf_counter()
            tensor = backend.preprocess(frame)
            backend.synchronize()
            prepared = time.perf_counter()
            output, infer_ms, lock_wait_ms = backend.timed_forward(tensor)
            inferred = time.perf_counter()
            detections = backend.postprocess(output, frame, tensor)
            postprocessed = time.perf_counter()
            tracked = tracker.update(detections, frame=frame)
            pts = position / fps
            feature_map = {
                box.track_id: features.update(box.track_id, frame, box.xyxy, pts)
                for box in tracked if box.track_id > 0
            }
            verifier.update(tracked, tracks_assigned=True, feature_map=feature_map, timestamp_sec=pts)
            verified = time.perf_counter()
            position += 1
            if prep_frames < warmup:
                prep_frames += 1
                if prep_frames == warmup:
                    barrier.wait()
                    start = clock["start"]
                continue
            values = ((decoded-begin)*1000, (prepared-decoded)*1000, infer_ms,
                      (postprocessed-inferred)*1000, (verified-postprocessed)*1000,
                      (verified-begin)*1000, lock_wait_ms)
            for stage, value in zip(durations_by_stage, values):
                stage.append(value)
        elapsed = time.perf_counter() - start
        names = ("decode", "preprocess", "inference", "postprocess", "temporal", "total", "inference_wait")
        samples = len(durations_by_stage[0])
        return {"stream": index, "source": str(source.relative_to(ROOT)), "samples": samples,
                "seconds": elapsed, "fps": samples / elapsed,
                "ms": {key: statistics_ms(data) for key, data in zip(names, durations_by_stage)},
                "source_loops": source_loops, "dropped_frames": 0, "queue_backlog": None}
    except Exception:
        barrier.abort()
        raise
    finally:
        cap.release()


def streams(backend, count, seconds, warmup):
    clock = {}
    def start():
        clock["start"] = time.perf_counter()
        clock["end"] = clock["start"] + seconds
    gate = threading.Barrier(count, action=start, timeout=120)
    with ThreadPoolExecutor(max_workers=count) as pool:
        futures = [pool.submit(stream_worker, index, source, backend, warmup, gate, clock)
                   for index, source in enumerate(SOURCES[:count], start=1)]
        return [f.result() for f in futures]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--warmup", type=int, default=30)
    parser.add_argument("--devices", nargs="+", default=["cpu", "cuda:0"])
    parser.add_argument("--streams", nargs="+", type=int, default=[1, 2, 4])
    parser.add_argument("--torch-threads", type=int, default=4)
    args = parser.parse_args()
    if (min(args.seconds, args.repeats, args.warmup, args.torch_threads) < 1
            or not all(1 <= count <= len(SOURCES) for count in args.streams)):
        parser.error("Positive protocol durations and 1–4 streams required")
    if sha256(CHECKPOINT) != EXPECTED_SHA:
        raise RuntimeError("Checkpoint hash mismatch")
    cv2.setNumThreads(1)
    torch.set_num_threads(args.torch_threads)
    torch.manual_seed(42)
    process = psutil.Process()
    profile = {"platform": platform.platform(), "processor": platform.processor(),
               "logical_cpus": psutil.cpu_count(), "physical_cpus": psutil.cpu_count(logical=False),
               "ram_bytes": psutil.virtual_memory().total, "python": sys.version, "torch": torch.__version__,
               "cuda_version": torch.version.cuda, "cuda_available": torch.cuda.is_available(),
               "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
               "opencv": cv2.__version__, "ultralytics": ultralytics_version,
               "sources": {str(p.relative_to(ROOT)): sha256(p) for p in SOURCES},
               "checkpoint": str(CHECKPOINT.relative_to(ROOT)), "checkpoint_sha256": EXPECTED_SHA,
               "seed": 42, "imgsz": IMGSZ, "batch_size": 1, "warmup_per_stream": args.warmup,
               "measurement_seconds": args.seconds, "repetitions": args.repeats,
               "protocol": "EXPERIMENTAL_LOCAL_FILE", "torch_cpu_threads": torch.get_num_threads(),
               "opencv_threads": cv2.getNumThreads(), "ffmpeg_decode_threads_per_stream": 1,
               "inference_wait": "time between requesting and acquiring the shared forward lock",
               "application_queue": None, "ui_serialization_in_pipeline": False}
    with (args.output / "week6_hardware_profile.json").open("x", encoding="utf-8") as profile_file:
        json.dump(profile, profile_file, indent=2)
    with (args.output / "week6_benchmark_raw_logs.jsonl").open("x", encoding="utf-8") as raw, \
         (args.output / "week6_benchmark_results.csv").open("x", encoding="utf-8", newline="") as csv_file:
        cols = ("backend", "mode", "streams", "repeat", "stream", "fps", "samples", "seconds",
                "mean_ms", "p50_ms", "p95_ms", "p99_ms", "total_fps", "slowest_fps")
        writer = csv.DictWriter(csv_file, fieldnames=cols)
        writer.writeheader()
        for device in args.devices:
            if device.startswith("cuda") and not torch.cuda.is_available():
                continue
            backend = Backend(device)
            for mode, count in [("model_only", 1), *[("file_pipeline", n) for n in args.streams]]:
                for repeat in range(1, args.repeats + 1):
                    process.cpu_percent()
                    psutil.cpu_percent()
                    if backend.half:
                        torch.cuda.reset_peak_memory_stats(backend.device)
                    started = time.time()
                    measured = (model_only(backend, args.seconds, args.warmup) if mode == "model_only"
                                else streams(backend, count, args.seconds, args.warmup))
                    gpu = gpu_snapshot() if backend.half else None
                    load = {"process_cpu_pct": process.cpu_percent(), "system_cpu_pct": psutil.cpu_percent(),
                            "rss_bytes_end": process.memory_info().rss,
                            "system_ram_pct_end": psutil.virtual_memory().percent,
                            "gpu_util_pct_end": gpu[0] if gpu else None,
                            "gpu_memory_mib_end": gpu[1] if gpu else None,
                            "torch_peak_vram_bytes": torch.cuda.max_memory_allocated(backend.device) if backend.half else None}
                    fps = [row["fps"] for row in measured]
                    common = {"backend": device, "mode": mode, "streams": count, "repeat": repeat,
                              "total_fps": sum(fps), "slowest_fps": min(fps)}
                    for row in measured:
                        stats = row["ms"].get("total", row["ms"]["inference"])
                        selected = {k: row[k] for k in ("stream", "fps", "samples", "seconds")}
                        writer.writerow({**common, **selected, **{f"{k}_ms": v for k, v in stats.items()}})
                    raw.write(json.dumps({**common, "started_epoch": started, "resources": load,
                                          "device_precision": "FP16" if backend.half else "FP32",
                                          "streams_detail": measured}) + "\n")
                    raw.flush()
                    csv_file.flush()
                    print(json.dumps(common), flush=True)
            del backend
            if device.startswith("cuda"):
                torch.cuda.empty_cache()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
