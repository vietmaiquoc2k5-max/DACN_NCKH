# FireWatch D-Fire Training Readiness & Preflight Hardening V1.2 Report

**Date (UTC):** 2026-12-10
**Branch:** `optimization/firewatch-v2`
**Base Source SHA:** `e930c5100546293d1c0e7b7d5ff35bd2990710f0`
**Training Authorized:** `FALSE` (`--dry-run` / `--preflight-only` only; `TRAINING_EXECUTED = FALSE`; `OFFICIAL_TRAINING_RUNS_STARTED = 0`)

---

## 1. Executive Summary (V1.2 Final Closure)

- **26 JPEG Cases (Task 1):** Rendered 26 bbox preview images locally to `D:\workspace\FIREWATCH_TRAINING_ARTIFACTS\jpeg_26_review_previews\` and created [DFIRE_26_JPEG_REVIEW_QUEUE.csv](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_26_JPEG_REVIEW_QUEUE.csv) (`PENDING_HUMAN_REVIEW`, `pixel_equivalence_before_after=UNVERIFIABLE_NO_ORIGINAL_ARCHIVE`). `clean_dfire_manifest.json` (`8ff32812...`) remains untouched and `clean_dfire_manifest_v1_1_proposed.json` (`3399e3cc...`) awaits user decision.
- **Immutable Dataset & Working Copy Isolation (Task 2):** Implemented `prepare_isolated_training_working_copy` and `verify_working_copy_isolation` in [src/dfire_training_readiness.py](file:///d:/workspace/DACN_NCKH_opt_v2/src/dfire_training_readiness.py) (physical `shutil.copy2` copies only; rejects symlinks and hardlinks `st_nlink > 1`; `labels.cache` confined to working copy).
- **Near-Duplicate LSH Screening (Task 3):** Executed real 64-bit dHash + 4×16-bit LSH band screening across all `19,262` D-Fire images (`train`, `val`, `test`). Detected `23,587` cross-split candidate pairs (`dHash <= 2`, e.g., video/burst frames in D-Fire) and recorded them as `PENDING_HUMAN_REVIEW` in [DFIRE_NEAR_DUPLICATE_REVIEW_QUEUE.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_NEAR_DUPLICATE_REVIEW_QUEUE.json) without auto-marking `DISTINCT`.
- **Complete Approval Guard & Drift Detection (Task 4):** [scripts/train_dfire_official.py](file:///d:/workspace/DACN_NCKH_opt_v2/scripts/train_dfire_official.py) now binds all expected SHAs (`config_sha256`, `effective_config_sha256`, `manifest_sha256`, `reserved_test_manifest_sha256`, `parent_sha256`, `tested_source_sha`, `env_lock_sha256`, `artifacts_root`, `human_approval_ref`, `scope`) and `verify_pre_execution_drift` detects post-preflight mutations.
- **Environment Lock & Ultralytics 8.4.19 Args (Task 5):** Verified `33/33` hyperparameters & augmentations against `ultralytics.cfg.DEFAULT_CFG_DICT` (`0` unknown), `pip check` exit `0`, `env_lock_status=LOCKED_MATCH`, CUDA `available=True`.
- **Separated Statuses (Task 6):** `infrastructure_status=INFRASTRUCTURE_READY`, `trainer_execution_status=TRAINER_EXECUTION_NOT_VERIFIED`, `approval_status=AWAITING_USER_APPROVAL`, `training_readiness_status=BLOCKED_DATASET_HASH_MISMATCH`.

---

## 2. Verification & Regression Summary

| Check | Result | Raw Evidence |
| --- | --- | --- |
| **Targeted Readiness Tests (`FIREWATCH_TRAINING_VENV`)** | `69 passed in 6.18s` (exit `0`) | [v12_targeted_tests.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v12_targeted_tests.log) |
| **Broad Regression (`DACN_NCKH_week8_final\.venv`)** | `926 passed, 5 skipped, 4 deselected` (exit `0`) | [v12_broad_regression.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v12_broad_regression.log) |
| **Real V1.2 Preflight (`--dry-run`, `OFFICIAL` mode)** | `preflight_passed=False` (`BLOCKED_DATASET_HASH_MISMATCH`, exit `1`) | [TRAINING_READINESS_RECEIPT.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/TRAINING_READINESS_RECEIPT.json) |
| **`best.pt` Integrity** | `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` (unchanged) | Verified before & after |

---

## 3. Scientific Gate & Remaining Blockers

- **Scientific Gate:** `BLOCKED` (`phase_3_eligible=false`, `OP=PROVISIONAL`, `MT5=PARTIAL`, `Telegram=DEFERRED_BY_USER`).
- **Remaining Blockers:** (1) 26 `IMAGE_SHA256_MISMATCH` cases awaiting human review/manifest v1.1 approval; (2) 23,587 cross-split dHash near-duplicate candidates (`PENDING_HUMAN_REVIEW`); (3) Signed human approval JSON from `configs/training/dfire_approval_template.json`.
