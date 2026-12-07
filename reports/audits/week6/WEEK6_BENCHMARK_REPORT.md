# FIREWATCH — BÁO CÁO BENCHMARK HIỆU NĂNG TÁI LẬP TUẦN 6 (WEEK6_BENCHMARK_REPORT)

- **Ngày thực thi:** 05/12/2026 (UTC+7)
- **RUN ID:** `week6_closure_20261205_ebf22804`
- **Source Commit:** `ebf228043e1b7049821c0fbbd5acc35f032df123` (nhánh `fix-4`)
- **Dữ liệu tổng hợp máy tính trực tiếp từ raw JSONL:** [p2_benchmark_summary.json](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark_summary.json)
- **Kết luận hạng mục Benchmark:** **`PARTIAL`** — Đã đo đạc đầy đủ và tái lập trên **4 tệp video cục bộ (AVI)** tách bạch giữa `model_only` và `file_end_to_end`. **PyTorch CUDA FP16 B4 đạt `17.32–18.20 FPS/luồng`** (> 15 FPS/luồng GPU trên file cục bộ); **ONNX Runtime CPU B4 (`3.54–3.55 FPS/luồng`)** và **OpenVINO CPU B4 (`4.01–4.27 FPS/luồng`)** đạt dưới ngưỡng 5 FPS/luồng ở cấu hình 8 threads / 1 stream; **RTSP đa luồng chưa chạy (`NOT_RUN / BLOCKED_ENVIRONMENT`)**.

---

## 1. THIẾT LẬP MÔI TRƯỜNG, PHẦN CỨNG & PROVENANCE

- **CPU:** AMD Ryzen 5 7535HS (`AMD64 Family 25 Model 68 Stepping 1`), 6 nhân vật lý / 12 luồng logic.
- **GPU:** NVIDIA GeForce RTX 4050 Laptop GPU, Driver `617.42`, VRAM `6,141 MiB`, Compute Capability `8.9`.
- **OS & Runtime:** Windows 10/11 build `26300`, Python `3.10.11`, PyTorch `2.5.1+cu121`, CUDA `12.1`, OpenCV `5.0.0`, Ultralytics `8.4.190`, vendored ONNX `1.17.0`, ONNX Runtime `1.20.1` (`CPUExecutionProvider`), OpenVINO `2024.6.0` (`CPU`).
- **Checkpoint M0:** `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` — SHA-256: `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`.
- **Exported Models (B4 FP32):**
  - `m0_fp32_b4.onnx` — SHA-256: `35ad5933449bbdb8f3b0d145f7e72fc51402b8e36f1be0772fe4d6c54bbc96ef`
  - `m0_fp32_b4.xml` — SHA-256: `00498db2044023786c867465952a85f0c30256b1feb1295554e8d01b3d63ef74`
  - `m0_fp32_b4.bin` — SHA-256: `1cf35cf36b6b858b9383427069cf9035178e6849bb7d346a7d963265953ae7f4`
- **4 Tệp đầu vào AVI (pin SHA-256, không bỏ frame tùy tiện, `dropped_frames = 0`, `skipped_frames = 0`):**
  1. `FireSmokeLabeler/videos/posVideo1.868.avi` (`e82b782e...`)
  2. `FireSmokeLabeler/videos/posVideo2.871.avi` (`051a9f95...`)
  3. `FireSmokeLabeler/videos/posVideo3.872.avi` (`0b0371fb...`)
  4. `FireSmokeLabeler/videos/posVideo4.873.avi` (`db50879d...`)
- **Giao thức đo thống nhất:** `imgsz = 640`, `conf = 0.35`, `iou_nms = 0.70`, `warmup = 12` vòng/luồng, `duration = 12s/lượt` (`model_only` native `3s`), `repeats = 2`, OpenCV/FFmpeg `1 thread/luồng`.

---

## 2. KẾT QUẢ BENCHMARK MODEL-ONLY (TÁCH BIỆT VỚI END-TO-END)

