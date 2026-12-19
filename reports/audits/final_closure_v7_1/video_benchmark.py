"""Measure integrated CUDA scheduler with four backpressured local file decoders."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import json
import subprocess
import sys
import threading
import time

import cv2
import numpy as np
import psutil
import torch
from check_parity import HERE, paths, sha

sys.path.insert(0, str(Path.cwd()))
from src.detector import SharedFireSmokeDetector


def main(root: Path, out: Path) -> None:
    """Measure 20 seconds after warmup, plus draining any in-flight requests."""
    out.mkdir(exist_ok=False)
    receipt = json.loads((HERE / "PARITY.json").read_bytes())
    clips = paths(root)
    if [sha(p) for p in clips] != list(receipt["clips"].values()):
        raise ValueError("Clip drift")
    path = root / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
    detector = SharedFireSmokeDetector(model_path=str(path.resolve()), device="cuda:0",
                                       imgsz=640, iou_threshold=0.70,
                                       expected_sha256=receipt["checkpoint"])
    if not detector.uses_gpu_micro_batch():
        raise RuntimeError(detector.error_message)
    starts = []
    barrier = threading.Barrier(5, action=lambda: starts.append(time.perf_counter()), timeout=40)

    def reader(i: int) -> list[dict]:
        cap = cv2.VideoCapture(str(clips[i]))
        rows = []
        loops = 0
        try:
            for j in range(8):
                ok, image = cap.read()
                if not ok or detector.submit_frame_result(
                        image, cam_id=str(i), frame_id=j).status.value != "COMPLETED":
                    raise RuntimeError("warmup failed")
            barrier.wait()
            while time.perf_counter() < starts[0] + 20:
                ok, image = cap.read()
                if not ok:
                    if cap.get(cv2.CAP_PROP_POS_FRAMES) < cap.get(cv2.CAP_PROP_FRAME_COUNT):
                        raise RuntimeError("decoder error")
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, image = cap.read()
                    loops += 1
                    if not ok:
                        raise RuntimeError("replay failed")
                t = time.perf_counter()
                result = detector.submit_frame_result(image, cam_id=str(i), frame_id=8+len(rows))
                end = time.perf_counter()
                rows.append(dict(camera=i, sequence=len(rows), loop=loops,
                                 decoded_index=int(cap.get(cv2.CAP_PROP_POS_FRAMES))-1,
                                 captured_sec=t-starts[0], returned_sec=end-starts[0],
                                 status=result.status.value, batch=result.batch_size,
                                 boxes=len(result.detections or []), queue_ms=result.lock_wait_ms,
                                 latency_ms=(end-t)*1000, inference_share_ms=result.inference_ms))
        finally:
            cap.release()
        return rows

    usage = []
    proc = psutil.Process()
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = [pool.submit(reader, i) for i in range(4)]
            proc.cpu_percent()
            barrier.wait()
            while any(not j.done() for j in jobs):
                gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used",
                                               "--format=csv,noheader,nounits"], text=True)
                util, memory = map(int, gpu.strip().split(","))
                usage.append(dict(seconds=time.perf_counter()-starts[0], process_cpu_pct=proc.cpu_percent(),
                                  rss_bytes=proc.memory_info().rss, system_gpu_pct=util,
                                  system_vram_mib=memory, torch_allocated=torch.cuda.memory_allocated()))
                time.sleep(1)
            streams = [j.result() for j in jobs]
        dtype = str(next(detector.model.model.parameters()).dtype)
    finally:
        detector.close()
    duration = max(rows[-1]["returned_sec"] for rows in streams)
    summary = []
    for rows in streams:
        done = [r for r in rows if r["status"] == "COMPLETED"]
        summary.append(dict(captured=len(rows), processed=len(done), fps=len(done)/duration,
                            coverage=len(done)/len(rows), frames_with_boxes=sum(r["boxes"]>0 for r in done),
                            queue_ms_p50_p95=np.percentile([r["queue_ms"] for r in done], [50,95]).tolist(),
                            latency_ms_p50_p95=np.percentile([r["latency_ms"] for r in done], [50,95]).tolist()))
    with (out / "VIDEO_FRAMES.csv").open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(streams[0][0]))
        writer.writeheader()
        for rows in streams:
            writer.writerows(rows)
    data = dict(run=out.name, source=subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip(),
                detector_sha256=sha(Path("src/detector.py")), model_sha256=sha(path), clips=receipt["clips"],
                torch_dtype=dtype, duration=duration, streams=summary, utilization=usage)
    (out / "VIDEO_BENCHMARK.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    print(summary)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
