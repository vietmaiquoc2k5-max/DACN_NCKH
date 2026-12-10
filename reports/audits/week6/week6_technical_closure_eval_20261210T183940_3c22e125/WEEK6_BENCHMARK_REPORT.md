# WEEK 6 BENCHMARK REPORT — `week6/technical-closure-20261208` (V2)

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208`
- **Hardware & Software (Live Run V2 `week6_export_bench_20261210_120541`):** `Windows-10-10.0.26300-SP0`, `Python 3.10.11`, `torch 2.5.1+cu121`, `NVIDIA GeForce RTX 4050 Laptop GPU`, `cv2 5.0.0`, `imgsz=640`, `batch=1`.
- **Checkpoint (`M0`):** `runs\detect\runs\benchmarks\yolov8n_seed42\weights\best.pt` (`SHA-256: f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`).

---

## 1. Kết quả Benchmark Live V2 (`D:\FireWatch_Audit\week6_closure_v2_70a2e950\live_bench_receipt.json`, `duration=2.0s`, `repeats=1`)

| Mode / Input | Backend | Streams | Total FPS | Slowest Stream FPS | p50 / p95 Latency | Dropped | Sys / Proc CPU | RSS / VRAM Peak | Đạt MT5 (`>=15 GPU` / `>=5 CPU`)? |
|---|---|---:|---:|---:|---|---:|---|---|---|
| `model_only` (`SYNTHETIC_TENSOR`) | PyTorch CUDA FP16 | `1` | `17.772` | `17.772` | `51.863 / 93.247 ms` | `0` | `92.0% / 414.7%` | `1245.5 MiB` / `17.64 MiB` | Chỉ model-only 1 luồng |
| `file_end_to_end` (`LOCAL_AVI`) | PyTorch CUDA FP16 | `1` | `13.149` | `13.149` | `64.955 / 131.732 ms` | `0` | `92.1% / 419.8%` | `1256.7 MiB` / `17.64 MiB` | Dưới 15 (1 luồng) |
| `file_end_to_end` (`LOCAL_AVI`) | PyTorch CUDA FP16 | `2` | `7.579` | `3.789` | `125.578 / 227.563 ms` | `0` | `99.9% / 183.2%` | `1261.3 MiB` / `17.64 MiB` | **FAIL (`< 15`)** |
| **`file_end_to_end` (`LOCAL_AVI`)** | **PyTorch CUDA FP16** | **`4`** | `9.935` | **`2.484`** | `100.195 / 143.242 ms` | `0` | `99.9% / 241.7%` | `1275.1 MiB` / `17.64 MiB` | **FAIL (`< 15 FPS/luồng`)** |
| `model_only` (`SYNTHETIC_TENSOR`) | PyTorch CPU FP32 | `1` | `3.695` | `3.695` | `238.693 / 459.405 ms` | `0` | `98.0% / 360.4%` | `1260.0 MiB` / `N/A` | `< 5 FPS` |
| `file_end_to_end` (`LOCAL_AVI`) | PyTorch CPU FP32 | `1` | `5.180` | `5.180` | `194.583 / 219.489 ms` | `0` | `94.8% / 492.6%` | `1264.9 MiB` / `N/A` | Chỉ 1 luồng |

- **ONNX Runtime CPU / OpenVINO CPU:** **`BLOCKED_ENVIRONMENT`** trong `.venv` mặc định (`live_export_receipt.json`). Theo receipt lịch sử đã commit (`week6_runtime_benchmark_receipt_20261208.json`, `55941296`, mỗi lượt `5s`), 4-luồng AVI `slowest_stream_fps` là: CUDA FP16 **`4.418–4.479 FPS` (`< 15`)**, OpenVINO CPU **`3.381–3.434 FPS` (`< 5`)**, ONNX CPU **`2.662–2.798 FPS` (`< 5`)**.
- **Physical RTSP (`>= 4` cameras) & Soak `>= 2h`:** **`NOT_RUN`** (không có luồng RTSP vật lý thật trong môi trường này).
- **Bottleneck & Hướng tối ưu:** Vòng lặp suy luận batch=1 tuần tự đồng bộ (`torch.cuda.synchronize()` sau mỗi frame) khiến thông lượng 4 camera bị chia 4; để đạt `>= 15 FPS/luồng`, cần suy luận micro-batch / pipeline bất đồng bộ và kiểm chứng trực tiếp trên RTSP vật lý. **Kết luận Benchmark: `PARTIAL`.**