| Backend / Provider | Precision | Batch | Lượt | Tổng FPS | Mean (ms) | p50 (ms) | p95 (ms) | CPU Sys / Proc (%) | RAM Sys (%) / RSS (MiB) | GPU Util (%) / VRAM (MiB) | Exit |
| :--- | :---: | :---: | :---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: |
| **PyTorch CPU** (`torch_threads=4`) | FP32 | 1 | R1 | `7.331` | `136.32` | `128.25` | `176.30` | `71.4 / 357.7` | `80.7 / 483.0` | — | `0` |
| **PyTorch CPU** (`torch_threads=4`) | FP32 | 1 | R2 | `7.258` | `137.69` | `127.14` | `207.07` | `71.1 / 352.9` | `80.2 / 489.8` | — | `0` |
| **PyTorch CUDA** (`cuda:0`) | FP16 | 1 | R1 | `46.415` | `21.48` | `20.72` | `28.52` | `36.4 / 90.1` | `82.6 / 1159.9` | `24 / 1007` | `0` |
| **PyTorch CUDA** (`cuda:0`) | FP16 | 1 | R2 | `45.735` | `21.80` | `21.42` | `28.76` | `39.4 / 92.5` | `82.2 / 1167.6` | `17 / 1007` | `0` |
| **ONNX Runtime CPU** (`threads=8`) | FP32 | 4 | Prepacked 3s | `15.182` | `263.46` | `275.51` | `292.10` | `75.2 / 526.3` | `80.1 / 845.8` | — | `0` |
| **OpenVINO CPU** (`threads=8`) | FP32 | 4 | Prepacked 3s | `21.536` | `185.73` | `187.29` | `226.46` | `72.4 / 508.5` | `79.4 / 712.5` | — | `0` |
| **ONNX Runtime GPU** | — | 4 | — | — | — | — | — | — | — | — | **`3` (BLOCKED)** |
| **OpenVINO GPU** | — | 4 | — | — | — | — | — | — | — | — | **`3` (BLOCKED)** |

---

## 3. KẾT QUẢ BENCHMARK END-TO-END TRÊN FILE CỤC BỘ (DECODE + PREPROCESS + INFER + NMS + BYTETRACK + TEMPORAL)

