"""Bounded stage timing on the locked backend benchmark media."""

import json
import statistics
import time
from pathlib import Path

import cv2
import numpy as np
import psutil
import torch

from scripts.week6 import verify_and_benchmark_v10_4_backends as locked


def main():
    output = Path(__file__).resolve().parent / 'raw'
    benchmark = json.loads((output / 'cpu_BENCHMARK.json').read_bytes())
    if all(row['meets_target'] for row in benchmark['rows']):
        return
    assert not torch.cuda.is_available()
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    artifacts = Path('D:/FireWatch_Audit/v10_4_engines')
    for name, digest in benchmark['artifact_sha256'].items():
        assert locked.compute_file_sha256(artifacts / name) == digest
    for name, digest in benchmark['video_sha256'].items():
        assert locked.compute_file_sha256(locked.ROOT / name) == digest
    backend = locked.OpenVINOSharedBatchBackend(artifacts / 'm0_fp32_b4_seed42.xml', max_batch=4, imgsz=640,
                                              num_threads=12, num_streams=4, performance_hint='THROUGHPUT',
                                              fast_letterbox=True)
    captures = [cv2.VideoCapture(str(locked.ROOT / path), cv2.CAP_FFMPEG) for path in locked.BENCH_VIDEOS_REL]
    samples = []
    process = psutil.Process()
    try:
        assert all(cap.isOpened() for cap in captures)
        for iteration in range(10):
            t0 = time.perf_counter()
            frames = [cap.read() for cap in captures]
            assert all(ok for ok, frame in frames)
            t1 = time.perf_counter()
            prepared = [locked.letterbox_bgr(frame, target_size=640, fast_blob=True) for _, frame in frames]
            tensor = np.stack([entry[0] for entry in prepared])
            t2 = time.perf_counter()
            raw = backend.infer_raw_tensor(tensor)
            t3 = time.perf_counter()
            for detection, (_, metadata) in zip(raw, prepared):
                locked.decode_and_nms_single(detection, metadata, conf_thresh=0.35, iou_thresh=0.70)
            t4 = time.perf_counter()
            if iteration == 1:
                psutil.cpu_percent(interval=None)
                process.cpu_percent(interval=None)
            if iteration >= 2:
                samples.append(dict(zip(('decode_ms', 'letterbox_and_stack_ms', 'openvino_raw_ms', 'nms_ms'),
                                        ((end - start) * 1000 for start, end in zip((t0, t1, t2, t3), (t1, t2, t3, t4))))))
        note = {'scope': 'Serial diagnostic, 2 warm-up and 8 timed B4 samples; excludes asynchronous queue wait.',
                'rows': samples, 'median_ms': {key: statistics.median(row[key] for row in samples) for key in samples[0]},
                'system_cpu_pct': psutil.cpu_percent(interval=None),
                'process_cpu_normalized_pct': process.cpu_percent(interval=None) / psutil.cpu_count()}
        (output / 'CPU_STAGE_PROFILE.json').write_text(json.dumps(note, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(note['median_ms'], indent=2))
    finally:
        for cap in captures:
            cap.release()
        backend.close()


if __name__ == '__main__':
    main()
