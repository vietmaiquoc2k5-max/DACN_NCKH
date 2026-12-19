"""Check pinned local exports on synthetic frames, with no provider fallback."""
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

from scripts.week6.run_export_parity_and_bench import _compare_outputs, _letterbox

import numpy as np
import onnx
import onnxruntime as ort
import openvino as ov
import torch
from ultralytics import YOLO

output = Path(sys.argv[1])
root = Path.cwd()
exports = Path(os.environ["TEMP"]) / "firewatch-week6-v3-20261216-ov-baseline"
evidence = root / "reports/audits/week6/final_blocker_closure_v3_20261216T155930Z/EXPORT_MANIFEST.json"
pins = json.loads(evidence.read_text(encoding="utf-8"))["runs"]["week6-v3-20261216-ov-baseline"]
checkpoint = root / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
def verify(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"Evidence hash mismatch: {path.name}")
    return actual

ckpt_sha = verify(checkpoint, pins["checkpoint_sha256"])
onnx_pin, ov_pin = (pins["artifacts"][name] for name in ("onnx_fp32_b1", "openvino_fp32_b1"))
onnx_path = exports / onnx_pin["path"]
xml_path = exports / ov_pin["xml_path"]
export_hashes = {
    "onnx": verify(onnx_path, onnx_pin["sha256"]),
    "xml": verify(xml_path, ov_pin["xml_sha256"]),
    "bin": verify(xml_path.with_suffix(".bin"), ov_pin["bin_sha256"]),
}
graph = onnx.load(onnx_path)
onnx.checker.check_model(graph)
assert [op.version for op in graph.opset_import if not op.domain] == [17]
torch.set_num_threads(4)
reference = YOLO(str(checkpoint))
assert reference.names == {0: "smoke", 1: "fire"}
model = reference.model.float().cpu().eval()
rng = np.random.default_rng(603)
frames = [np.zeros((360, 640, 3), dtype=np.uint8)]
frames.extend(rng.integers(0, 256, size=(480, 640, 3), dtype=np.uint8) for _ in range(5))
inputs = [_letterbox(frame) for frame in frames]
assert all(x.shape == (1, 3, 640, 640) and x.dtype == np.float32 for x in inputs)
opts = ort.SessionOptions()
opts.intra_op_num_threads = 4
session = ort.InferenceSession(str(onnx_path), sess_options=opts, providers=["CPUExecutionProvider"])
session.disable_fallback()
assert session.get_providers() == ["CPUExecutionProvider"]
assert session.get_inputs()[0].shape == [1, 3, 640, 640]
assert session.get_outputs()[0].shape == [1, 6, 8400]
core = ov.Core()
ir = core.read_model(xml_path)
assert list(ir.input().shape) == [1, 3, 640, 640]
ov_shapes = [list(port.shape) for port in ir.outputs]
ov_detection_index, = [i for i, shape in enumerate(ov_shapes) if shape == [1, 6, 8400]]
compiled = core.compile_model(ir, "CPU", {"INFERENCE_PRECISION_HINT": ov.Type.f32, "INFERENCE_NUM_THREADS": 4})
assert list(compiled.get_property("EXECUTION_DEVICES")) == ["CPU"]
def torch_raw(x):
    with torch.inference_mode():
        y = model(torch.from_numpy(x))
        return (y[0] if isinstance(y, (tuple, list)) else y).numpy()
def ort_raw(x):
    return session.run(None, {session.get_inputs()[0].name:x})[0]
def ov_raw(x):
    return compiled([x])[compiled.output(ov_detection_index)].copy()
refs = [torch_raw(x) for x in inputs]
results = {}
for name, run, devices in (("ONNX_Runtime", ort_raw, session.get_providers()),
                           ("OpenVINO", ov_raw, list(compiled.get_property("EXECUTION_DEVICES")))):
    preds = [run(x) for x in inputs]
    assert all(np.isfinite(x).all() for x in refs + preds)
    parity = _compare_outputs(refs, preds)
    times = []
    for _ in range(2):
        for x in inputs:
            start = time.perf_counter()
            run(x)
            times.append((time.perf_counter()-start)*1000)
    results[name] = {"provider":devices,"parity":parity,"model_only_fixture_ms":times,
                     "model_only_p50_ms":float(np.percentile(times,50)),"model_only_p95_ms":float(np.percentile(times,95))}
gpu = subprocess.run(["nvidia-smi","--query-gpu=name,driver_version,memory.total","--format=csv,noheader"],
                     capture_output=True, text=True, timeout=10)
receipt = {"scope":"six synthetic frames, no official experiment or deployment benchmark", "checkpoint_sha256":ckpt_sha,
           "architecture":"YOLOv8n per pinned protocol and model class inspection","class_map":reference.names,
           "input_shape":[1,3,640,640],"output_shape":[1,6,8400],"preprocessing":"repository letterbox BGR to RGB NCHW /255",
           "nms":{"confidence":0.35,"iou":0.70},"synthetic_inputs_sha256":hashlib.sha256(b"".join(x.tobytes() for x in inputs)).hexdigest(),
           "export_hashes":export_hashes,"python":platform.python_version(),"torch":torch.__version__,
           "torch_cuda_build":torch.version.cuda,"torch_cuda_available":torch.cuda.is_available(),
           "ort_version":ort.__version__,"ort_inventory":ort.get_available_providers(),"ov_version":ov.__version__,
           "ov_output_shapes":ov_shapes,"ov_detection_port":ov_detection_index,"ov_inventory":core.available_devices,"gpu_inventory":gpu.stdout.strip(),"gpu_probe_exit":gpu.returncode,
           "tensorrt_import_present":importlib.util.find_spec("tensorrt") is not None,"trtexec_present":bool(shutil.which("trtexec")),
           "results":results}
output.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
print(json.dumps(receipt,indent=2))
raise SystemExit(0 if all(row["parity"]["parity_pass_fp32"] for row in results.values()) else 1)