| Backend / Cấu hình | Luồng | Lượt | Tổng FPS | FPS từng luồng | Luồng chậm nhất (FPS) | E2E p50 / p95 (ms) | Lock Wait / Batch Infer p50 (ms) | Queue / Drop | CPU Sys (%) / RSS (MiB) | GPU Util (%) / VRAM (MiB) | So với mốc MT5 (chỉ phạm vi file) |
| :--- | :---: | :---: | ---: | :--- | ---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **PyTorch CPU FP32 B1** (`4T`) | 1 | R1 | `7.532` | `7.532` | `7.532` | `127.92 / 166.18` | Wait `0.00` | `None / 0` | `67.7 / 525.4` | — | 1 luồng tham chiếu |
| **PyTorch CPU FP32 B1** (`4T`) | 1 | R2 | `7.034` | `7.034` | `7.034` | `130.65 / 231.47` | Wait `0.00` | `None / 0` | `67.6 / 525.2` | — | 1 luồng tham chiếu |
| **PyTorch CPU FP32 B1** (`4T`) | 4 | R1 | `7.321` | `1.843 / 1.818 / 1.799 / 1.861` | **`1.799`** | `538.51 / 680.19` | Wait `389.45` | `None / 0` | `91.0 / 640.9` | — | **FAIL** (< 5 FPS/luồng CPU) |
| **PyTorch CPU FP32 B1** (`4T`) | 4 | R2 | `8.234` | `2.028 / 2.070 / 2.049 / 2.088` | **`2.028`** | `486.83 / 559.33` | Wait `354.08` | `None / 0` | `89.1 / 648.6` | — | **FAIL** (< 5 FPS/luồng CPU) |
| **PyTorch CUDA FP16 B1** (Lock) | 1 | R1 | `30.969` | `30.969` | `30.969` | `32.06 / 45.14` | Wait `0.00` | `None / 0` | `32.3 / 1332.7` | `44 / 1011` | 1 luồng tham chiếu |
| **PyTorch CUDA FP16 B1** (Lock) | 1 | R2 | `29.830` | `29.830` | `29.830` | `33.40 / 45.32` | Wait `0.00` | `None / 0` | `36.5 / 1332.3` | `16 / 1022` | 1 luồng tham chiếu |
| **PyTorch CUDA FP16 B1** (Lock) | 4 | R1 | `38.597` | `9.636 / 9.621 / 9.661 / 9.679` | **`9.621`** | `103.06 / 120.24` | Wait `64.66` | `None / 0` | `34.3 / 1339.1` | `28 / 1037` | **FAIL ở B1 Lock** (< 15 FPS/luồng) |
| **PyTorch CUDA FP16 B1** (Lock) | 4 | R2 | `38.500` | `9.596 / 9.637 / 9.611 / 9.656` | **`9.596`** | `103.57 / 119.47` | Wait `64.21` | `None / 0` | `34.1 / 1340.4` | `25 / 1037` | **FAIL ở B1 Lock** (< 15 FPS/luồng) |
| **PyTorch CUDA FP16 B4** (Batched) | 4 | R1 | **`69.281`** | `17.320 × 4` | **`17.320`** | `44.30 / 55.68` | BatchInfer `21.29` | `B4 / 0` | `39.5 / 1183.2` | `39 / 1043` | **PASS (File cục bộ ≥ 15 FPS/luồng)** |
| **PyTorch CUDA FP16 B4** (Batched) | 4 | R2 | **`72.781`** | `18.195 × 4` | **`18.195`** | `41.59 / 54.01` | BatchInfer `19.85` | `B4 / 0` | `32.3 / 1184.0` | `31 / 1043` | **PASS (File cục bộ ≥ 15 FPS/luồng)** |
| **ONNX Runtime CPU FP32 B4** (`8T`) | 4 | R1 | `14.150` | `3.537 × 4` | **`3.537`** | `274.21 / 297.81` | BatchInfer `260.95` | `0 backlog / 0` | `69.6 / 848.7` | — | **FAIL** (< 5 FPS/luồng CPU) |
| **ONNX Runtime CPU FP32 B4** (`8T`) | 4 | R2 | `14.185` | `3.546 × 4` | **`3.546`** | `278.66 / 302.78` | BatchInfer `265.20` | `0 backlog / 0` | `69.0 / 848.9` | — | **FAIL** (< 5 FPS/luồng CPU) |
| **OpenVINO CPU FP32 B4** (`8T, 1S`) | 4 | R1 | `17.065` | `4.266 × 4` | **`4.266`** | `230.58 / 279.76` | BatchInfer `217.45` | `0 backlog / 0` | `57.2 / 715.8` | — | **FAIL ở B4 1-stream** (< 5 FPS/luồng) *(xem chú thích)* |
| **OpenVINO CPU FP32 B4** (`8T, 1S`) | 4 | R2 | `16.022` | `4.005 × 4` | **`4.005`** | `244.08 / 336.20` | BatchInfer `228.75` | `0 backlog / 0` | `64.6 / 715.8` | — | **FAIL ở B4 1-stream** (< 5 FPS/luồng) |

