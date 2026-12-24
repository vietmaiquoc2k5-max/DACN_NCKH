# Task 3 — Native Backend Verification & Parity Report (2026-12-24)

## 1. Backend Implementation Inventory on `audit/continuation-20261224`

| Backend | Module | Status | Fail-Closed / No Silent Fallback | Verification Evidence |
|---|---|---|---|---|
| **PyTorch GPU/CPU (`best.pt`)** | `src/detector.py` (`SharedFireSmokeDetector`, `GpuMicroBatchScheduler`) | `VERIFIED` | Rejects non-fire/smoke COCO models (`yolov8n.pt`); explicit `InferenceStatus` enum; bounded queue (`queue_capacity=9`, oldest-camera-first) | `test_dashboard_system.py`, `test_week6_detector_backends.py` (`PASS` in full regression) |
| **ONNX Runtime CPU (`CPUExecutionProvider`)** | `src/onnx_cpu_model.py` (`OnnxCpuModel`) + `src/detector.py` | `VERIFIED` (Code & Staging) | Explicit `CPUExecutionProvider`; verifies SHA-256 (`4b8db0e5...` for `firewatch-best-416.onnx`); fails closed on invalid file/provider | `DOCKER_ONNX_STAGING_RECEIPT.json` (`PASS_STAGING_SYNTHETIC_RTSP`), `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json` (`9.727–10.044 FPS` 4-RTSP) |
| **OpenVINO CPU Shared Batch** | `src/detector_backends.py` (`OpenVinoSharedBatchBackend`) | `VERIFIED` (Unit + Archived 4-AVI Parity) | Strict shape/camera-seq mapping, explicit lock lifetime, no silent fallback | `6bde974f:EVIDENCE.json` (`openvino_cpu_fp32_shared_b4` parity `true`, `7.599 FPS` slowest); main `.venv` lacks `openvino` runtime (1 test skipped cleanly) |
| **TensorRT Native FP32 / FP16** | `src/detector_backends.py` (`TensorRTNativeBatchBackend`) | `VERIFIED` (Unit + Archived 4-AVI Parity) | CUDA stream safety, checkpoint/engine SHA-256 & runtime compatibility check, no silent fallback | `6bde974f:EVIDENCE.json` (`tensorrt_fp32_static_b4`, `tensorrt_fp32_dynamic_b1_4`, `tensorrt_fp16_strongly_typed_b4` parity `true`; `15.693` / `41.733 FPS` on RTX 4050) |
| **Portable `YOLO11s` (`dfire_clean_v1`)** | `FireWatch_Training/runs/dfire_20261222_025042/weights/best.pt` | `PROVISIONAL` (`VERIFIED` smoke) | Class map verified `{0: 'smoke', 1: 'fire'}`; SHA-256 `e2f4c75d...`; CPU & GPU predict `exit 0` | Val `mAP@0.5=0.732` (`smoke=0.810`, `fire=0.655`); Test split untouched |

## 2. Gaps Noted Honestly

- Integrated OpenVINO and TensorRT full-pipeline 4-RTSP benchmarks remain `NOT_RUN` (archived OpenVINO/TensorRT numbers are local 4-AVI detector/scheduler scope and are NOT substituted for RTSP acceptance).
- ONNX CUDA with TF32 enabled fails numerical parity (archived `PRODUCTION_PARITY_REPORT.md`); production default keeps TF32 disabled for parity-sensitive FP32 checks.
