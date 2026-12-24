# FIREWATCH — WEEK 6 P0: REBUILD M0 ERROR CATALOG WITH CORRECT PROVENANCE

- **Run ID:** `week6_m0_error_catalog_20261206_ebf22804`
- **Date (UTC):** `2026-12-06`
- **Repository:** `D:\DACN_NCKH` (`https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git`)
- **Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123` (`feat(week6): add cohort preflight, event metrics, and model input checks`)
- **Remote Heads Verified (`git ls-remote --heads origin`, exit `0`):** `origin/main = a829ced69072afc1dc66171016bc53e725fa9771`; `refs/heads/fix-4` **absent** on remote `origin`.
- **Git & Data Safety Invariants:** **`VERIFIED_INTACT`** (`39` staged files `b3c7bf51...`, `2` `MM` files, legacy `data/error_cases_catalog.csv`, legacy `error_review_manifest.csv`, GT, split, raw events, checkpoints, and OP 100% untouched; `0` commits/pushes/merges/rebases; `git diff --check` = `exit 0`).

---

## 1. Executive Summary & Separated Acceptance Status

| Dimension | Status | Verified Facts |
| :--- | :---: | :--- |
| **M0 Catalog Technical Rebuild (60/60)** | **`VERIFIED_TECHNICAL`** | Executed `scripts/extract_week6_error_cases.py` (`exit 0`) with explicit `--model-sha256 f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` (Baseline M0) on `run_20261111_233035_neg_full/temporal_confirmed_events.json` (421 raw B2 events → 353 episodes → 60 interleaved FIRE/SMOKE candidates). **0/60** carry Strategy C SHA; **60/60** match legacy keys 1-to-1; **0** missing provenance; **0** FPS mismatches against OpenCV (`manifest_fps == opencv_fps` on 17/17 videos); **60/60** fresh evidence JPEGs extracted. |
| **Human Review & ≥ 50 Verified Error Quota** | **`PENDING_HUMAN_REVIEW` / `BLOCKED`** | **`60/60` remain `PENDING_REVIEW`** with `ground_truth = ""` (no assumed `BACKGROUND` label). **NOT** claimed as 50 verified errors. |
| **False Negative (FN) Candidates** | **`BLOCKED`** | **`0` FN candidates generated**: `0/5` Validation positive events are cross-verified by 2 humans (`VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_08_SMOKE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE` all `pending_verification`). Never inferred FN without verified GT; Test split strictly excluded from tuning. |
| **Scientific Validation Gate** | **`BLOCKED`** | `phase_3_eligible = false`, OP `PROVISIONAL / UNLOCKED`. |

---

## 2. Exact Extractor Command & Input/Output Provenance

- **Command (`exit 0`):**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe -B scripts/extract_week6_error_cases.py `
    --input-events runs/benchmarks/week4_full_inference/run_20261111_233035_neg_full/temporal_confirmed_events.json `
    --negative-manifest data/negative_videos_manifest.json `
    --output-csv runs/week6_m0_error_catalog_20261206_ebf22804/error_cases_catalog_m0.csv `
    --model-sha256 f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6 `
    --gap 5.0 --max-cases 60
  ```
- **Verified Immutable Input SHA-256 (Identical Before & After):**
  - M0 Checkpoint (`runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt`): `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`
  - Raw Events (`temporal_confirmed_events.json`): verified in `provenance_summary.json` (0 drift)
  - Week 4 Receipt (`run_manifest.json`): verified `checkpoint_sha256 == f3631798...`
  - Negative Manifest (`data/negative_videos_manifest.json`): `5ba1855d624f65339f60fcd741ed2edc874ac5e327529a0d2c99c8460592ef23` (all 79 videos carry explicit measured `fps`; `0` videos fell back to default `25.0`)
  - Ground Truth (`data/ground_truth/events.jsonl`): `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3`
  - Source Videos (`17/17` unique MP4 files): 100% SHA-256 match vs `data/negative_videos_manifest.json`, `0` OpenCV FPS discrepancies (`<= 0.05` fps tolerance).

---

## 3. Mapping Against Legacy Catalog (`candidate_mapping.csv`)

- **Total Rebuilt Candidates:** `60` (`ERR_001..ERR_060`)
- **1-to-1 Key Match (`video_id`, `timestamp`, `frame_index`) vs Legacy `data/error_cases_catalog.csv`:** **`60 / 60`** (`0` lost, `0` unexpected extras, `0` duplicates).
- **Exact Provenance Corrections Observed:**
  1. `model_sha256`: `356a288f...` (misattributed Strategy C) → **`f3631798...` (verified Baseline M0)** on all `60/60` rows.
  2. `ground_truth`: `BACKGROUND (NO_FIRE_NO_SMOKE)` (legacy unreviewed assumption) → **`""` (blank, awaiting human consensus)** on all `60/60` rows.
  3. `error_type`: `FP` (legacy unreviewed label) → **`UNVERIFIED`** on all `60/60` rows.
  4. `reviewer_status`: **`PENDING_REVIEW`** preserved on all `60/60` rows.

---

## 4. Dual-Reviewer Human Review Package & FN Audit

- **Review Manifest (`human_review_manifest.csv`):** Prioritized into `P1_VALIDATION_SPLIT` (`1` row: `ERR_006` on `VN_NEG_03`), `P2_TRAIN_SPLIT_NON_TUNING` (`40` rows), and `P3_TEST_HOLDOUT_AUDIT_ONLY_NO_TUNING` (`19` rows — strictly segregated from tuning). Enforces two independent human reviewers (`reviewer_1_id != reviewer_2_id`), full video context attestation (`reviewer_*_full_video_context_viewed`), disagreement flagging (`disagreement_flag`), and independent adjudication columns.
- **Fresh Evidence Frames (`evidence_frames/*.jpg`):** `60/60` freshly extracted from verified source MP4s with individual SHA-256 recorded; legacy `runs/audits/week6/error_review_evidence/` untouched.
- **Reviewer SOP (`human_review_instructions.md`):** Requires watching ±5 s video context around `pts_seconds` in `source_video_path`, forbids single-frame-only decisions, forbids self-verification, and forbids assuming `BACKGROUND`.
- **FN Audit (`fn_candidate_audit.csv`):** All `5/5` Validation positive events (`VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_08_SMOKE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE`) remain `pending_verification` (`annotator_02` missing) → **`0` FN candidates generated**. The `11` `cross_verified` non-validation events in `events.jsonl` belong to train/test and are excluded from Validation FN evaluation/tuning.

---

## 5. Automated Verification Results (`tests/test_week6_m0_catalog_rebuild.py`)

All 10 mandatory test cases implemented and executed:
1. M0 checkpoint SHA-256 exact 64-hex match (`f3631798...`).
2. Zero candidates carry Strategy C SHA-256 (`356a288f...`).
3. Raw events SHA-256 unchanged before/after.
4. All 17 source MP4 SHAs unchanged & matching manifest.
5. Complete 60/60 old/new candidate mapping verified.
6. All 60 timestamps & frame indices valid within actual video duration/frames and real OpenCV FPS.
7. Zero duplicate candidate IDs or event keys.
8. 60/60 `reviewer_status == PENDING_REVIEW` and `ground_truth == ""`.
9. Dual independent reviewer schema (`reviewer_1_*`, `reviewer_2_*`, `reviewer_1_id != reviewer_2_id`, `disagreement_flag`, `adjudicator_*`) present.
10. `artifact_sha256.txt` verified 100% byte-for-byte against disk.

---

## 6. Remaining Blockers & Required Human Actions

1. **Dual-Human Review of Rebuilt M0 Catalog (`60` cases):** Two distinct human reviewers must inspect the source MP4s at `pts_seconds` per `human_review_instructions.md` and record independent decisions in `human_review_manifest.csv` (`0/50` verified today).
2. **Validation Positive GT Cross-Verification (`0/5`):** `annotator_02` must complete blind review of the 5 Validation positive events so real **False Negative (FN)** candidates can be derived from verified GT.
3. **Validation Negative FAR Exposure (`0.0/5.0 h`):** Complete human review of Cohort 12 + ~3.60 h additional Validation negative exposure to unblock Validation Gate (`phase_3_eligible=false`).
4. **Strategy C Error Catalog (Future, Post-Gate):** Do NOT run Strategy C inference or ablation until Validation Gate passes.
