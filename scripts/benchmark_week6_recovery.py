"""Experimental batched Week 6 file benchmark. No GT, alerts or Phase 3."""
from __future__ import annotations

import argparse
import csv
import json
import shutil
from contextlib import ExitStack
from pathlib import Path
import time

import cv2
import numpy as np
import psutil
import torch

from benchmark_week6_runtime import (
    Backend, CHECKPOINT, EXPECTED_SHA, IMGSZ, ROOT, SOURCES, ByteTrackAdapter,
    TemporalFeatureExtractor, TemporalVerifier, first_frame, gpu_snapshot, sha256, statistics_ms,
)


def ms(start):
    return (time.perf_counter() - start) * 1000


class VideoStream:
    def __init__(self, path, stack):
        self.path = path
        self.capture = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 1])
        stack.callback(self.capture.release)
        self.fps = self.capture.get(cv2.CAP_PROP_FPS)
        if not self.capture.isOpened() or self.fps <= 0:
            raise RuntimeError(f"Cannot open {path}")
        self.tracker = ByteTrackAdapter(per_class=True)
        self.verifier = TemporalVerifier(window_size_n=8, confirm_frames_k=3,
                                         suspect_frames_k=1, cooldown_sec=5,
                                         feature_threshold=0.02)
        self.features = TemporalFeatureExtractor()
        self.position = 0
        self.loops = 0

    def frame(self):
        start = time.perf_counter()
        if not self.capture.grab():
            if not self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0) or not self.capture.grab():
                raise RuntimeError(f"Cannot replay {self.path}")
            self.tracker.reset()
            self.verifier.reset()
            self.features = TemporalFeatureExtractor()
            self.position = 0
            self.loops += 1
        grab_ms = ms(start)
        start = time.perf_counter()
        ok, image = self.capture.retrieve()
        if not ok:
            raise RuntimeError(f"Cannot retrieve frame from {self.path}")
        return image, grab_ms, ms(start)

    def temporal(self, image, boxes):
        start = time.perf_counter()
        tracked = self.tracker.update(boxes, frame=image)
        tracking_ms = ms(start)
        start = time.perf_counter()
        pts = self.position / self.fps
        features = {
            box.track_id: self.features.update(box.track_id, image, box.xyxy, pts)
            for box in tracked if box.track_id > 0
        }
        self.position += 1
        outcome = self.verifier.update(tracked, tracks_assigned=True,
                                       feature_map=features, timestamp_sec=pts)
        return tracking_ms, ms(start), outcome["alert_level"]


class Batch:
    def __init__(self, backend, count):
        self.backend = backend
        self.host = torch.empty((count, 3, IMGSZ, IMGSZ), dtype=torch.uint8,
                                pin_memory=backend.half)
        self.host_view = self.host.numpy()
        self.events = [torch.cuda.Event(enable_timing=True) for _ in range(3)] if backend.half else None

    def pack(self, index, image):
        start = time.perf_counter()
        padded = self.backend.letterbox(image=image)
        resize = ms(start)
        start = time.perf_counter()
        self.host_view[index] = padded[:, :, ::-1].transpose(2, 0, 1)
        return resize, ms(start)

    @torch.inference_mode()
    def infer(self):
        start = time.perf_counter()
        if self.events:
            self.events[0].record()
        tensor = self.host.to(self.backend.device, non_blocking=self.backend.half)
        tensor = (tensor.half() if self.backend.half else tensor.float()).div_(255)
        transfer = ms(start)
        if self.events:
            self.events[1].record()
        start = time.perf_counter()
        pred = self.backend.net(tensor)
        inference = ms(start)
        if self.events:
            self.events[2].record()
            self.events[2].synchronize()
            transfer = self.events[0].elapsed_time(self.events[1])
            inference = self.events[1].elapsed_time(self.events[2])
        return (pred[0] if isinstance(pred, (tuple, list)) else pred), tensor, transfer, inference