> **Phân tích kỹ thuật quan trọng:**
> 1. **So sánh B1 Shared-Lock vs B4 Batched trên GPU:** Với 4 luồng trên cùng GPU RTX 4050, cơ chế B1 shared-lock (`scripts/benchmark_week6_runtime.py`) bị chờ khóa `64.2–64.7 ms/frame` khiến mỗi luồng chỉ đạt `9.60–9.62 FPS`. Khi gom lô B4 (`scripts/benchmark_week6_recovery.py`), thời gian forward cả 4 ảnh cùng lúc chỉ là `19.85–21.29 ms`, đẩy mỗi luồng lên **`17.32–18.20 FPS/luồng`** (vượt mốc 15 FPS/luồng GPU trên file cục bộ).
> 2. **So sánh OpenVINO CPU B4 (1 stream) vs OpenVINO B1 (4 concurrent streams):** Ở cấu hình B4 đơn luồng (8T/1S) đo ngày 05/12/2026, OpenVINO CPU đạt `4.01–4.27 FPS/luồng`. Trong run lịch sử tối ưu đa luồng OpenVINO B1 (12 threads / 4 concurrent infer requests, [week6_final_20261130](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/performance_retry.jsonl)), cấu hình đó từng đạt `5.623–5.625 FPS/luồng` trên cùng 4 tệp AVI. Điều này chứng minh chế độ đa request (`NUM_STREAMS=4` + B1) là bắt buộc nếu muốn chạm ngưỡng ≥ 5 FPS/luồng trên CPU.
> 3. **Phạm vi RTSP (`NOT_RUN / BLOCKED_ENVIRONMENT`):** Toàn bộ số đo trên chỉ áp dụng cho **file video cục bộ (local AVI)**. Không dùng số liệu file cục bộ để tuyên bố đã đạt hiệu năng RTSP đa luồng. Hiện môi trường thiếu `mediamtx`, `ffmpeg` và chưa có 4 luồng RTSP hợp pháp (queue/drop mạng, reconnect và latency truyền dẫn chưa đo).

---

## 4. BẰNG CHỨNG RAW & LỆNH TÁI LẬP

- Raw PyTorch B1: [week6_benchmark_raw_logs.jsonl](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/pytorch_runtime/week6_benchmark_raw_logs.jsonl), [week6_benchmark_results.csv](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/pytorch_runtime/week6_benchmark_results.csv), [week6_hardware_profile.json](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/pytorch_runtime/week6_hardware_profile.json)
- Raw PyTorch CUDA B4: [week6_recovery_profile.jsonl](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/pytorch_cuda_b4/week6_recovery_profile.jsonl), [recovery_benchmark_receipt.json](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/pytorch_cuda_b4/recovery_benchmark_receipt.json)
- Raw Native Exported: [ort_cpu](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/ort_cpu/native_profile.jsonl), [openvino_cpu](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/openvino_cpu/native_profile.jsonl), [ort_gpu](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/ort_gpu/native_profile.jsonl), [openvino_gpu](../../../runs/week6_closure_20261205_ebf22804/p2_benchmark/openvino_gpu/native_profile.jsonl)

```powershell
# 1. Tái lập PyTorch CPU & CUDA B1 (tạo thư mục <RUN_DIR> mới trước khi chạy)
.\.venv\Scripts\python.exe -B scripts/benchmark_week6_runtime.py --output runs/<NEW_RUN>/pytorch_runtime --seconds 12 --repeats 2 --warmup 12 --devices cpu cuda:0 --streams 1 4 --torch-threads 4

# 2. Tái lập PyTorch CUDA FP16 B4
.\.venv\Scripts\python.exe -B scripts/benchmark_week6_recovery.py --smoke --devices cuda:0 --streams 4 --seconds 12 --repeats 2 --warmup 12 --output runs/<NEW_RUN>/pytorch_cuda_b4

# 3. Tái lập ONNX Runtime & OpenVINO CPU/GPU
$env:OPENVINO_TELEMETRY_OPTOUT="1"; $env:PYTHONPATH="."
foreach ($pair in @("ort_cpu","openvino_cpu","ort_gpu","openvino_gpu")) {
    $parts = $pair.Split("_")
    .\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_exported_runtime --backend $parts[0] --device $parts[1] --threads 8 --seconds 12 --model-seconds 3 --repeats 2 --warmup 12 --output "runs/<NEW_RUN>/$pair"
}
```
