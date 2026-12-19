# TASK 3 — TRAINING MATRIX READINESS & FREEZE MASK VERIFICATION

- **Audit Date (UTC):** 2026-12-19
- **Branch:** `week6/technical-closure-20261208`
- **Test File:** `tests/test_week6_training_matrix_and_freeze.py`
- **Test Evidence:** `raw/TASK3_TRAINING_MATRIX_FREEZE_TESTS.log` (`9 passed in 12.59s, exit code 0`)
- **Training Guard:** KHÔNG chạy training trên dataset chính thức (chờ hoàn tất `Geometry149` và cấp `training permit`).

---

## 1. Phân tách Rạch ròi Baselines vs Object Detectors (MT2)

| Nhóm | Tên | Tệp triển khai | Loại bài toán | Có tính vào chỉ tiêu ≥ 4 Detector? | Ghi chú xác minh |
|---|---|---|---|---|---|
| **Baseline B1** | Color (RGB/YCbCr/HSV) + MOG2 Motion | `baselines/baseline_b1.py` (`RuleBasedFireSmokeDetector`) | Traditional heuristic | **KHÔNG (Baseline)** | Đã xác minh bằng fixture tổng hợp: `use_motion=True` kích hoạt MOG2 + mặt nạ màu 3 không gian (RGB+YCbCr+HSV), phát hiện được vùng lửa chuyển động. |
| **Baseline B2** | MobileNetV3-Small | `baselines/baseline_b2_mobilenet.py` (`MobileNetV3FireClassifier`) | Frame-level multi-label classifier `(B, 2)` | **KHÔNG (Classifier, không phải Detector)** | Đầu ra là logits 2 lớp (`0: smoke, 1: fire`), không sinh bounding box. Đã khóa unit test cấm đưa vào `SUPPORTED_MODELS`. |
| **Detector 1** | `yolov8n` | `scripts/train_benchmarks.py` | Object Detector (CNN anchor-free) | **CÓ (1/4)** | Đã có 3/3 seeds `[42, 123, 456]`, D-Fire Test `mAP50 = 0.76670 ± 0.00051`. |
| **Detector 2** | `yolov8s` | `scripts/train_benchmarks.py` | Object Detector (CNN anchor-free, wider/deeper) | **CÓ (2/4)** | Chờ Geometry149 + permit (`0/3` seeds). |
| **Detector 3** | `yolo11n` | `scripts/train_benchmarks.py` | Object Detector (C3k2 + C2PSA attention) | **CÓ (3/4)** | Đã có 2/3 seeds `[123, 456]` (`mAP50 = 0.76856 ± 0.00038`), thiếu seed `42`. |
| **Detector 4** | `yolo11s` | `scripts/train_benchmarks.py` | Object Detector (C3k2 + C2PSA, small scale) | **CÓ (4/4)** | Chờ Geometry149 + permit (`0/3` seeds). |
| **Detector 5** | `rtdetr-l` | `scripts/train_benchmarks.py` (`RTDETR`) | Transformer Object Detector (`HGNetv2 + RTDETRDecoder`) | **CÓ (5/4)** | **Lưu ý đối chiếu đề cương:** Đề cương ghi `RT-DETR-R18`, nhưng Ultralytics tích hợp sẵn `rtdetr-l.yaml`/`rtdetr-l.pt` (không có YAML `rtdetr-r18` tích hợp). Cần ghi rõ trong báo cáo hoặc bổ sung config ResNet-18 nếu muốn khớp tên tuyệt đối. |

- **Official Random Seeds:** `[42, 123, 456]` (`scripts/train_benchmarks.py::DEFAULT_SEEDS`).

---

## 2. Xác minh Cấu trúc Backbone / Neck / Head & Freeze Mask (MT4)

Kiểm chứng trực tiếp trên định nghĩa YAML của Ultralytics (`8.4.190`) bằng `tests/test_week6_training_matrix_and_freeze.py` và `src/domain_adaptation/train_da.py::verify_freeze_layers`:

| Kiến trúc | Backbone Layers | Neck + Head Layers | Tổng Layers | Head Class | Tổng Params | `freeze=10` Params (%) | Exact Backbone Freeze Params (%) | `freeze=10` có khớp Backbone? |
|---|---:|---:|---:|---|---:|---:|---:|---|
| `yolov8n.yaml` | **10** (`0..9`) | 13 (`10..22`) | 23 | `Detect` | 3,157,200 | 1,272,656 (40.31%) | 1,272,656 (40.31%) | **ĐÚNG (`freeze=10`)** |
| `yolov8s.yaml` | **10** (`0..9`) | 13 (`10..22`) | 23 | `Detect` | 11,166,560 | 5,079,712 (45.49%) | 5,079,712 (45.49%) | **ĐÚNG (`freeze=10`)** |
| `yolo11n.yaml` | **11** (`0..10`) | 13 (`11..23`) | 24 | `Detect` | 2,624,080 | 1,115,744 (42.52%) | 1,365,472 (52.04%) | **SAI — THIẾU LAYER 10 (`C2PSA`)! Cần `freeze=11`** |
| `yolo11s.yaml` | **11** (`0..10`) | 13 (`11..23`) | 24 | `Detect` | 9,458,752 | 4,451,008 (47.06%) | 5,441,984 (57.53%) | **SAI — THIẾU LAYER 10 (`C2PSA`)! Cần `freeze=11`** |
| `rtdetr-l.yaml` | **10** (`0..9`) | 19 (`10..28`) | 29 | `RTDETRDecoder` | 32,970,476 | 13,553,376 (41.11%) | 13,553,376 (41.11%) | **ĐÚNG (`freeze=10`)** |

### Phát hiện Kỹ thuật Quan trọng
- **Không được mặc định `freeze=10` cho mọi kiến trúc:** Với `YOLOv8n/s` và `RT-DETR-L`, `freeze=10` đóng băng trọn vẹn backbone (`0..9`) và giữ toàn bộ neck + head trainable. Tuy nhiên với **`YOLO11n/s`**, backbone có **11 module (`0..10`)** vì chứa thêm khối attention `C2PSA` ở `model.10`; nếu truyền `freeze=10` thì `9.52%–10.48%` tham số backbone vẫn bị fine-tune. Khi chạy MT4 cho YOLO11, bắt buộc tính động `freeze = len(model.model.yaml["backbone"])` (`= 11`).
- Mọi kiểm chứng ở trên đều chạy trên kiến trúc khởi tạo không trọng số (independent fixture), **không đụng tới dataset chính thức hay chạy training**.