def benchmark(backend, count, duration, warmup):
    stages = ("acquire_decode", "retrieve", "resize", "color_layout", "batch_wait",
              "batch_transfer_normalize", "batch_inference", "nms_postprocess", "tracking",
              "temporal", "total")
    timelines = [{key: [] for key in stages} for _ in range(count)]
    with ExitStack() as stack:
        streams = [VideoStream(path, stack) for path in SOURCES[:count]]
        batch = Batch(backend, count)

        def round_trip(collect):
            pending = []
            for i, stream in enumerate(streams):
                begin = time.perf_counter()
                image, grab, retrieve = stream.frame()
                resize, pack = batch.pack(i, image)
                pending.append((image, begin, grab, retrieve, resize, pack, time.perf_counter()))
            launched = time.perf_counter()
            pred, tensor, transfer, inference = batch.infer()
            for i, (stream, item) in enumerate(zip(streams, pending)):
                image, begin, grab, retrieve, resize, pack, ready = item
                start = time.perf_counter()
                detections = backend.postprocess(pred[i:i + 1], image, tensor)
                post = ms(start)
                track, temporal, _ = stream.temporal(image, detections)
                if collect:
                    values = (grab, retrieve, resize, pack, (launched-ready)*1000, transfer,
                              inference, post, track, temporal, ms(begin))
                    for key, val in zip(stages, values):
                        timelines[i][key].append(val)

        for _ in range(warmup):
            round_trip(False)
        loops_at_start = [s.loops for s in streams]
        started = time.perf_counter()
        while time.perf_counter() - started < duration:
            round_trip(True)
        elapsed = time.perf_counter() - started
        return [{
            "stream": i+1, "source": str(stream.path.relative_to(ROOT)), "seconds": elapsed,
            "samples": len(stages_data["total"]), "fps": len(stages_data["total"]) / elapsed,
            "frame_skips": 0, "queue_backlog": None, "max_frames_in_batch": count,
            "source_loops": stream.loops-loops_at_start[i],
            "ms": {k: statistics_ms(v) for k,v in stages_data.items()}
        } for i,(stream,stages_data) in enumerate(zip(streams,timelines))]


