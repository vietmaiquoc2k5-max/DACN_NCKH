# Week 6 export and runtime reproduction

## Scope

The optional CPU export runtimes are pinned in `requirements-week6-export.txt`.
The validated historical export receipt is under
`runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/` and binds
the M0 checkpoint SHA, source-video hashes, ONNX/OpenVINO export hashes, input
and output shapes, FP32 dtype, class map, preprocessing and numerical parity.
The receipt reports 96 matched frames for each CPU backend. Treat that as
artifact evidence for the recorded run; it does not open the Scientific Gate.

## Install optional runtimes

Keep the main project environment intact. In an isolated Python 3.10 x64
environment that already has the project-approved PyTorch and Ultralytics
versions, install the optional packages from the verified local wheelhouse:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-index --find-links D:\FIREWATCH_WHEELHOUSE `
  -r requirements-week6-export.txt
```

The repository runtime currently has PyTorch CUDA, while its normal package
environment does not expose ONNX, ONNX Runtime or OpenVINO. The recorded
wheelhouse includes ONNX 1.17.0, ONNX Runtime 1.20.1 and OpenVINO 2024.6.0.
Do not install a GPU provider unless its CUDA/cuDNN compatibility is confirmed
for that host. A request for a missing native provider must remain BLOCKED;
do not allow runtime fallback during measurement.

## Export and parity rules

Choose a new, nonexistent output directory for every export run. The exporter
copies the source checkpoint into that run directory before exporting, so the
historical checkpoint and adjacent export files are not overwritten:

```powershell
$runId = 'week6_export_20261206_02'
.\.venv\Scripts\python.exe scripts/export_and_benchmark_models.py `
  --checkpoint runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt `
  --output-dir "runs/benchmarks/$runId"
```

Export success is not numerical parity. The generic exporter records parity as
`NOT_RUN` until a real comparator executes. Compare identical preprocessed
inputs, FP32 output tensors, decoded boxes/classes/confidences and fixed
postprocessing thresholds. Record the comparator source SHA, input-set SHA,
checkpoint SHA, export SHA, runtime/provider versions, tolerances and every
comparison result. Keep class mapping `0=SMOKE, 1=FIRE` and the selected
letterbox/color/layout/normalization parameters explicit.

The current `scripts/week6/benchmark_exported_runtime.py` is a pinned harness
for the archived M0 exports, not a general export-directory CLI. It refuses
native GPU fallback, verifies pinned artifact hashes and writes to a new output
directory:

```powershell
$runId = 'week6_runtime_20261206_02'
.\.venv\Scripts\python.exe scripts/week6/benchmark_exported_runtime.py `
  --backend ort --device cpu --output "runs/benchmarks/$runId/ort_cpu"
.\.venv\Scripts\python.exe scripts/week6/benchmark_exported_runtime.py `
  --backend openvino --device cpu --output "runs/benchmarks/$runId/openvino_cpu"
```

Save stdout, stderr, the exact command, process exit code and JSONL profile next
to each run. A blocked GPU provider is a valid blocked result, not a CPU
measurement.

## Limits

The historical parity receipt records ONNX opset 17, FP32 `[4,3,640,640]` input
and `[4,6,8400]` output, class mapping, preprocessing, confidence/NMS settings,
and raw-output/detection tolerances. The generic exporter does not yet implement
its own ONNX/OpenVINO numerical comparator; it must not label a newly exported
backend `VERIFIED_PARITY` until that comparator and its tests are integrated.
Backend runtime FPS does not establish camera alert-delivery latency or
scientific acceptance.
