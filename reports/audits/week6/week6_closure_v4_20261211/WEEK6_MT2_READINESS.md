# WEEK 6 MT2 READINESS AUDIT (`week6_closure_v4_20261211`)

- **Nguồn bằng chứng đã đọc trực tiếp:** `deliverables/week6/mt2_standardized_eval_20261208.json` (Run ID `week6_mt2_test_eval_20261208_r1`, git SHA `ec6656eb`), `scripts/week6/eval_mt2_standardized.py`.
- **Tập dữ liệu đánh giá:** `data_dfire.yaml` (`SHA-256: 86cf24bac87b11f8250d33214fe19407d17ecd51e9663170ac269721ddcc6bb7`), split `test` (`2,153` ảnh), class mapping `0=smoke`, `1=fire`, `imgsz=640`.
- **Trạng thái chung MT2:** **`PARTIAL`** *(Không train thêm trong V4 theo đúng quy định không train khi chưa được yêu cầu).*

---

## 1. Kiểm kê các kiến trúc Detector độc lập

| Kiến trúc | Số Seed đã đo | Checkpoints hợp lệ & SHA-256 | mAP@0.5 Mean ± SD | Smoke mAP50 | Fire mAP50 | mAP@0.5:0.95 Mean ± SD | Tốc độ Model-only GPU / CPU | Trạng thái |
|---|---:|---|---|---|---|---|---|---|
| **YOLOv8n** | **3 / 3** (`42, 123, 456`) | `seed42` (`f3631798...`), `seed123` (`620061ff...`), `seed456` (`...`) | **`0.76670 ± 0.00051`** (`>= 0.75`) | `0.83009` | `0.70331` | `0.43596 ± 0.00664` | ~`31.6–32.9 FPS` GPU / ~`9.8 FPS` CPU (`seed42`) | **VERIFIED** *(Đạt 1 kiến trúc)* |
| **YOLO11n** | **2 / 3** (`123, 456`) | `seed123` (`...`), `seed456` (`0b96d6fc...`); **thiếu `seed42`** | **`0.76856 ± 0.00038`** (`>= 0.75`, thiếu 1 seed) | `0.84338` | `0.69374` | `0.44310 ± 0.00194` | `22.9–23.9 FPS` GPU / `8.5–8.7 FPS` CPU | **PARTIAL** *(Thiếu `seed42`)* |
| **YOLOv8s** | **0 / 3** | Thiếu toàn bộ `seed 42, 123, 456` | — | — | — | — | — | **`NOT_RUN`** |
| **YOLO11s** | **0 / 3** | Thiếu toàn bộ `seed 42, 123, 456` | — | — | — | — | — | **`NOT_RUN`** |
| **RT-DETR-L** *(hoặc R18 theo đề cương)* | **0 / 3** | Thiếu toàn bộ `seed 42, 123, 456` | — | — | — | — | — | **`NOT_RUN`** |

- **Tổng số kiến trúc độc lập hiện có:** **`2 / 4`** (`yolov8n`, `yolo11n`; **chỉ 1 kiến trúc đủ 3 seed**). Tổng thiếu **`10` detector runs**.

## 2. Hiện trạng Baselines B1 & B2
- **Baseline B1 (`baseline_b1_hsv_ycbcr_static`):** Đã đo trên `2,153` ảnh `dfire/test` (`input_list_sha256: 4c13d5a0...`, CPU `29.115 FPS`, `34.347 ms`): `Precision=0.01244`, `Recall=0.1666`, `F1=0.02314`, **`false_positive_rate_on_negatives=0.97206`** (`974/1002` negative frames). Lưu ý: đánh giá trên ảnh tĩnh với **`use_motion=False`** — **chưa đánh giá bản B1 có trừ nền/chuyển động (`use_motion=True`) trên video**.
- **Baseline B2 (`baseline_b2_mobilenetv3_small`):** **`BLOCKED_MISSING_CHECKPOINT`** — thiếu `models/mobilenetv3_b2.pt`; ngoài ra B2 là `frame_level_multilabel_classification`, tuyệt đối không lấy classification metrics thay detection mAP.
