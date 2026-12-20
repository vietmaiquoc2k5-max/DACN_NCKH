# FireWatch Final Conservative Dataset Closure Report (Cohort B+)

**Date (UTC):** 2026-12-10
**Branch:** `optimization/firewatch-v2`
**Frozen Verified Source SHA:** `78c4c364eba9a70875361a6edc8ace8cd7fac28b`
**Dataset Scope Approved:** Option B+ Conservative Quarantine (`DATASET_QUARANTINE_ONLY_NO_TRAINING`)
**Training Authorized:** `FALSE` (`TRAINING_EXECUTED = FALSE`; `OFFICIAL_TRAINING_RUNS_STARTED = 0`)

---

## 1. Cohort B+ Summary & Quarantine Ledger

- **Cohort B+ Manifest:** [clean_dfire_manifest_option_b_plus.json](file:///d:/workspace/DACN_NCKH_opt_v2/handoff/week5/manifests/clean_dfire_manifest_option_b_plus.json) (`SHA-256 = 75af6e54f05b7220da395fd715276f5d737377bb8e70104fe4e1b22c75989770`). Active historical `clean_dfire_manifest.json` (`8ff32812...`) and physical files remain untouched.
- **Quarantine Ledger (Outside Git):** `D:\workspace\FIREWATCH_TRAINING_ARTIFACTS\quarantine\dfire_option_b_plus_quarantine_ledger.csv` (`3,841` rows: `3,815` `CROSS_SPLIT_SIMILARITY_RISK` + `26` `IMAGE_SHA256_MISMATCH`).
- **Exact Counts & Distribution ([DFIRE_OPTION_B_PLUS_IMPACT_REPORT.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_OPTION_B_PLUS_IMPACT_REPORT.json)):**
  - **Train:** `9,325` images (`5,780` SMOKE bboxes, `7,965` FIRE bboxes, `3,811` negative images [`40.87%`]; `AoF=1,578`, `PublicDataset=668`, `WEB=7,079`).
  - **Validation:** `1,790` images (`1,216` SMOKE bboxes, `1,715` FIRE bboxes, `627` negative images [`35.03%`]; `AoF=177`, `PublicDataset=150`, `WEB=1,463`).
  - **Reserved Test:** `4,306` images (100% immutable).
  - **Working-Copy Storage:** `1.163 GiB` exact physical footprint (`shutil.copy2`, no symlinks/hardlinks).

---

## 2. Official Preflight & Dry-Run Results on Cohort B+

Executed `scripts/train_dfire_official.py --config configs/training/dfire_baseline.yaml --dry-run` in `D:\workspace\FIREWATCH_TRAINING_VENV` on frozen `78c4c364eba9a70875361a6edc8ace8cd7fac28b` (exit code `0`, [TRAINING_READINESS_RECEIPT.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/TRAINING_READINESS_RECEIPT.json)):

- **Physical Dataset Integrity:** `PASS` (`11,115` rows checked: `9,325` Train + `1,790` Val; `0` image hash mismatches, `0` label hash mismatches, `0` decode failures).
- **Near-Duplicate Screening (LSH dHash <= 2):** `PASS` (`15,421` images hashed across Train/Val/Test, `0` decode failures, `0` remaining cross-split candidates).
- **Split, Source & Reserved Test Integrity:** `PASS` (`0` SHA/source/scene/intra-split overlaps; `4,306/4,306` Reserved Test verified).
- **Environment, CUDA & Parents:** `PASS` (`pip check` exit `0`, `env_lock_status=LOCKED_MATCH`, CUDA `True` RTX 3060 Laptop GPU, `yolov8n.pt` `f59b3d83...` & `yolo11n.pt` `0ebbc80d...` verified).
- **Dry-Run Matrix:** `6` planned runs (`yolov8n` & `yolo11n` × seeds `42, 123, 456`); `training_executed=False`, `official_training_runs_started=0`.
- **`best.pt` Integrity:** `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` (unchanged).
- **Training Readiness:** **`READY_AWAITING_APPROVAL`** (awaiting signed human approval JSON from `configs/training/dfire_approval_template.json`).
- **Scientific Gate:** Remains `BLOCKED` (`phase_3_eligible=false`, `OP=PROVISIONAL`, `MT5=PARTIAL`, `Telegram=DEFERRED_BY_USER`).
