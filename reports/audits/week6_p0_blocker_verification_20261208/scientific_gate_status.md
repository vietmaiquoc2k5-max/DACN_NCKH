# TASK D — SCIENTIFIC GATE & FAR EXPOSURE STATUS (`P0_20261208_234019`)

- **Sources Verified Directly:**
  - `runs/audits/week6/validation_gate_result.json`
  - `runs/audits/week6/far_exposure_reconciliation.json`
  - `runs/audits/week6/validation_negative_review_manifest.csv`
  - `runs/audits/week6/validation_gt_review_worksheet.csv`
  - `reports/audits/firewatch_video_metadata.csv`
  - `datasets/vn_dataset/split_manifest.csv`
  - `data/negative_videos_manifest.json`
  - `D:\Validation_Negative_12_Videos\03_Review_Evidence\HUMAN_REVIEW_PROGRESS.md`

---

## 1. Scientific Gate Summary Verdict

- **`validation_gate_status`:** **`BLOCKED`**
- **`phase_3_eligible`:** **`false`**
- **`official_far`:** **`UNDEFINED`** *(zero admissible Validation FAR exposure hours = `0.0000h`; forbidden to report `0`)*
- **Required Minimum FAR Exposure (Đề cương NCKH MT1 & MT3):** `5.0 hours` (`18,000.0 seconds`)

---

## 2. Independent Video Counts & Provenance Reconciliation

| Inventory / Scope | Observed Count | Unique SHA-256 | Notes / Provenance Check |
|---|---:|---:|---|
| **`reports/audits/firewatch_video_metadata.csv` — Negative (`NEG`)** | `88` rows | **`88` unique SHA-256** | Verified across all `VN_NEG_*` rows |
| **`reports/audits/firewatch_video_metadata.csv` — Positive (`POS`)** | `90` rows | **`89` unique SHA-256** | `VN_POS_50 == VN_POS_51` duplicate SHA (`FE0FF123...`) |
| **`data/negative_videos_manifest.json` & `far_exposure_reconciliation.json`** | `79` videos | **`79` verified SHA matches** | `0` duplicate SHAs within this 79-video subset (`79/79` files on disk) |
| **`datasets/vn_dataset/split_manifest.csv`** | `3,121` labeled frames | `143` unique `video_id` (`0` overlap) | `train=1,868` (`85` videos), `val=623` (`29` videos), `test=630` (`29` videos); `cross_review_10_percent = NOT_VERIFIED` |

---

## 3. Full-Decode Verification vs. Human Content Review & Split Breakdown

### 3.1. Negative Videos Across Splits (`far_exposure_reconciliation.json`)

| Split / Bucket | Videos | Container Declared (s / h) | Technical Full-Decode Verified in Receipt | Human-Verified Negative | Admissible FAR Exposure | Strict Exclusion / Blocker Reasons |
|---|---:|---:|---:|---:|---:|---|
| **VAL Cohort (`validation_negative_review_manifest.csv`)** | `13` | `5,329.73s` (`1.4805h`) | **`0 / 13` FFmpeg-EOF verified** *(12 marked `PROBED_OPENCV_OK_UNVERIFIED_EOF`, 1 `VN_NEG_48` = `FAIL_TRUNCATED_STREAM`)* | **`0 / 13`** (`11 PENDING_REVIEW`, `2 HOLD` in Cohort 12 + `VN_NEG_48` failed) | **`0.00s` (`0.0000h`)** | Even if all 12 non-failed Cohort 12 videos (`5,048.23s` / `1.4023h`) passed human review, structural deficit to `5.0h` remains **`12,951.77s` (`3.5977h`)**. Cohort 12 **`HOLD`** flags: `VN_NEG_44` (`SOURCE_IDENTITY_REVIEW_REQUIRED`), `VN_NEG_45` (awaiting Reviewer 02 + 2 active audit flags). |
| **TEST Split (Held-Out)** | `13` | N/A *(held-out)* | Listed in `far_recon` under 78 `PASS` (`not independently FFmpeg-EOF verified`) | **`0 / 13`** | **`0.00s`** | **Forbidden to merge into Validation.** Strict split separation preserved. |
| **TRAIN Contaminated** | `37` | `~3.446h` (per `WEEK6_SCIENTIFIC_AUDIT`) | **`VN_NEG_10` falsely listed `NORMAL_EOF/PASS` in `far_recon:110`**, actually `DECODE_FAILED` | **`0 / 37`** | **`0.00s`** *(ineligible)* | Frames already leaked into `vn_dataset/train` -> permanently barred from FAR exposure. |
| **HELD_OUT / Unresolved** | `16` | Unresolved | Unverified FFmpeg `-xerror` EOF | **`0 / 16`** | **`0.00s`** | Pending provenance, split assignment & human review. |
| **TOTAL Manifest (`far_recon`)** | **`79`** | `25,672.14s` (`7.1312h`) | Receipt claims `78 PASS / 1 FAIL`, **scientifically invalid due to OpenCV-only EOF & `VN_NEG_10` error** | **`0 / 79`** | **`0.0000h / 5.0000h`** | **`remaining_duration_to_5h = 18,000.0s (5.0000h)`** |

### 3.2. Positive Events Gate (`validation_gate_result.json` & `validation_gt_review_worksheet.csv`)
- **Validation Positive Events (`0 / 5` agreed, `BLOCKED`):** All 5 records (`VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_08_SMOKE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE`) have `annotator_01` only (`annotator_02 = PENDING_REVIEW`, `attest_full_view = FALSE`, `attest_independent = FALSE`), plus verified container-duration/source-timeline mismatches (`POS_07` `+6.400s`, `POS_08` `~15.094s`, `POS_17`/`POS_18` multi-minute MP4s vs short AVI annotations).
- **Source Provenance Notice:** Root/V2.3 `best.pt` (`SHA-256 b9163379...`) is **`BLOCKED_PROVENANCE`** (`accuracy_evaluation = NOT_RUN`). D-Fire mirror basename matching holds (`direct_onedrive_archive_digest_verified = false`).
