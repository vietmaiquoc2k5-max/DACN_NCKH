# WEEK 6 BENCHMARK REPORT — `week6/technical-closure-20261208`

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Audited Branch / HEAD:** `week6/technical-closure-20261208` @ `3c22e125d2786d1590feb8918c1c9d0e1740ff29`
- **Primary Receipt:** [week6_runtime_benchmark_receipt_20261208.json](../../../deliverables/week6/week6_runtime_benchmark_receipt_20261208.json) (`git_sha = 55941296...`, `M0 SHA = f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, `imgsz = 640`, `batch = 1`)
- **Hardware / Env pinned:** Windows 10, Python `3.10.11`, PyTorch `2.5.1+cu121`, `NVIDIA GeForce RTX 4050 Laptop GPU`, `onnxruntime 1.20.1` (CPU), `openvino 2024.6.0` (CPU).

---

## 1. Phân biệt phạm vi đo (`SYNTHETIC_TENSOR` vs `LOCAL_AVI` vs `PHYSICAL_RTSP`)

| Mode / Input Source | Backend | Streams | 1-Stream FPS | 4-Stream Slowest FPS | 4-Stream p50 / p95 Latency | Tài nguyên (CPU / RSS / VRAM) | Đạt KPI đề cương (`>=15 GPU`, `>=5 CPU`)? |
|---|---|---:|---:|---:|---|---|---|
| Model-only (`SYNTHETIC_TENSOR`) | PyTorch CUDA FP16 | `1` | `20.746 – 24.982` | — | `46.6–58.5 ms` | `~17.64 MiB` peak alloc, `1,648 MiB` RSS | Chỉ model-only 1 luồng |
| Model-only (`SYNTHETIC_TENSOR`) | ONNX CPU FP32 | `1` | `13.226 – 13.522` | — | — | CPU only | Chỉ model-only 1 luồng |
| Model-only (`SYNTHETIC_TENSOR`) | OpenVINO CPU FP32 | `1` | `16.943 – 17.469` | — | — | CPU only | Chỉ model-only 1 luồng |
| End-to-End File Replay (`4 AVI`, `batch=1`) | **CUDA FP16** | `4` | `18.568 – 18.874` | **`4.418 – 4.479`** | `53.56–54.38 / 68.75–71.01 ms` | RSS `1,676–1,716 MiB`, peak VRAM `17.64 MiB` | **FAIL (`< 15 FPS/luồng`)** |
| End-to-End File Replay (`4 AVI`, `batch=1`) | **ONNX CPU FP32** | `4` | `10.771 – 11.101` | **`2.662 – 2.798`** | `87.78–91.78 / 102.57–109.97 ms` | Sys CPU `66.7–83.1%` | **FAIL (`< 5 FPS/luồng`)** |
| End-to-End File Replay (`4 AVI`, `batch=1`) | **OpenVINO CPU FP32** | `4` | `12.564 – 14.276` | **`3.381 – 3.434`** | `69.89–72.93 / 89.99–95.54 ms` | Sys CPU `66.7–83.1%` | **FAIL (`< 5 FPS/luồng`)** |
| **Physical RTSP (>= 4 cameras) & Soak >= 2h** | All | `>= 4` | — | — | — | — | **`NOT_RUN`** *(V2.3 soak trên `main`/`optimization` dùng checkpoint khác `b9163379...` & synthetic loopback RTSP, có tăng RAM `2,855->2,912 MiB`)* |

---

## 2. Ghi chú kỹ thuật & Rủi ro diễn giải
1. Receipt `55941296` dùng **Local AVI playback** (`negsVideo1.858.avi`, `10.1072.avi`, `11.1073.avi`, `12.1074.avi`), mỗi lượt chỉ chạy ~`5s` (8 GPU / 3 CPU warmups). Queue depth là hằng số harness và `dropped_frames` chỉ đếm failed read sau rewind, **không phản ánh rớt gói mạng RTSP**.
2. Không có device-wide GPU utilization % trong `week6_runtime_benchmark_receipt_20261208.json`.
3. **Không được lấy** kết quả V2.3 synthetic RTSP (`23.022–23.963 FPS` dùng model `b9163379...` với batch=4 trên `main`/`optimization`) để kết luận `M0` đạt chuẩn RTSP. **Kết luận Benchmark trên `3c22e125`: `PARTIAL`.**
