# FireWatch D-Fire Final Dataset Readiness Report

**Date (UTC):** 2026-12-10
**Branch:** `optimization/firewatch-v2`
**Frozen Verified Code SHA:** `5c4244035dad3356ccea73250725b3a7e53db283`
**Training Authorized:** `FALSE` (`TRAINING_EXECUTED = FALSE`; `OFFICIAL_TRAINING_RUNS_STARTED = 0`)

---

## 1. Option B Proposed Cohort & Quarantine Ledger (Tasks 1–4)

- **Proposed Manifest (Awaiting Approval):** [clean_dfire_manifest_option_b_proposed.json](file:///d:/workspace/DACN_NCKH_opt_v2/handoff/week5/manifests/clean_dfire_manifest_option_b_proposed.json) (`SHA-256 = f41385b81a41762c905cc9c3e6964ffbe761c522dae52276d8abdb04cd5396d1`). Active manifest `clean_dfire_manifest.json` (`8ff32812...`) and Reserved Test (`4,306` images) remain untouched.
- **Quarantine Ledger (Outside Git):** `D:\workspace\FIREWATCH_TRAINING_ARTIFACTS\quarantine\dfire_option_b_quarantine_ledger.csv` (`SHA-256 = 8e224d3bf25811ec13c5ad9372b704078f4a1d0589f767efb58e72fe476f34ba`, `3,815` rows: `3,063` Train + `752` Val with `component_id`, `quarantine_reason`, `image_sha256`, `label_sha256`).
- **Impact Analysis ([DFIRE_OPTION_B_IMPACT_REPORT.json](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_OPTION_B_IMPACT_REPORT.json)):**
  - **Counts:** Train `12,409 → 9,346` (`-3,063`); Val `2,547 → 1,795` (`-752`); Reserved Test `4,306` (immutable).
  - **Negative Images:** Train `5,514 → 3,812` (`-30.87%`, share `44.44% → 40.79%`); Val `1,071 → 627` (`-41.46%`, share `42.05% → 34.93%`).
  - **AoF Source Reduction:** Train `AoF` `4,079 → 1,578` (`-61.31%`); Val `AoF` `714 → 177` (`-75.21%`). Remaining cohort is ~76% `WEB` / ~17% `AoF` / ~7% `PublicDataset`.
  - **26 JPEG Mismatches:** All `26` `WEB*.jpg` mismatch cases fall inside the Option B kept set (`0` quarantined) and remain `PENDING_HUMAN_REVIEW` in [DFIRE_26_JPEG_REVIEW_QUEUE.csv](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/DFIRE_26_JPEG_REVIEW_QUEUE.csv).
  - **Working-Copy Storage:** Exact Option B working-copy footprint is `1.172 GiB` (physical `shutil.copy2`, no symlinks/hardlinks).
  - **Post-Approval Verification:** `NOT_RUN_AWAITING_USER_APPROVAL` (physical integrity & near-duplicate re-screening will run only after user approves Option B + 26 JPEG resolution).

---

## 2. Verified Infrastructure, Regression & Gates (Tasks 5–9)

- **Targeted Tests (`FIREWATCH_TRAINING_VENV`):** `76 passed in 7.27s` (exit `0`, [v14_targeted_tests.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v14_targeted_tests.log)).
- **Broad Regression (`DACN_NCKH_week8_final\.venv`):** `933 passed, 5 skipped, 4 deselected, 1 warning in 161.80s` (exit `0`, [v14_broad_regression.log](file:///d:/workspace/DACN_NCKH_opt_v2/deliverables/week8/validation/logs/v14_broad_regression.log)).
- **`best.pt` Integrity:** `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` (unchanged).
- **Data Rights:** D-Fire (`CC0 1.0` with third-party image attribution caveat); VN & FireSmokeLabeler (`RIGHTS_UNVERIFIED`, excluded).
- **Scientific Gate:** `BLOCKED` (`phase_3_eligible=false`, `OP=PROVISIONAL`, `MT5=PARTIAL`, `Telegram=DEFERRED_BY_USER`).
