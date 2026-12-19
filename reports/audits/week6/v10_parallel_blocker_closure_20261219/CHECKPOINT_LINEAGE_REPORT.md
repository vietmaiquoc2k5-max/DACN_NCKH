# Task F — Checkpoint & Replay Lineage Verification Report (V10.0)

- **Source Commit:** `a6d94e4850a2b7b98f7b62ae86b2fe81dfd2e102`
- **Trạng thái Task F:** `PARTIAL` (đã xác minh đầy đủ mã nguồn, SHA-256 checkpoint, cấu hình freeze backbone, tỷ lệ replay 20% và nguyên nhân mismatch lineage; chưa mở training lại vì `dfire_clean_v1` chưa được phê duyệt).

## 1. Đối chiếu Checkpoint & Pin SHA-256

| Checkpoint | Đường dẫn | Kiến trúc / Lớp | SHA-256 thực tế khớp pin | Trạng thái Training Lineage |
| --- | --- | --- | :---: | --- |
| **M0 (Baseline D-Fire)** | `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` | YOLOv8n (`0=smoke`, `1=fire`) | `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` (**MATCH**) | `NOT_VERIFIED` (thiếu binding từ split sạch đã duyệt + log run tới checkpoint) |
| **Strategy C (Freeze + Replay 20%)** | `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/checkpoints/strategy_c_best.pt` | YOLOv8n (`0=smoke`, `1=fire`) | `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df` (**MATCH**) | `NOT_VERIFIED` (thiếu binding chính thức sau khi tách `dfire_clean_v1`) |

## 2. Xác minh Cấu hình 3 Chiến lược Domain Adaptation (`src/domain_adaptation/train_da.py`, `eval_da.py`)

1. **Strategy 1 — Full Fine-tuning (`full`):** `freeze=None`, `data_yaml=data_vn.yaml`, `imgsz=640`, toàn bộ tham số trainable.
2. **Strategy 2 — Freeze Backbone (`freeze`):** `freeze=10` (đóng băng `model.0`..`model.9`, chỉ fine-tune neck & head; hàm `verify_freeze_layers` kiểm đếm `frozen_param_count` vs. `trainable_param_count`), `data_yaml=data_vn.yaml`.
3. **Strategy 3 — Freeze Backbone + Replay 20% D-Fire (`replay`):** `freeze=10`, `data_yaml=vn_replay_20.yaml`.
   - **Replay ratio đã xác minh trong `REPLAY_LINEAGE_RECEIPT.json`:** `463` ảnh D-Fire Train + `1.849` ảnh VN = `2.312` mẫu (`463 / 2312 = 20.026%`), `0` trùng pixel xuyên split trong manifest ứng viên (`9.037` Train / `1.793` Val / `2.153` Test).
   - **Training Guard (`require_training_permit`):** Đang bật fail-closed trong `train_da.py`, ngăn chạy huấn luyện khi chưa có giấy phép phê duyệt dataset/replay.
4. **Đánh giá MT4 (`eval_da.py`):** Tách rõ 2 tập Test độc lập (`data_vn.yaml` 630 ảnh, `data_dfire.yaml` 2.153 ảnh), ngưỡng `MT4_VN_TARGET_DELTA = +0.05`, `MT4_DFIRE_MAX_FORGETTING = -0.02`.

## 3. Mismatch & Kế hoạch khắc phục (Remediation Plan)

- **Mismatch 1 (Historical M0 Error Catalog):** Script lịch sử `run_week4_complete_validation.py` ghi `imgsz=416` trong khi provenance audit ghi `imgsz=640` (`13_CHECKPOINT_PROVENANCE.json`).
- **Mismatch 2 (Dataset Lineage):** Cả `M0` và `Strategy C` hiện được huấn luyện trước đợt làm sạch D-Fire (`95` ảnh làm tròn + `149` ảnh Geometry149 + chính sách `27` ảnh Test).
- **Remediation Plan (không train lại trước khi được phê duyệt):**
  1. Hoàn tất human review **Geometry149** và chốt chính sách **Test27**.
  2. Materialize dataset sạch `dfire_clean_v1` kèm SHA-256 manifest bất biến.
  3. Cấp training permit và chạy lại 3 chiến lược MT4 (3 seed) với full lineage binding (`dataset_manifest_sha256` → `train_run_id` → `checkpoint_sha256` → `eval_receipt`).
