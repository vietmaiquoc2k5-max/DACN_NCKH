# TASK E.2 — MT2 STANDARDIZED EVIDENCE, EXPORT PARITY & BENCHMARK MATRIX (`P0_20261208_234019`)

---

## 1. Dataset & Training Config Provenance Verified Directly

- **D-Fire YAML:** `data_dfire.yaml` (`SHA-256: 86cf24bac87b11f8250d33214fe19407d17ecd51e9663170ac269721ddcc6bb7`), classes `0: smoke`, `1: fire`.
- **D-Fire Image Counts on Disk (`D:\DACN_NCKH\datasets\dfire`):** `train = 17,221`, `val = 4,700`, `test = 2,153`.
- **Raw Training Config (`runs/detect/runs/benchmarks/*/args.yaml` & `results.csv`):** All 5 existing YOLO runs trained for `50` epochs at `imgsz=640`, `batch=8`, `data=data_dfire.yaml`.

---

## 2. Detector Architectures, Seeds & Standardized D-Fire `test` (`2,153` Images) Metrics

*Sources: `deliverables/week6/mt2_standardized_eval_20261208.json` (`run_id=week6_mt2_test_eval_20261208_r1`, `git_sha=ec6656eb4ef029188ae33c481a21aa94cbec41cd`, RTX 4050 Laptop GPU) + raw checkpoint files & `results.csv`.*

| Model / Baseline | Seed | Checkpoint SHA-256 (Verified on Disk) | Raw Epochs (`results.csv`) | Overall P | Overall R | mAP@0.5 | mAP@0.5:0.95 | Smoke mAP50 | Fire mAP50 | Status |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| `yolov8n` | `42` | `f3631798de1cbc57...` *(M0)* | `50` | `0.75468` | `0.69760` | `0.76658` | `0.42831` | `0.82485` | `0.70831` | **`VERIFIED` (`MEASURED`)** |
| `yolov8n` | `123` | `620061ff1be61e55...` | `50` | `0.77701` | `0.69814` | `0.76725` | `0.43924` | `0.83061` | `0.70390` | **`VERIFIED` (`MEASURED`)** |
| `yolov8n` | `456` | `4b01af752a09f964...` | `50` | `0.76621` | `0.68948` | `0.76626` | `0.44032` | `0.83481` | `0.69771` | **`VERIFIED` (`MEASURED`)** |
| **YOLOv8n Summary** | **3/3** | Mean ± SD | `50` | — | — | **`0.76670 ± 0.00051`** | **`0.43596 ± 0.00664`** | **`0.83009`** | **`0.70331`** | **`PASS` (`>= 0.75` D-Fire)** |
| `yolo11n` | `42` | *Missing* | — | — | — | — | — | — | — | **`NOT_RUN`** |
| `yolo11n` | `123` | `f3381f9b42a550f5...` | `50` | `0.76074` | `0.69586` | `0.76883` | `0.44447` | `0.84697` | `0.69069` | **`VERIFIED` (`MEASURED`)** |
| `yolo11n` | `456` | `0b96d6fc7aaad682...` | `50` | `0.75581` | `0.69803` | `0.76829` | `0.44173` | `0.83979` | `0.69679` | **`VERIFIED` (`MEASURED`)** |
| **YOLO11n Summary** | **2/3** | Mean ± SD (`seed=42` missing) | `50` | — | — | **`0.76856 ± 0.00038`** | **`0.44310 ± 0.00194`** | **`0.84338`** | **`0.69374`** | **`PARTIAL`** |
| `yolov8s` | `42,123,456` | *Missing (0/3 seeds)* | — | — | — | — | — | — | — | **`NOT_RUN` (3 runs)** |
| `yolo11s` | `42,123,456` | *Missing (0/3 seeds)* | — | — | — | — | — | — | — | **`NOT_RUN` (3 runs)** |
| `rtdetr-l` / `rtdetr-r18` | `42,123,456` | *Missing (0/3 seeds)* | — | — | — | — | — | — | — | **`NOT_RUN` (3 runs)** |
| **Baseline B1** (`HSV/YCbCr`) | N/A | `baselines/baseline_b1.py` | — | `0.01244` | `0.16660` | N/A (`F1=0.02314`) | N/A | `P=0.00779 / R=0.15484` | `P=0.02126 / R=0.17591` | **`VERIFIED` (`FPR_neg=974/1002=97.21%`, `29.115 FPS CPU`)** |
| **Baseline B2** (`MobileNetV3`) | N/A | *0 checkpoints found* (`baselines/train_b2.py` exists) | — | — | — | — | — | — | — | **`BLOCKED` (`BLOCKED_MISSING_CHECKPOINT`)** |

