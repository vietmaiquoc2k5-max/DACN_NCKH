# MT2 Detector & Baseline Evidence Audit (P1.1)

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Source Commit SHA:** `634563bfda03fab08ad61f78ff5e038177b9d67f`
- **Protocol Threshold (Proposal MT2):** `>= 4` detector architectures (YOLOv8n/s, YOLO11n/s, RT-DETR-R18 named in proposal), `3` seeds each with Mean ± SD, per-class metrics (`smoke`, `fire`), D-Fire test `mAP@0.5 >= 0.75`, plus Baselines B1 (color+motion) & B2 (MobileNetV3).
- **Status:** `PARTIAL / NOT_VERIFIED` (Do NOT train in this task; only existing receipts & weights audited)
- **Evidence Paths:**
  - `D:\DACN_NCKH\reports\audits\week6\final_closure_20261210_144000\mt2_run_provenance.csv`
  - `D:\DACN_NCKH\reports\audits\week6\next_blocker_execution_20261210_150030\mt2_architecture_completion_matrix.csv`
  - `D:\DACN_NCKH\reports\audits\week6\next_blocker_execution_20261210_150030\mt2_training_provenance_gaps.csv`
  - `D:\DACN_NCKH\reports\audits\week6\next_blocker_execution_20261210_150030\dfire_overlap_investigation.csv`
  - `D:\DACN_NCKH\deliverables\week6\mt2_standardized_eval_20261208.json`
  - `D:\DACN_NCKH\data_dfire.yaml` (SHA-256 `86cf24bac87b11f8250d33214fe19407d17ecd51e9663170ac269721ddcc6bb7`)

## 1. Architecture Inventory vs Seed Coverage (Distinct Architectures Counted Once)

| Architecture Family | Variant | Verified Weights (SHA-256) | Seeds Present | Historical D-Fire Test mAP50 | Per-Class (Smoke / Fire mAP50) | Model-Only Speed | Full Training Receipt / Lineage | Status |
|---|---|---|---|---|---|---|---|---|
| **YOLOv8** | `yolov8n` | **3/3** (`42`: `f3631798...`; `123`: `620061ff...`; `456`: `4b01af75...`) | `42, 123, 456` | **`0.76670 ± 0.00051`** (`0.76658`, `0.76725`, `0.76626`; mAP50-95 `0.43596 ± 0.00665`) | Smoke: `0.83009 ± 0.00500`; Fire: `0.70331 ± 0.00532` | GPU FP16 `29.4–32.9 FPS`; CPU FP32 `8.8–9.8 FPS` | Config SHA & `results.csv` present; **missing** training Git commit, dataset/split SHA, command, exit code | `PARTIAL` (weights present, provenance incomplete) |
| **YOLOv8** | `yolov8s` | **0/3** | None | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | Missing | `NOT_RUN` |
| **YOLO11** | `yolo11n` | **2/3** (`123`: `f3381f9b...`; `456`: `0b96d6fc...`; **missing `42`**) | `123, 456` | **`0.76856 ± 0.00038`** (`0.76883`, `0.76829`, 2 seeds only!) | Smoke: `0.84338`; Fire: `0.69374` | GPU FP16 `22.9–23.9 FPS`; CPU FP32 `8.5–8.7 FPS` | Missing `seed 42` + training commit/split SHA | `PARTIAL` |
| **YOLO11** | `yolo11s` | **0/3** | None | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | Missing | `NOT_RUN` |
| **RT-DETR** | `RT-DETR-R18` (proposal) / `rtdetr-l` (plan CSV) | **0/3** | None | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | Proposal vs `week6_experiment_plan` variant naming unresolved (`rtdetr-r18` vs `rtdetr-l`) | `NOT_RUN` |
| **B1** | HSV/YCbCr + Motion (`baselines/evaluate_b1.py`) | Rule-based (no weights) | `N/A` | Legacy static receipt (`F1=0.02314` on 2,153 D-Fire Test images, `use_motion=False` line 78) | `N/A` | `N/A` | Static image mode only; **no temporal video color+motion receipt** on approved common coverage | `PARTIAL` |
| **B2** | MobileNetV3-Small (`baselines/train_b2.py`) | **0/1** (`models/mobilenetv3_b2.pt` `NOT_FOUND`) | None | Frame classifier (`BCEWithLogitsLoss`, `224x224`) — cannot be assigned bbox detection mAP50 | Requires class Prec/Rec/F1 | `NOT_RUN` | Weight file `models/mobilenetv3_b2.pt` missing on disk | `NOT_VERIFIED` |

## 2. Dataset Split & Lineage Integrity Blocker (D-Fire)
- Physical counts verified on disk: `train = 17,221`, `val = 4,700`, `test = 2,153` image/label pairs (`0` decode failures).
- **Critical Split Overlap Detected (`dfire_overlap_investigation.csv`):** `train` vs `val` shares **`2,547` exact SHA-256 identical images** (`2,547` out of `4,700` Val images match Train verbatim!) plus `1,851` dHash ≤ 3 near-duplicates; `train` vs `test` has `0` exact SHA overlaps (`978` dHash ≤ 3 candidates); `val` vs `test` has `0` exact SHA overlaps (`750` dHash ≤ 3 candidates). No signed source/scene lineage binds all D-Fire images yet.

## 3. Authorized Reproduction Commands (Not Run Here — For Owner Approval)
1. Clarify RT-DETR target (`rtdetr-r18` vs `rtdetr-l`) and resolve D-Fire Train/Val lineage before citing Val or retraining.
2. Complete missing YOLO runs (`yolo11n` seed 42, `yolov8s` seeds 42/123/456, `yolo11s` seeds 42/123/456, `rtdetr-r18` seeds 42/123/456) logging exact Git SHA, `data_dfire.yaml` SHA, exit code, and checkpoints.
3. Train & evaluate B2: `D:\DACN_NCKH\.venv\Scripts\python.exe -B baselines/train_b2.py --dfire datasets/dfire --epochs 10 --batch 32 --seed 42 --output models/mobilenetv3_b2.pt` (report frame-level Precision/Recall/F1 separately from detection mAP).
4. Run B1 with temporal motion (`use_motion=True`) on approved sequential video split.
