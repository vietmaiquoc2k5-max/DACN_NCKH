# WEEK 6 BENCHMARK REPORT — `week6/technical-closure-20261208` (V3 CLOSURE)

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208`
- **Live V3 Run ID:** `week6_export_bench_20261210_144554` (`v3_bench_receipt.json`, `20` rows, `duration=4.0s`, `repeats=1`, `exit 0`)
- **Hardware & Environment:** `Windows-10-10.0.26300-SP0`, `Python 3.10.11`, `torch 2.5.1+cu121`, `NVIDIA GeForce RTX 4050 Laptop GPU`, `cv2 5.0.0`, `onnx 1.17.0`, `onnxruntime 1.20.1`, `openvino 2024.6.0`, `imgsz=640`.
- **Checkpoint (`M0`):** `runs\detect\runs\benchmarks\yolov8n_seed42\weights\best.pt` (`SHA-256: f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`).

---

## 1. Kết quả Benchmark Live V3 (`batch=1` tuần tự vs `batch=4` micro-batching)

| Mode / Input | Backend | Streams | Batch | Queue | Total FPS | Slowest Stream FPS | p50 / p95 Latency | Dropped | RSS / VRAM Peak | Đạt MT5? |
|---|---|---:|---:|---:|---:|---:|---|---:|---|---|
| `model_only` (`SYNTHETIC_TENSOR`) | PyTorch CUDA FP16 | `1` | `1` | `0` | `23.941` | `23.941` | `39.937 / 54.933 ms` | `0` | `2360.0 MiB` / `17.64 MiB` | `>= 15` (1 luồng) |
| **`model_only` (`SYNTHETIC_TENSOR`)** | **PyTorch CUDA FP16 `b4`** | **`4`** | **`4`** | **`4`** | **`92.646`** | **`23.162`** | `40.094 / 63.795 ms` | `0` | `2436.9 MiB` / `52.79 MiB` | **Model-only 4 luồng `>= 15`** |
| `file_end_to_end` (`LOCAL_AVI`) | PyTorch CUDA FP16 | `1` | `1` | `0` | `22.069` | `22.069` | `45.159 / 63.385 ms` | `0` | `2370.2 MiB` / `17.64 MiB` | `>= 15` (1 luồng) |
| `file_end_to_end` (`LOCAL_AVI`) | PyTorch CUDA FP16 | `2` | `1` | `0` | `22.134` | `11.067` | `45.530 / 58.435 ms` | `0` | `2376.3 MiB` / `17.64 MiB` | `< 15` (2 luồng) |
| `file_end_to_end` (`LOCAL_AVI`) | PyTorch CUDA FP16 | `4` | `1` | `0` | `16.967` | `4.242` | `54.848 / 75.414 ms` | `0` | `2388.0 MiB` / `17.64 MiB` | `< 15` (serial `b=1`) |
| **`file_end_to_end` (`LOCAL_AVI`, serial preprocess)** | **PyTorch CUDA FP16 `b4`** | **`4`** | **`4`** | **`4`** | **`32.889`** | **`8.222`** | `120.191 / 129.820 ms` | `0` | `2450.5 MiB` / `52.79 MiB` | **Tăng 1.94x vs `b=1`, vẫn `< 15` do decode/letterbox 1 luồng (~78ms/batch)** |
| `model_only` / `file_end_to_end` | PyTorch CPU FP32 | `1` | `1` | `0` | `7.431` / `6.193` | `7.431` / `6.193` | `132.37 / 154.02 ms` p50 | `0` | `2465.9 MiB` / `N/A` | Chỉ 1 luồng |
| `model_only` (`SYNTHETIC_TENSOR`) | ONNX Runtime CPU | `1` | `1` | `0` | `13.456` | `13.456` | `74.090 / 78.379 ms` | `0` | `2461.5 MiB` / `N/A` | Chỉ 1 luồng |
| `file_end_to_end` (`LOCAL_AVI`) | ONNX Runtime CPU | `1` / `2` / `4` | `1` | `0` | `11.22` / `10.78` / `8.73` | `11.22` / `5.39` / **`2.183`** | `89.90 / 111.64 ms` (4 cam) | `0` | `2472.7 MiB` / `N/A` | **4 cam `< 5`** |
| `model_only` / `file_end_to_end` | ONNX Runtime CPU `b4` | `4` | `4` | `4` | `12.806` / `9.671` | `3.201` / **`2.418`** | `403.05 / 496.25 ms` (E2E) | `0` | `2482.0 MiB` / `N/A` | **4 cam `< 5`** |
| `model_only` (`SYNTHETIC_TENSOR`) | OpenVINO CPU | `1` | `1` | `0` | `14.997` | `14.997` | `64.894 / 92.253 ms` | `0` | `2470.7 MiB` / `N/A` | Chỉ 1 luồng |
| `file_end_to_end` (`LOCAL_AVI`) | OpenVINO CPU | `1` / `2` / `4` | `1` | `0` | `12.11` / `11.85` / `10.89` | `12.11` / `5.93` / **`2.723`** | `90.30 / 123.38 ms` (4 cam) | `0` | `2484.2 MiB` / `N/A` | **4 cam `< 5`** |
| `model_only` / `file_end_to_end` | OpenVINO CPU `b4` (`THROUGHPUT`) | `4` | `4` | `4` | `11.498` / `8.820` | `2.875` / **`2.205`** | `454.24 / 518.84 ms` (E2E) | `0` | `2493.6 MiB` / `N/A` | **4 cam `< 5`** |

## 2. Đối chiếu Benchmark Đa Luồng Bất Đồng Bộ Trong Repo (`performance.jsonl`) & Kết luận Bottleneck
- Profile lịch sử đã commit (`runs\week6_finalization\week6_final_20261130_115218_331_81ba629b\performance.jsonl`) cho thấy khi tách **4 luồng thu thập/tiền xử lý song song** nuôi hàng đợi `batch=4`:
  - **`PyTorch_CUDA_FP16` (4 luồng AVI E2E đầy đủ ByteTrack + Temporal):** `61.085` & `60.567 FPS total`, **`worst_stream_fps = 15.271` & `15.142 FPS` (>= 15 FPS/luồng)**, `dropped = 0`, `backlog = 0`.
  - **`OpenVINO_CPU_FP32_B4` (4 luồng AVI E2E):** `16.922` & `18.054 FPS total`, `worst_stream_fps = 4.231` & `4.514 FPS` (tiệm cận nhưng vẫn `< 5 FPS/luồng` tại `640x640`).
- **Physical RTSP (`>= 4` cameras) & Soak `>= 2h`:** **`NOT_RUN`** (không có camera RTSP vật lý trong môi trường này; benchmark AVI không thay thế nghiệm thu RTSP). **Kết luận Benchmark: `PARTIAL`.**
