# WEEK 6 GPU/CPU BENCHMARK & OPTIMIZATION FINAL (`week6_closure_v4_20261211`)

- **Run ID:** `week6_export_bench_v4_20261211` (`duration=5.0s`, `repeats=2`, `imgsz=640`, `46` dòng đo thực tế)
- **Raw Receipt:** `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_bench_receipt.json` (`exit 0`)
- **Hardware / Env:** `NVIDIA GeForce RTX 4050 Laptop GPU`, `Windows-10-10.0.26300-SP0`, `Python 3.10.11`, `torch 2.5.1+cu121`, `cv2 5.0.0`, `onnxruntime 1.20.1`, `openvino 2024.6.0`
- **Checkpoint `M0`:** `runs\detect\runs\benchmarks\yolov8n_seed42\weights\best.pt` (`f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **4 Video Input SHA-256 (`LOCAL_AVI_FILE_PLAYBACK`):** `negsVideo1.858.avi` (`54594879...`), `negsVideo10.1072.avi` (`1c3481d3...`), `negsVideo11.1073.avi` (`1fe5f45e...`), `negsVideo12.1074.avi` (`a28dd64f...`). **Phạm vi: KHÔNG phải RTSP vật lý.**

---

## 1. Tối ưu Before vs After (Cùng nguồn video, `imgsz=640`, `duration=5.0s`, `dropped_frames=0`)

- **Tối ưu đã thực hiện trong `scripts/week6/run_export_parity_and_bench.py` (`_bench_batched_async`):**
  1. Tách `4` luồng decode + `LetterBox` chạy song song mỗi stream, đẩy qua hàng đợi giới hạn **`queue.Queue(maxsize=2)` / luồng** (`queue_depth=8`, backpressure chống tràn RAM và **0 frame drop**).
  2. Cấp phát sẵn pinned host tensor `torch.empty((4, 3, 640, 640), pin_memory=True)` tái sử dụng và chuyển CUDA bất đồng bộ `non_blocking=True` (zero host allocation mới mỗi batch).

| Backend / Pipeline | Cấu hình (`streams`, `batch`, `queue`) | Repeat 1 / 2 Total FPS | Slowest Stream FPS | Batch p50 / p95 Latency (ms) | Dropped | Peak RSS / VRAM | Kết luận MT5 (`GPU >= 15`, `CPU >= 5`) |
|---|---|---|---|---|---:|---|---|
| **PyTorch CUDA FP16** (`model_only`) | `s=1, b=1, q=0` | `29.806` / `29.432` | `29.432–29.806` | `32.8 / 41.8` | `0` | `2363.7 MiB` / `17.64 MiB` | `>= 15` (1 luồng model-only) |
| **PyTorch CUDA FP16 `b4`** (`model_only`) | `s=4, b=4, q=4` | `106.804` / `108.476` | **`26.701–27.119`** | `35.5–36.6 / 44.5–45.0` | `0` | `2441.3 MiB` / `52.79 MiB` | `>= 15` (model-only 4 luồng) |
| **PyTorch CUDA FP16 `b1` (Before)** (`file_end_to_end`) | `s=4, b=1, q=0` | `18.819` / `17.740` | `4.435–4.705` | `49.9–54.0 / 67.2–71.7` | `0` | `2393.3 MiB` / `17.64 MiB` | `< 15` (tuần tự `b=1`) |
| **PyTorch CUDA FP16 `b4` Serial (Before)** (`file_end_to_end`) | `s=4, b=4, q=4` | `34.790` / `34.345` | `8.586–8.697` | `114.4–114.6 / 121.9–129.6` | `0` | `2464.4 MiB` / `52.79 MiB` | `< 15` (decode 1 luồng nghẽn ~78ms) |
| **PyTorch CUDA FP16 `b4` Async (After)** (`file_end_to_end_async`) | **`s=4, b=4, q=8`** | **`64.734` / `72.024`** | **`16.183–18.006`** | **`53.2–60.1 / 67.7–68.5`** | **`0`** | `2512.1 MiB` / `52.79 MiB` | **`>= 15 FPS/luồng` trên AVI E2E** *(tăng ~2.0x vs serial b4)* |
| **PyTorch CPU FP32** (`model_only` / `E2E s=1`) | `s=1, b=1, q=0` | `8.70–8.74` / `7.80–7.85` | `7.80–7.85` (E2E) | `126.9–127.9 / 132.9` | `0` | `2509.0 MiB` / `N/A` | Chỉ 1 luồng |
| **ONNX Runtime CPU FP32 `b1`** (`E2E s=1/2/4`) | `s=1 / 2 / 4, b=1` | `12.1–12.3` / `12.3–12.4` / `11.7–11.9` | `12.06` / `6.14` / **`2.925–2.969`** | `81.5–82.9 / 94.5` (s=4) | `0` | `2514.9 MiB` / `N/A` | 4 cam **`< 5 FPS/luồng`** |
| **ONNX Runtime CPU `b4` Serial -> Async** (`E2E s=4`) | `s=4, b=4, q=4 -> 8` | `11.40–11.50` -> **`12.87–12.95`** | `2.85–2.88` -> **`3.218–3.238`** | `345.8` -> `305.8–307.1` | `0` | `2542.4 MiB` / `N/A` | **4 cam `< 5 FPS/luồng`** (+13%, nghẽn compute CPU) |
| **OpenVINO CPU FP32 `b1`** (`E2E s=1/2/4`) | `s=1 / 2 / 4, b=1` | `9.44–10.87` / `9.15–10.56` / `10.18–11.17` | `9.44–10.87` / `4.58–5.28` / **`2.544–2.793`** | `87.6–94.5 / 160.4` (s=4) | `0` | `2523.5 MiB` / `N/A` | 4 cam **`< 5 FPS/luồng`** |
| **OpenVINO CPU `b4 THROUGHPUT` Serial -> Async** (`E2E s=4`) | `s=4, b=4, q=4 -> 8` | `10.74–11.09` -> `11.06–11.11` | `2.68–2.77` -> **`2.765–2.777`** | `351–374` -> `361.9–369.5` | `0` | `2551.6 MiB` / `N/A` | **4 cam `< 5 FPS/luồng`** (vs `4.231–4.514` ở `performance.jsonl`) |

## 2. Kết luận Benchmark
- **GPU `4` luồng `LOCAL_AVI` E2E (`pytorch_cuda_fp16_b4_async`):** Đạt **`16.183–18.006 FPS/luồng`** (`dropped=0`, CUDA `proc_cpu_pct ~700%`), vượt ngưỡng `>= 15 FPS/luồng` nhờ decode song song + `batch=4` + pinned transfer.
- **CPU `4` luồng `LOCAL_AVI` E2E (`imgsz=640`):** Cao nhất **`3.238 FPS/luồng`** (ORT async `b=4`), **KHÔNG ĐẠT mục tiêu `>= 5 FPS/luồng`** trên CPU máy hiện tại.
- **Physical RTSP `>= 4` camera & Soak `>= 2h`:** **`NOT_RUN`** (không có camera RTSP vật lý trong môi trường). **Tổng trạng thái Benchmark/MT5: `PARTIAL`.**
