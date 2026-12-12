# FireWatch Week 6 · V6 CUDA ONNX Runtime GPU Audit (`week6_closure_v6_20261212T010847Z`)

**Status:**
- `ONNX Runtime CUDAExecutionProvider 1.20.2` (isolated install, strict `use_tf32="0"`, `disable_cpu_ep_fallback="1"`): **PASS (PARITY_VERIFIED, 0 CPU fallback)**
- `OpenVINO GPU`: **BLOCKED_ENVIRONMENT**
- `TensorRT FP16`: **BLOCKED_ENVIRONMENT**

## 1. Environment & Isolation Provenance

- **GPU Hardware:** `NVIDIA GeForce RTX 4050 Laptop GPU` (Driver `617.42`, VRAM `6141 MiB`, Compute Capability `8.9`)
- **Host `.venv` Preservation:** Untouched (`onnxruntime` remains `1.20.1` CPU-only in vendored `export_deps`).
- **PyTorch Runtime DLLs Linked Read-Only:** `torch 2.5.1+cu121`, CUDA `12.1`, cuDNN `9.1.0` (`90100`) at `D:\DACN_NCKH\.venv\Lib\site-packages\torch\lib` (added dynamically via `os.add_dll_directory` and `PATH` in probe process).
- **Isolated Wheel Provenance:**
  - Wheel: `onnxruntime_gpu-1.20.2-cp310-cp310-win_amd64.whl` (`279,696,089` bytes)
  - SHA-256 Verified Before Extraction: `75a7557292b2741e63fb73236ee84faa08075cead52d9a8d302a67036fc64f16`
  - Extracted Isolated Path (Outside Repo): `D:\FireWatch_Audit\week6_closure_v6_20261212T010847Z\scratch\ort_cuda_1202\onnxruntime\__init__.py`
  - Enumerated ORT Providers: `['TensorrtExecutionProvider', 'CUDAExecutionProvider', 'CPUExecutionProvider']`

## 2. Execution & Numerical Parity Results ([raw/ort_cuda_parity.json](raw/ort_cuda_parity.json))

Inputs: M0 `yolov8n_seed42/weights/best.pt` (`SHA-256 = f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`), 48 parity frames (`tensor SHA-256 = 7a83a3ab97eb22f1a94bad07eb636e64ba7aef980399ee677a0015b10898abb7`), `imgsz=640`, post-NMS `conf=0.35`, `iou=0.70`, `max_det=25`.

### Strict Provider Enforcement & TF32 Finding

- `session.add_session_config_entry("session.disable_cpu_ep_fallback", "1")` + `native.InferenceSession(...).initialize_session(["CUDAExecutionProvider"], ...)`.
- ORT Profiling (`executed_node_count = 522`) confirmed `executed_node_providers = ["CUDAExecutionProvider"]` (0 CPU nodes executed).
- **TF32 Precision Observation (RTX 4050 Ada SM 8.9):**
  - Default `use_tf32=1` (10-bit TensorCore mantissa): `42/42` matched detections vs PyTorch CPU FP32 (`coord_max_abs_diff = 1.974`, `score_max_abs_diff = 0.00297`), but generated 1 extra boundary detection (`43` vs `42`, `47/48` frames) near `conf=0.35`.
  - Strict FP32 (`use_tf32="0"`): **48/48 frames fully matched, 42/42 detections matched, zero false boundary flip!**

| Comparison (48 Frames, B=1 & B=4) | Matched Frames | Detections (Ref / Backend / Matched) | Min IoU | Max Conf Delta | Coord Max Diff | Score Max Diff | Strict FP32 Parity |
|---|---:|---:|---:|---:|---:|---:|---|
| ORT CUDA EP (`use_tf32="0"`, B=1) vs PyTorch CPU FP32 | `48 / 48` | `42 / 42 / 42` | `0.999997` | `1.73e-06` | `0.009583` | `8.523e-06` | **PASS** (`True`) |
| ORT CUDA EP (`use_tf32="0"`, B=4) vs PyTorch CPU FP32 | `48 / 48` | `42 / 42 / 42` | `0.999997` | `1.73e-06` | `0.009583` | `8.523e-06` | **PASS** (`True`) |
| PyTorch CUDA FP32 (default TF32) vs PyTorch CPU FP32 | `48 / 48` | `42 / 42 / 42` | `0.999137` | `0.000509` | `0.998230` | `0.002824` | Note: TF32 enabled in cuDNN |

## 3. ORT CUDA EP FP32 (`use_tf32="0"`) Throughput Measured on RTX 4050

| Mode | Batch / Streams | Repeats | Elapsed / Rep | Slowest Stream FPS | Total FPS | Latency p50 / p95 (ms) | Drops / Decode Errs |
|---|---|---:|---:|---:|---:|---:|---:|
| `model_only` (`SYNTHETIC_TENSOR`) | B=1, 1 stream | 2 | 6.0s | `95.948 – 98.782` | `95.948 – 98.782` | `9.39 – 9.77` / `15.16 – 15.23` | `0 / 0` |
| `model_only` (`SYNTHETIC_TENSOR`) | B=4, 4 streams | 2 | 6.0s | `68.298 – 69.468` | `273.192 – 277.872` | `13.52 – 13.69` / `19.52 – 20.23` | `0 / 0` |
| `file_end_to_end_async` (`LOCAL_AVI_FILE_PLAYBACK` + NMS) | B=4, 4 streams | 3 | 10.0s | **`20.795 – 25.483`** | `83.180 – 101.932` | `37.34 – 39.98` / `47.07 – 51.72` | `8 queued` / `0` |

## 4. Remaining Accelerator Backends

- **OpenVINO GPU:** `BLOCKED_ENVIRONMENT` — `ov.Core().available_devices = ['CPU']`.
- **TensorRT FP16:** `BLOCKED_ENVIRONMENT` — `tensorrt` module absent and `trtexec` / `nvinfer_10.dll` unavailable.
