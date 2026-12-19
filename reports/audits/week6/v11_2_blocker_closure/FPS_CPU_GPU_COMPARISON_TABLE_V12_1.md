# BẢNG TỔNG HỢP HIỆU NĂNG FPS CPU / GPU — FIREWATCH TUẦN 6 (V12.1)

- **Ngày tạo (UTC):** `2026-12-19T18:32:26.348521+00:00`
- **Nhánh / HEAD:** `week6/technical-closure-20261208` @ `e7c1996b11ccd1db0d028b1db7422f21d98be713`
- **Checkpoint khóa (M0):** `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (`SHA-256 = f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Phạm vi đo:** `LOCAL_AVI_DETECTOR_AND_SCHEDULER_TECHNICAL_ONLY` (4 luồng AVI đồng thời, 3 lượt × 60 giây sau 25 batch warm-up, 0 drops, 0 lỗi). Không đồng nhất với nghiệm thu hệ thống RTSP đầu-cuối MT5 Tuần 7.

| Backend | Thiết bị | Phiên bản đo | Mục tiêu (FPS/luồng) | Lượt 1 / 2 / 3 (luồng chậm nhất) | TB luồng chậm nhất | Tổng 4 luồng (FPS) | p50 / p95 max (ms) | Drops | RAM / VRAM max (MiB) | Kết quả |
|---|---|---|---:|---|---:|---:|---|---:|---|---|
| **OpenVINO CPU FP32 (Shared B4)** | CPU (`CUDA=-1`) | V12.1 Idle-Host (`4.8%` CPU nền) | ≥ 5.0 | `7.682 / 7.599 / 7.832` | **7.704** | 31.496 | `583.3 / 843.0` | 0 | `978.3 / 0.0` | **3/3 PASS** |
| **TensorRT GPU FP32 (Native B4)** | RTX 4050 Laptop | V11.1 (`709d6111`, bảo toàn) | ≥ 15.0 | `28.795 / 21.13 / 15.693` | **21.873** | 94.16 | `77.7 / 140.0` | 0 | `869.9 / 2805.0` | **3/3 PASS** |
| **TensorRT GPU FP16 STRONGLY_TYPED (Native B4)** | RTX 4050 Laptop | V12.1 Idle-Host (`18.5%` CPU nền) | ≥ 15.0 | `41.733 / 42.744 / 42.705` | **42.394** | 177.104 | `46.0 / 47.0` | 0 | `831.8 / 683.0` | **3/3 PASS** |

### Kiểm chứng Parity (Đã khóa)
- **ONNX Runtime CPU FP32:** `48/48` khung hình, `42/42` detection khớp (`min_matched_iou = 0.999997`, `VERIFIED`).
- **TensorRT GPU FP32 & FP16 STRONGLY_TYPED:** Native parity PASS (`IoU = 0.999998` FP32; `min_iou >= 0.98`, `0 unmatched` FP16; `120-batch` CUDA stream stress `0 stale`).