---

## 3. Export Parity & Multi-Stream Runtime Benchmark Receipts (`imgsz=640`, M0 `f3631798...`)

*Sources: `deliverables/week6/week6_export_parity_receipt_20261208.json` (`parity_input_tensor_sha256: 7a83a3ab97eb22f1...`) & `deliverables/week6/week6_runtime_benchmark_receipt_20261208.json` (`run_id=week6_closure_20261208_r1`, `git_sha=559412965dc98e6134c652fa1e514e6e21c15598`, Windows 10, Python 3.10.11, Torch 2.5.1+cu121, RTX 4050 Laptop, ONNX 1.17.0, ORT 1.20.1, OpenVINO 2024.6.0).*

| Backend | Artifact SHA-256 | Parity (`48` frames / `42` dets) | Benchmark Env & Scope | 1-Cam End-to-End FPS | 2-Cam Slowest FPS | 4-Cam Slowest FPS (`b=1`) | Verdict / Gate |
|---|---|---|---|---:|---:|---:|---|
| **PyTorch CUDA FP16** | `best.pt f3631798...` | Reference | RTX 4050 (`LOCAL_AVI_FILE_PLAYBACK`) | `18.568 / 18.874` | `8.339 / 9.598` | `4.479 / 4.418` | `>=15 FPS` 1-cam only (`b=1` sequential <15/stream at 4-cam; micro-batching V2.3 used unverified `b9163379...`) |
| **ONNX Runtime CPU FP32** | `7866f0f6ea2c5c91...` (`12.25 MB`, opset 17) | **`48/48`, `42/42` (`min_IoU=0.999997`)** | `CPUExecutionProvider` (`LOCAL_AVI_FILE_PLAYBACK`) | `11.10 / 10.77` | `5.80 / 5.59` | `2.80 / 2.66` | **`PARITY_VERIFIED`**; `>=5 FPS CPU` up to 2 streams (`imgsz=640`) |
| **OpenVINO CPU FP32** | `xml b8de997a... / bin dda61314...` | **`48/48`, `42/42` (`min_IoU=0.999997`)** | `available_devices=['CPU']` (`LOCAL_AVI_FILE_PLAYBACK`) | `14.28 / 12.56` | `6.447 / 6.938` | `3.381 / 3.434` | **`PARITY_VERIFIED`**; `>=5 FPS CPU` up to 2 streams (`imgsz=640`) |
| **ONNX Runtime CUDA EP** | — | — | `ort_providers=['AzureExecutionProvider','CPUExecutionProvider']` | — | — | — | **`BLOCKED_ENVIRONMENT` (`exit=3`)** |
| **OpenVINO GPU** | — | — | `available_devices=['CPU']` | — | — | — | **`BLOCKED_ENVIRONMENT` (`exit=3`)** |
| **TensorRT FP16** | — | — | `No module named 'tensorrt'`, `trtexec`/`nvcc` absent | — | — | — | **`BLOCKED_ENVIRONMENT` (`exit=3`)** |

*Provenance Note on V2.3 / `soak_7200.json`:** `PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json` (`23.80–24.00 FPS/stream` CUDA 4/9-cam `640 b=4`) & `soak_7200.json` (`7200.38s` RTX 3060 `416`) ran against demo `best.pt` (`SHA b9163379...`) whose training provenance is **`BLOCKED_PROVENANCE`** (`FINAL_DETECTION_VALIDATION_RECOVERY.md`), so they represent runtime engineering capacity only, not MT2/MT3 scientific validation.
