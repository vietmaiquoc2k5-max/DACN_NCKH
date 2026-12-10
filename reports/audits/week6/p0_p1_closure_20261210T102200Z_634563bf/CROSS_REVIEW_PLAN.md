# Cross-Review Sampling Plan & Worksheet Protocol (P0.5)

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Source Commit SHA:** `634563bfda03fab08ad61f78ff5e038177b9d67f`
- **Audit Branch Reference:** `origin/audit/week6-human-review-20261206` (`e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d`, already merged into `main` via `1e4dddee`)
- **Status:** `PARTIAL / PENDING_SECOND_HUMAN_REVIEW`
- **Artifact Paths:**
  - `origin/audit/week6-human-review-20261206:runs/week6_human_review_audit_20261206_ebf22804/{reviewer_1_blind_worksheet.csv,reviewer_2_blind_worksheet.csv,adjudication_master_template.csv}`
  - `D:\DACN_NCKH\datasets\vn_dataset\split_manifest.csv` (`3,121` rows)
  - `D:\DACN_NCKH\datasets\vn_dataset\review_status.csv` (`2,521` rows)
  - `D:\DACN_NCKH\runs\audits\week6\{validation_gt_review_worksheet.csv,validation_negative_review_manifest.csv}`
- **Commands & Exit Codes:**
  - `python -B -m scripts.week6.validate_failure_catalog --manifest runs\week6_m0_error_catalog_20261206_ebf22804\human_review_manifest.csv ...` -> `exit 0` (`human_verified=0/60`, `BLOCKED`)
  - `python -B -m scripts.validate_week6_validation_reviews ...` -> `exit 0` (`validation_gate_status=BLOCKED`, `PENDING_ANNOTATOR_02`)

## 1. Exact Minimum 10% Review Quotas by Cohort

| Cohort / Unit | Total Units | Minimum >=10% Target | Recommended / Required Sample | Current Verified Dual-Sign | Status |
|---|---:|---:|---:|---:|---|
| Validation Positive Events (`events.jsonl` Val subset) | `5` events | `1` event (`ceil(0.5)`) | **`5` events (100% required by Gate)** | `0/5` (`annotator_02` empty) | `PENDING_SECOND_HUMAN_REVIEW` |
| Validation Negative Videos (`validation_negative_review_manifest.csv`) | `13` videos (`1.4805h` raw; `1.4019h` clean) | `2` videos | **`12` clean videos (100% needed for Gate)** | `0/13` | `PENDING_HUMAN_REVIEW` |
| M0 Failure Catalog Candidates (`human_review_manifest.csv`) | `60` candidates | `6` candidates | **`>=50` verified (Proposal Week 6 target) / `60` blind dual-review** | `0/60` (`reviewer_1` & `reviewer_2` empty) | `PENDING_SECOND_HUMAN_REVIEW` |
| VN Frame Labels (`datasets/vn_dataset/split_manifest.csv`) | `3,121` frames (`train 1,868` / `val 623` / `test 630` across `85/29/29` = `143` videos) | **`313` frames (`train 187` / `val 63` / `test 63`)** | **`>=313` stratified frames + all boundary videos** | `0` dual-signed (legacy `review_status.csv` only has `2,521` single `is_reviewed` flags; no 2nd reviewer ID/timestamp) | `PENDING_SECOND_HUMAN_REVIEW` |
| Week 5 VN Training/Val Manifest (`handoff/week5/dataset_manifest.json`) | `786` VN rows (`585 train` + `201 val`) | `79` rows (`59 train` + `20 val`) | `80` stratified rows across scenes | Single reviewer `REVIEWER01` only (`0` second reviewer) | `PENDING_SECOND_HUMAN_REVIEW` |

## 2. Stratified Sampling Plan (No Data Leakage, Blind Protocol Preserved)

1. **Failure Catalog (`60` candidates -> `reviewer_1_blind_worksheet.csv` & `reviewer_2_blind_worksheet.csv`):**
   - Existing worksheet structure on `audit/week6-human-review-20261206` already separates blind columns (removes model confidence/predicted label) across `17` distinct videos and 3 tiers:
     - `P1_VALIDATION_SPLIT`: `1` case (`ERR_006`, `VN_NEG_03`).
     - `P2_TRAIN_SPLIT_NON_TUNING`: `40` cases.
     - `P3_TEST_HOLDOUT_AUDIT_ONLY_NO_TUNING`: `19` cases (post-hoc audit only; zero tuning).
   - Both reviewers review independently (distinct real humans: e.g. `USER_VIET` and `USER_THIEN` or domain supervisor, never AI), then adjudicator resolves disagreements in `adjudication_master_template.csv` to reach `>=50` human-verified cases.
2. **VN Dataset Frame Cross-Review (`3,121` frames -> `>=313` minimum stratified sample):**
   - Stratify proportionally by:
     - **Split:** `train` (`1,868` -> `>=187`), `val` (`623` -> `>=63`), `test` (`630` -> `>=63`).
     - **Video & Scene:** guarantee at least `2` frames per video across all `29 val` and `29 test` videos + priority sampling of multi-video scene groups (`SCENE_38c9947cd3542ea2` spanning `train|val|test`, `SCENE_0cb59466783f80a1`, `SCENE_8c22d4ca64fb20b9`, exact SHA pair `VN_POS_50`/`VN_POS_51`).
     - **Class & Hard Conditions:** balance `smoke` (`0`), `fire` (`1`), background/hard-negatives (steam, fog, night glare, small flame/distant smoke, occluded plume).
   - Mask any AI pre-annotations (`FireSmokeLabeler/dataset` pseudo-labels are banned as GT).
   - Record mandatory fields: `reviewer_id`, `timestamp_utc`, `decision`, `evidence`, `notes`, keeping R1 & R2 mutually blind until adjudication.

## 3. Limitations & Next Actions
- **Limitations:** `reviewer_1_blind_worksheet.csv`, `reviewer_2_blind_worksheet.csv`, and `adjudication_master_template.csv` live on `origin/audit/week6-human-review-20261206` (merged to `main`), not on `fix/week6-eof-auditor-closure-20261208`. AI cannot sign, populate, or promote any review record.
- **Next Action:** Two human reviewers complete independent blind reviews on all 5 positive events (after resolving `POS_07/08/17/18` source collision), all clean Val negative videos, ≥50 failure cases, and ≥313 stratified VN frames.
