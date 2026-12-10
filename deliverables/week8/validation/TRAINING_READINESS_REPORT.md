# FireWatch D-Fire Training Readiness & Dataset Resolution V1.4 Report

**Date (UTC):** 2026-12-10
**Branch:** `optimization/firewatch-v2`
**Frozen Tested Source SHA:** `5c4244035dad3356ccea73250725b3a7e53db283`
**Training Authorized:** `FALSE` (`TRAINING_EXECUTED = FALSE`; `OFFICIAL_TRAINING_RUNS_STARTED = 0`)

---

## 1. Full Inventory Verification & Cohort Resolution Options (Tasks 1–3)

- **Full Inventory Verified:** `D:\workspace\FIREWATCH_TRAINING_ARTIFACTS\near_duplicate_inventory\dfire_near_duplicate_inventory.csv` (`SHA-256 = 980698d64d624ee45b6e99a84f282607057aeb1141378c6b29b169461ee33f78`, `23,587` rows, `23,587` unique `pair_id`s, `790` connected components: `615` Test-touching, `175` Train–Val only).
- **26 JPEG Review Status:** Remains `PENDING_HUMAN_REVIEW` in [DFIRE_26_JPEG_REVIEW_QUEUE.csv](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_26_JPEG_REVIEW_QUEUE.csv). `clean_dfire_manifest.json` (`8ff32812...`) is untouched; `clean_dfire_manifest_v1_1_proposed.json` (`3399e3cc...`) remains `PROPOSED_AWAITING_APPROVAL`.

| Metric | Baseline Cohort | Option A (Cluster Human Review) | Option B (Conservative Quarantine, Proposed) |
| --- | --- | --- | --- |
| **Train Images** | `12,409` (`AoF=4079, PublicDataset=812, WEB=7518`) | `12,409` (before review) | `9,346` (`-3,063`; `AoF=1578, PublicDataset=668, WEB=7100`) |
| **Val Images** | `2,547` (`AoF=714, PublicDataset=192, WEB=1641`) | `2,547` (before review) | `1,795` (`-752`; `AoF=177, PublicDataset=150, WEB=1468`) |
| **Reserved Test Images** | `4,306` (immutable) | `4,306` (immutable) | `4,306` (immutable) |
| **Train SMOKE / FIRE Bboxes** | `7,033` / `8,899` | `7,033` / `8,899` | `5,801` / `7,973` |
| **Val SMOKE / FIRE Bboxes** | `1,511` / `1,951` | `1,511` / `1,951` | `1,221` / `1,725` |
| **Train / Val Negative Images** | `5,514` / `1,071` | `5,514` / `1,071` | `3,812` / `627` |
| **Candidate Edges Remaining** | `23,587` | `23,587` (until adjudicated) | `0` |
| **Human Review Workload** | `23,587` raw pairs | `790` connected components (`615` Test-touching + `175` Train–Val) | `0` mandatory pair checks (optional spot-check) |

Full structured breakdown saved in [DFIRE_COHORT_RESOLUTION_OPTIONS.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_COHORT_RESOLUTION_OPTIONS.json) (`status=PROPOSED_AWAITING_USER_DECISION`).

---

## 2. Mock Execution Contract & Regression Summary (Tasks 4–5)

- **Mock Execution Pipeline (`run_mock_execution_pipeline`):** Verified end-to-end (`manifest -> physical working copy -> dataset YAML excluding Test -> isolation check -> drift guard -> mock_trainer_fn -> persistent artifacts -> post-run source SHA-256 check`). Confirmed `0` source mutations, `labels.cache` confined to working copy, and `1.85 GiB` exact Train+Val working-copy footprint (`2.0 GiB` budgeted).
- **Targeted Readiness Tests (`FIREWATCH_TRAINING_VENV`):** **`76 passed in 7.27s`** (exit `0`, [v14_targeted_tests.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v14_targeted_tests.log)).
- **Broad Regression (`DACN_NCKH_week8_final\.venv`):** **`933 passed, 5 skipped, 4 deselected, 1 warning in 161.80s`** (exit `0`, [v14_broad_regression.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v14_broad_regression.log)).
- **`best.pt` Integrity:** `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` (unchanged).
- **Scientific Gate:** Remains `BLOCKED` (`phase_3_eligible=false`, `OP=PROVISIONAL`, `MT5=PARTIAL`, `Telegram=DEFERRED_BY_USER`).