def iou(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    overlap = max(0,x1-x0)*max(0,y1-y0)
    denom = (a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-overlap
    return overlap / denom if denom > 0 else 0


def parity(backend, count=4, rounds=24):
    rows = []
    batch = Batch(backend, count)
    with ExitStack() as stack:
        streams = [VideoStream(path, stack) for path in SOURCES[:count]]
        for index in range(rounds):
            frames = [stream.frame()[0] for stream in streams]
            for i, frame in enumerate(frames):
                batch.pack(i, frame)
            outputs, packed, _, _ = batch.infer()
            for i, frame in enumerate(frames):
                prepared = backend.preprocess(frame)
                reference, _ = backend.forward(prepared)
                a = backend.postprocess(reference, frame, prepared)
                b = backend.postprocess(outputs[i:i+1], frame, packed)
                remaining = list(b)
                matched = 0
                max_conf_delta = 0.0
                for box in a:
                    ranked = [(iou(box.xyxy, item.xyxy), k, item) for k,item in enumerate(remaining)
                              if item.cls_id == box.cls_id]
                    if ranked:
                        jaccard,k,other = max(ranked, key=lambda x:x[0])
                        delta = abs(box.confidence-other.confidence)
                        if jaccard >= 0.98 and delta <= 0.01:
                            remaining.pop(k)
                            matched += 1
                            max_conf_delta = max(max_conf_delta, delta)
                rows.append({
                    "round":index, "stream":i+1, "input_equal":bool(torch.equal(prepared, packed[i:i+1])),
                    "raw_max_abs":float((reference.float()-outputs[i:i+1].float()).abs().max()),
                    "reference_detections":len(a),"batched_detections":len(b),"matched":matched,
                    "max_conf_delta_matched":max_conf_delta if matched else None,
                })
    return rows


def cpu_thread_probe():
    profile = []
    model = Backend("cpu")
    tensor = model.preprocess(first_frame(SOURCES[0]))
    for threads in (4,2,1):
        torch.set_num_threads(threads)
        for _ in range(6):
            model.forward(tensor)
        start = time.perf_counter()
        for _ in range(20):
            model.forward(tensor)
        profile.append({"threads":threads,"frames":20,"ms_per_frame":ms(start)/20})
    return profile, min(profile,key=lambda x:x["ms_per_frame"])["threads"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--warmup", type=int, default=30)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--devices", nargs="+", choices=("cuda:0","cpu"), default=["cuda:0","cpu"])
    parser.add_argument("--streams", nargs="+", type=int, default=[1,2,4])
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if (min(args.seconds,args.repeats,args.warmup) <= 0
            or any(n not in (1,2,4) for n in args.streams)
            or len(set(args.streams)) != len(args.streams)):
        parser.error("Use positive durations and distinct values 1, 2 and/or 4 for streams")
    if not args.smoke and (args.seconds < 60 or args.repeats < 3 or args.warmup < 30):
        parser.error("Recovery requires >=60 seconds, >=30 warmup frames and >=3 repetitions")
    if sha256(CHECKPOINT) != EXPECTED_SHA:
        raise RuntimeError("Checkpoint fingerprint changed")
    if shutil.disk_usage(args.output).free < 3*1024**3 or psutil.virtual_memory().available < 1024**3:
        raise RuntimeError("Insufficient free disk or memory")
    cv2.setNumThreads(1)
    torch.set_num_threads(4)
    torch.manual_seed(42)
    t0=time.time()
    process=psutil.Process()
    report={"checkpoint_sha256":EXPECTED_SHA,"source_hashes":{str(p.relative_to(ROOT)):sha256(p) for p in SOURCES},
            "size":IMGSZ,"seed":42,"settings":vars(args)|{"output":str(args.output)},
            "runtime":{"torch":torch.__version__,"opencv":cv2.__version__,"cuda":torch.version.cuda,
                       "device":torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}}
    args.output.mkdir(parents=True,exist_ok=True)
    with ((args.output/"week6_benchmark_recovery_results.csv").open("x",encoding="utf8",newline="") as csvf,
          (args.output/"week6_recovery_profile.jsonl").open("x",encoding="utf8") as raw,
          (args.output/"week6_batch_parity_raw.jsonl").open("x",encoding="utf8") as parityf):
        fields=("backend","streams","repeat","stream","fps","samples","seconds","mean_ms","p95_ms","p99_ms","total_fps","slowest_fps")
        writer=csv.DictWriter(csvf,fieldnames=fields)
        writer.writeheader()
        for name in args.devices:
            if name=="cuda:0" and not torch.cuda.is_available():
                raise RuntimeError("CUDA requested but unavailable")
            if name=="cpu" and not args.smoke:
                report["cpu_probe"],threads=cpu_thread_probe()
                torch.set_num_threads(threads)
            backend=Backend(name)
            cases=parity(backend, count=max(args.streams), rounds=1 if args.smoke else 24)
            for item in cases:
                parityf.write(json.dumps({"backend":name,**item})+"\n")
            parityf.flush()
            for count in args.streams:
                for repeat in range(1,args.repeats+1):
                    if psutil.virtual_memory().available < 1024**3:
                        raise RuntimeError("Memory floor reached")
                    process.cpu_percent()
                    psutil.cpu_percent()
                    if backend.half:
                        torch.cuda.reset_peak_memory_stats(backend.device)
                    io_before=process.io_counters()
                    start=time.time()
                    measured=benchmark(backend,count,args.seconds,args.warmup)
                    fps=[s["fps"] for s in measured]
                    common=dict(backend=name,streams=count,repeat=repeat,total_fps=sum(fps),slowest_fps=min(fps))
                    gpu=gpu_snapshot() if backend.half else None
                    record={**common, "started_epoch":start, "finished_epoch":time.time(), "streams_detail":measured,
                            "threads":torch.get_num_threads(), "system_cpu_pct":psutil.cpu_percent(),
                            "process_cpu_pct":process.cpu_percent(), "rss_bytes_end":process.memory_info().rss,
                            "system_ram_pct_end":psutil.virtual_memory().percent,
                            "process_read_bytes_delta":process.io_counters().read_bytes-io_before.read_bytes,
                            "gpu_util_pct_end":gpu[0] if gpu else None,"gpu_memory_mib_end":gpu[1] if gpu else None,
                            "gpu_peak_torch_bytes":torch.cuda.max_memory_allocated(backend.device) if backend.half else None}
                    for row in measured:
                        timing=row["ms"]["total"]
                        writer.writerow({**common,**{k:row[k] for k in ("stream","fps","samples","seconds")},
                                         **{k+"_ms":timing[k] for k in ("mean","p95","p99")}})
                    logging_start=time.perf_counter()
                    csvf.flush()
                    record["csv_reporting_flush_ms"]=ms(logging_start)
                    raw.write(json.dumps(record)+"\n")
                    raw.flush()
                    print(json.dumps(common),flush=True)
            del backend
            if name=="cuda:0":
                torch.cuda.empty_cache()
    report.update(started_epoch=t0,finished_epoch=time.time(),exit_code=0)
    with (args.output/"recovery_benchmark_receipt.json").open("x",encoding="utf8") as f:
        json.dump(report,f,indent=2)


if __name__=="__main__":
    main()
