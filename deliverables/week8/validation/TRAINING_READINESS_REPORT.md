# FireWatch D-Fire Training Readiness & Preflight Hardening V1.3 Report

**Date (UTC):** 2026-12-10
**Branch:** `optimization/firewatch-v2`
**Frozen Tested Source SHA:** `a613cad5d024bd7ae4b02fe2689cdd26de021a32`
**Training Authorized:** `FALSE` (`--dry-run` / `--preflight-only` only; `TRAINING_EXECUTED = FALSE`; `OFFICIAL_TRAINING_RUNS_STARTED = 0`)

---

## 1. Executive Summary (V1.3 Dataset Final Closure)

- **Complete Near-Duplicate Inventory & Clustering (Tasks 1–3):** Screened all `19,262` D-Fire images (`12,409` train, `2,547` val, `4,306` test) with `0` decode failures (`hashed_images=19262`). Exported all `23,587` cross-split pairs (`dHash <= 2`) to local CSV `D:\workspace\FIREWATCH_TRAINING_ARTIFACTS\near_duplicate_inventory\dfire_near_duplicate_inventory.csv` (SHA-256 `980698d64d624ee45b6e99a84f282607057aeb1141378c6b29b169461ee33f78`). Connected-component clustering condensed the `23,587` pairs into **`790` components** (`largest_component_size=486`; `size_2=285`, `size_3_5=296`, `size_6_20=171`, `size_21_100=33`, `size_gt_100=5`), affecting `5,875` unique images (`3,394` train, `752` val, `1,729` test; `5,663` train-val pairs, `15,522` train-test pairs, `2,402` val-test pairs). Summary saved in [DFIRE_NEAR_DUPLICATE_CLUSTER_SUMMARY.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_NEAR_DUPLICATE_CLUSTER_SUMMARY.json).
- **26 JPEG Review Status (Task 4):** Remains `PENDING_HUMAN_REVIEW` in [DFIRE_26_JPEG_REVIEW_QUEUE.csv](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_26_JPEG_REVIEW_QUEUE.csv) (`pixel_equivalence_before_after=UNVERIFIABLE_NO_ORIGINAL_ARCHIVE`); `clean_dfire_manifest.json` (`8ff32812...`) untouched and `clean_dfire_manifest_v1_1_proposed.json` (`3399e3cc...`) remains `PROPOSED_AWAITING_APPROVAL`.
- **Working-Copy Integration & Disk Budget (Task 5):** `prepare_isolated_training_working_copy` rejects overwriting non-empty directories, `build_working_copy_dataset_yaml` restricts `data.yaml` to working-copy `train/images` & `val/images` (excluding Reserved Test), and `estimate_matrix_resources` budgets `2.0 GiB` for the isolated working copy (`7.46 GiB` total vs `133.34 GiB` free on `D:`).
- **Complete Drift Guard (Task 6):** `verify_pre_execution_drift` is wired into `scripts/train_dfire_official.py` and verified `drift_detected=False` on clean frozen source `a613cad5d024bd7ae4b02fe2689cdd26de021a32`.

---

## 2. Frozen-Source Verification & Regression Summary

| Check | Result | Raw Evidence |
| --- | --- | --- |
| **Targeted Readiness Tests (`FIREWATCH_TRAINING_VENV`)** | `74 passed in 5.05s` (exit `0`) | [v13_targeted_tests.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v13_targeted_tests.log) |
| **Broad Regression (`DACN_NCKH_week8_final\.venv`)** | `931 passed, 5 skipped, 4 deselected` (exit `0`) | [v13_broad_regression.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v13_broad_regression.log) |
| **Official V1.3 Preflight (`--dry-run`, `OFFICIAL` mode)** | `preflight_passed=False` (`BLOCKED_DATASET_HASH_MISMATCH`, exit `1`) | [TRAINING_READINESS_RECEIPT.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/TRAINING_READINESS_RECEIPT.json) |
| **`best.pt` Integrity** | `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` (unchanged) | Verified before & after |

---

## 3. Scientific Gate & Remaining Blockers

- **Scientific Gate:** `BLOCKED` (`phase_3_eligible=false`, `OP=PROVISIONAL`, `MT5=PARTIAL`, `Telegram=DEFERRED_BY_USER`).
- **Remaining Blockers:** (1) `26` `IMAGE_SHA256_MISMATCH` cases awaiting user decision; (2) `790` near-duplicate connected components (`23,587` cross-split pairs) `PENDING_HUMAN_REVIEW`; (3) Signed human approval JSON from `configs/training/dfire_approval_template.json`.
