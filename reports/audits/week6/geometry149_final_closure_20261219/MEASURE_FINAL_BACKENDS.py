"""Measure the tested backend snapshot with the locked four-stream protocol."""

import argparse
import json
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import cv2
import psutil
import torch

from scripts.week6 import verify_and_benchmark_v10_4_backends as locked


ROOT = locked.ROOT
SOURCE_COMMIT = 'c144fe52e77b1a5a15c632a528cab17dcc218738'
RECEIPT = ROOT / 'reports/audits/week6/v10_5_final_technical_closure_20261219/BACKEND_BINDINGS.json'


def utc():
    return datetime.now(timezone.utc).isoformat()


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8', newline='\n')


def hardware():
    frequency = psutil.cpu_freq()
    gpu = shutil.which('nvidia-smi')
    gpu_status = None
    if gpu:
        result = subprocess.run([gpu, '--query-gpu=name,driver_version,temperature.gpu,clocks.current.graphics,'
                                      'utilization.gpu,memory.used,power.draw', '--format=csv,noheader,nounits'],
                                capture_output=True, text=True, timeout=10, check=False)
        gpu_status = {'columns': ['name', 'driver', 'temp_c', 'graphics_mhz', 'load_pct', 'vram_mib', 'power_w'],
                      'exit': result.returncode, 'rows': result.stdout.strip().splitlines()}
    plan = subprocess.run(['powercfg', '/getactivescheme'], capture_output=True, text=True, timeout=10, check=False)
    return {'utc': utc(), 'system_cpu_percent': psutil.cpu_percent(interval=1.0),
            'reported_cpu_mhz': frequency.current if frequency else None, 'cpu_temperature_c': None,
            'available_ram_mib': psutil.virtual_memory().available / 1024**2, 'gpu': gpu_status,
            'windows_power_plan': plan.stdout.strip()}


def bind_artifact(path, expected, pins):
    digest = locked.compute_file_sha256(path)
    if digest != expected:
        raise ValueError(f'Pinned file mismatch: {path.name}')
    pins[path.name] = digest
    return path


def main(kind, artifacts, output):
    bindings = json.loads(RECEIPT.read_bytes())
    assert bindings['tested_source_commit'] == SOURCE_COMMIT
    checked = {}
    for name in ('src/detector_backends.py', 'scripts/week6/verify_and_benchmark_v10_4_backends.py'):
        pinned = subprocess.check_output(['git', 'cat-file', 'blob', f'{SOURCE_COMMIT}:{name}'], cwd=ROOT)
        current = (ROOT / name).read_bytes()
        assert current.replace(b'\r\n', b'\n') == pinned.replace(b'\r\n', b'\n'), name
        checked[name] = locked.compute_file_sha256(ROOT / name)
    actual_head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    checkpoint = ROOT / locked.LOCKED_CHECKPOINT_REL
    assert locked.compute_file_sha256(checkpoint) == locked.LOCKED_CHECKPOINT_SHA256
    media = {name: locked.compute_file_sha256(ROOT / name) for name in locked.BENCH_VIDEOS_REL}
    pins = bindings['artifact_sha256']
    used = {}
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    environment = {'platform': platform.platform(), 'python': platform.python_version(), 'torch': torch.__version__}
    knobs = {'repeats': 3, 'duration_sec': 60.0, 'warmup_batches': 25}

    if kind == 'cpu':
        import openvino

        assert not torch.cuda.is_available(), 'CPU process must run with CUDA disabled'
        environment['openvino'] = openvino.__version__
        model = bind_artifact(artifacts / 'm0_fp32_b4_seed42.xml', pins['ov_b4_xml_sha256'], used)
        bind_artifact(model.with_suffix('.bin'), pins['ov_b4_bin_sha256'], used)
        factory = lambda: locked.OpenVINOSharedBatchBackend(
            model, max_batch=4, imgsz=640, num_threads=12, num_streams=4,
            performance_hint='THROUGHPUT', fast_letterbox=True,
        )
        knobs.update(label='openvino_cpu_fp32_shared_b4', target_fps_per_stream=5.0,
                     max_batch_wait_ms=25.0, num_workers=4, inflight_per_cam=5)
    else:
        import tensorrt

        environment.update(tensorrt=tensorrt.__version__, gpu=torch.cuda.get_device_name(0),
                           compute_capability=list(torch.cuda.get_device_capability(0)))
        precision = 'fp32' if kind == 'fp32' else 'fp16_strongly_typed'
        engine = bind_artifact(artifacts / f'm0_{precision}_b4_seed42.engine', pins[f'trt_{kind}_b4_sha256'], used)
        metadata = engine.with_suffix('.engine.meta.json')
        used[metadata.name] = locked.compute_file_sha256(metadata)
        factory = lambda: locked.TensorRTNativeBatchBackend(
            engine, metadata, expected_checkpoint_sha256=locked.LOCKED_CHECKPOINT_SHA256,
            require_checkpoint_binding=True, fast_letterbox=True,
        )
        knobs.update(label=f'tensorrt_gpu_{precision}_native_b4', target_fps_per_stream=15.0,
                     max_batch_wait_ms=3.0, num_workers=1, inflight_per_cam=2)

    output.mkdir(parents=True, exist_ok=True)
    provenance = {'source_commit': SOURCE_COMMIT, 'checkout_head': actual_head, 'source_sha256': checked,
                  'checkpoint': bindings['checkpoint'], 'artifact_sha256': used, 'video_sha256': media,
                  'environment': environment, 'protocol': knobs, 'preflight': hardware(),
                  'scope': 'LOCAL_AVI_DETECTOR_AND_SCHEDULER_TECHNICAL_ONLY'}
    save(output / f'{kind}_PREFLIGHT.json', provenance)
    print(f'Benchmark {kind} starting at {utc()} with {knobs}', flush=True)
    rows = locked._benchmark_4stream_scheduler(factory, **knobs)
    assert len(rows) == 3 and all(row['duration_sec'] >= 60.0 for row in rows)
    for name, digest in media.items():
        assert locked.compute_file_sha256(ROOT / name) == digest
    for name, digest in used.items():
        assert locked.compute_file_sha256(artifacts / name) == digest
    save(output / f'{kind}_BENCHMARK.json', {**provenance, 'rows': rows, 'postflight': hardware()})
    print(f'Completed {kind} at {utc()}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=('cpu', 'fp32', 'fp16'))
    parser.add_argument('--artifacts', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    main(args.kind, args.artifacts.resolve(), args.output.resolve())
