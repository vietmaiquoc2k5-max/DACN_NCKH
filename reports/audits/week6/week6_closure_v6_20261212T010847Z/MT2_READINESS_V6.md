# FireWatch Week 6 · V6 MT2 Readiness Audit (Read-Only) (`week6_closure_v6_20261212T010847Z`)

**Status:** **PARTIAL** (No training executed; 5 historical checkpoints verified by SHA-256; 10 planned proposal runs + 4th independent detector family + MobileNetV3 B2 weights remain missing / blocked awaiting approval).

## 1. Read-Only Re-Verification Evidence ([raw/mt2_mt4_read_only_check.json](raw/mt2_mt4_read_only_check.json))

- **Standardized Receipt SHA-256:** `ef33a35f0ee15a0856bfbcb860fdacb4d6065c31696e1b436bffc03184a142fb` (`deliverables/week6/mt2_standardized_eval_20261208.json`)
- **D-Fire Counts Verified On Disk (`data_dfire.yaml`):** Train `17,221` / Val `4,700` / Test `2,153`
- **Historical Trained Checkpoints Verified On Disk:**
  1. `yolov8n_seed42`: `weights SHA-256 = f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` (`imgsz=640, epochs=50, batch=8`) — Historical Test `mAP50 = 0.76670 ± 0.00051` (3-seed YOLOv8n mean)
  2. `yolov8n_seed123`: `weights SHA-256 = 620061ff1be61e550bb19430873b007efa2c863e4003cb3781b7b11003ca68cb`
  3. `yolov8n_seed456`: `weights SHA-256 = 4b01af752a09f96404c07a147824a34a965820f0ebe202d4513042059ba18208`
  4. `yolo11n_seed123`: `weights SHA-256 = f3381f9b42a550f5238826d912913b633a2d7c5a78efbead1b42c69c5f468c49` — Historical Test `mAP50 = 0.76856 ± 0.00038` (2-seed YOLO11n mean)
  5. `yolo11n_seed456`: `weights SHA-256 = 0b96d6fc7aaad682644c72a09b57b8f83bbc7cca274d54559487241f24e2413a`
- **CLI Readiness (`scripts/train_benchmarks.py --dry-run`):** Verified exit `0` writing dry-run summary to external scratch path (`yolo11n`, `seed=42`, `data_dfire.yaml`, `{0: 'smoke', 1: 'fire'}`) without training.

## 2. Architecture & Baseline Coverage Gaps

| Architecture / Baseline | Historical Seeds | Missing / Planned Seeds | Blocker |
|---|---|---|---|
| YOLOv8 (`yolov8n`) | `42, 123, 456` | None (historical provenance caveat: source/dataset content SHA unverified) | Training-time lineage open |
| YOLOv8 (`yolov8s`) | None | `42, 123, 456` (`NOT_RUN`) | Awaiting ML lead approval & compute |
| YOLO11 (`yolo11n`) | `123, 456` | `42` (`NOT_RUN`) | Missing seed 42 |
| YOLO11 (`yolo11s`) | None | `42, 123, 456` (`NOT_RUN`) | Awaiting ML lead approval & compute |
| RT-DETR (`rtdetr-l`) | None | `42, 123, 456` (`NOT_RUN`) | 3rd family only; all 3 seeds missing |
| 4th Independent Family | None | `3 seeds` (`NOT_RUN`) | Proposal requires `>= 4` distinct architectures (`yolov8n/s` & `yolo11n/s` are variants within 2 YOLO families) |
| B1 (HSV/YCbCr + MOG2 Motion) | Static image eval only | Labeled video motion eval (`NOT_RUN`) | Motion path (`use_motion=True`) lacks GT-verified video sequence metrics |
| B2 (MobileNetV3-Small) | `models/mobilenetv3_b2.pt` **Absent** (`False`) | Trained checkpoint + Val/Test multilabel metrics | Missing trained weights; must never evaluate unapproved random head |
