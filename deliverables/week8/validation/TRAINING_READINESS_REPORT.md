# FireWatch D-Fire Training Readiness & Preflight Hardening V1.1 Report

**Date (UTC):** 2026-12-10  
**Branch:** `optimization/firewatch-v2`  
**Base Source SHA:** `48baf5239b94b93232b557953f1630639e09ee74`  
**Training Authorized:** `FALSE` (`--dry-run` / `--preflight-only` only; `TRAINING_EXECUTED = FALSE`; `OFFICIAL_TRAINING_RUNS_STARTED = 0`)

---

## 1. Executive Summary

V1.1 closes all technical, environment, provenance, and guard blockers identified in the V1.0 audit:
- **26 Image Hash Mismatches (Task 1):** Forensically audited in [DFIRE_26_MISMATCH_AUDIT.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_26_MISMATCH_AUDIT.json). All 26 `WEB*.jpg` files (`21` train, `5` val) have mtime `2026-12-10T07:59:31Z–07:59:45Z` matching `train/labels.cache` and `val/labels.cache` from the historical pilot run (`17ac01c2`, Ultralytics `verify_image_label` in-place JPEG restore), while all `label_sha256` and `bbox_count` values still match the locked manifest. Because no original Kaggle archive exists locally, `clean_dfire_manifest.json` (`8ff32812...`) is preserved untouched and a proposed revision [clean_dfire_manifest_v1_1_proposed.json](file:///d:/workspace/DACN_NCKH_opt_v2/handoff/week5/manifests/clean_dfire_manifest_v1_1_proposed.json) (`3399e3cc...`) awaits human decision. Fail-closed `preflight_passed` remains **`false`** (`BLOCKED_DATASET_HASH_MISMATCH`) until the user either restores original bytes or approves v1.1.
- **Reserved Test Membership (Task 4):** Anchored to `D:\workspace\datasets\DFire_official_raw\dfire_test.txt` (`4,306` filenames, SHA-256 `6164d7d26255c1ff55366d5d12e855dc7077e635df85210703f89799e60bf3b1`) via [dfire_reserved_test_manifest.json](file:///d:/workspace/DACN_NCKH_opt_v2/handoff/week5/manifests/dfire_reserved_test_manifest.json) (`9bf55836...`). Verified `4,306/4,306` exact filenames, image SHA-256, and label SHA-256 (`0` missing, `0` unexpected, `0` hash mismatches, `0` duplicates).
- **Isolated Training Environment (Task 6):** Created `D:\workspace\FIREWATCH_TRAINING_VENV` (`Python 3.11.9`, `torch 2.7.1+cu126`, `torchvision 0.22.1+cu126`, `ultralytics 8.4.19`, `numpy 1.26.4`, `pyreadline3 3.5.6`, `opencv-python 4.11.0.86`). `pip check` exited `0` (`No broken requirements found.`), CUDA verified (`NVIDIA GeForce RTX 3060 Laptop GPU`), synthetic forward-only `torch.no_grad()` check passed, and environment locked in [training_env_lock.txt](file:///d:/workspace/DACN_NCKH_opt_v2/configs/training/training_env_lock.txt) (`2b630827974553f29b0d338c0791893ecc58e15b8695557cecd35189746a58e5`).
- **Parent Checkpoints (Task 7):** Copied and hash-verified both official parents into persistent storage `D:\workspace\FIREWATCH_TRAINING_ARTIFACTS\parents\` (`yolov8n.pt` `f59b3d83...`, `yolo11n.pt` `0ebbc80d...`). `best.pt` (`b9163379...`) remains untouched.
- **Hardened Config, Guard, Resume, & Metric Selection (Tasks 2, 3, 5, 8, 9, 10, 11):** All protocol hyperparameters locked in [dfire_baseline.yaml](file:///d:/workspace/DACN_NCKH_opt_v2/configs/training/dfire_baseline.yaml), full provenance binding in [dfire_approval_template.json](file:///d:/workspace/DACN_NCKH_opt_v2/configs/training/dfire_approval_template.json), mutually exclusive CLI modes, `run_id` traversal guard, optimizer-state resume check, and protocol metric selection (`MT2 >= 0.75` -> `min_class_recall` -> `mAP50-95` -> `min_class_precision` -> `epoch` asc, `std=None` for single seed).

---

## 2. Verification & Regression Summary

| Check | Result | Raw Evidence |
| --- | --- | --- |
| **Targeted Readiness Tests (`FIREWATCH_TRAINING_VENV`)** | `58 passed in 3.16s` (exit `0`) | [v11_targeted_tests.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v11_targeted_tests.log) |
| **Broad Regression (`DACN_NCKH_week8_final\.venv`)** | `915 passed, 5 skipped, 4 deselected` (exit `0`) | [v11_broad_regression.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v11_broad_regression.log) |
| **Real V1.1 Preflight (`--dry-run`, `OFFICIAL` mode)** | `preflight_passed=False` (exit `1` due to 26 `IMAGE_SHA256_MISMATCH`) | [TRAINING_READINESS_RECEIPT.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/TRAINING_READINESS_RECEIPT.json) |
| **`pip check` (`FIREWATCH_TRAINING_VENV`)** | `No broken requirements found.` (exit `0`) | [training_env_lock.txt](file:///d:/workspace/DACN_NCKH_opt_v2/configs/training/training_env_lock.txt) |
| **`best.pt` Integrity** | `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` (unchanged) | Verified before & after |

---

## 3. Remaining Human Actions & Scientific Gate

1. **Resolve 26 `WEB*.jpg` Hash Mismatches:** Either restore the 26 original Kaggle archive bytes or approve `handoff/week5/manifests/clean_dfire_manifest_v1_1_proposed.json` (`3399e3cc034bcafbf3f24ff0a48d79d84e305a536fe89ef17f34a2ffe2eda07a`).
2. **Human Training Authorization:** Sign an approval JSON from `configs/training/dfire_approval_template.json` bound to `config_sha256`, `manifest_sha256`, `reserved_test_manifest_sha256`, `parent_sha256`, `tested_source_sha`, `env_lock_sha256`, and `human_approval_ref`.
3. **Scientific Gate:** Remains `BLOCKED` (`phase_3_eligible=false`, `OP=PROVISIONAL`, `MT5=PARTIAL`, `Telegram=DEFERRED_BY_USER`).
