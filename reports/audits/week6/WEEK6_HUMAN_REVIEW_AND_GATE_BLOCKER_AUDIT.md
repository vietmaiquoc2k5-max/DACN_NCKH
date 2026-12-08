# FIREWATCH — WEEK 6 HUMAN REVIEW PREPARATION & VALIDATION GATE BLOCKER AUDIT

**Run ID:** `week6_human_review_audit_20261206_ebf22804`  
**Audit Date (UTC):** `2026-12-06`  
**Role:** Read-only Computer Vision Engineer & Scientific Data Auditor  
**Scope:** Independent verification of rebuilt M0 error catalog (`week6_m0_error_catalog_20261206_ebf22804`), real timestamp-based PTS/frame mapping audit, strictly blind dual-reviewer worksheet generation, and independent Validation Gate blocker audit.  
**Policy & Stop-Conditions Compliance:** Zero inference/ablation/MT3/MT4/OP tuning executed; zero edits to GT, datasets, splits, checkpoints, raw events, legacy catalogs, or `reviewer_status` (all 60 candidates remain `PENDING_REVIEW`; `Validation Gate = BLOCKED`; `phase_3_eligible = false`). Zero Git mutations (`commit`, `push`, `merge`, `rebase`, `reset`, `rm`).

---

## 0. Executive Status Classification

| Item | Status | Evidence Summary |
| :--- | :--- | :--- |
| Git state, HEAD, staged/MM preservation, remote branch check | **VERIFIED** | `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123`; `refs/heads/fix-4` absent on `origin`; live `origin/main` = `a829ced69072afc1dc66171016bc53e725fa9771`; 39 staged files + 2 `MM` files preserved bit-for-bit. |
| M0 Review Package integrity (`week6_m0_error_catalog_20261206_ebf22804`) | **VERIFIED** | `69/69` entries in `artifact_sha256.txt` matched (`0` mismatches); `60/60` candidates carry exact M0 SHA (`f3631798...`), `0/60` Strategy C SHA (`356a288f...`), `60/60` `PENDING_REVIEW`, `60/60` blank `ground_truth`, splits `val=1 / train=40 / test=19`. |
| `ffprobe` direct CLI verification | **NOT VERIFIED** | `ffprobe` binary is absent on `PATH` and `.venv/Scripts/`. Substituted with live `.venv/Scripts/ffmpeg.exe` stream probe & `-ss <pts_seconds>` decode plus cross-check against archived ffmpeg `framecrc` receipt. |
| Source MP4 SHA-256 & PTS/frame decode cross-check (OpenCV `CAP_PROP_POS_MSEC` + `ffmpeg.exe -ss`) | **VERIFIED / TESTED** | `17/17` unique source MP4 SHAs matched. `manifest_frame_index` vs `archived_framecrc_packet_rank`: `22/60` exact (`delta=0`), `38/60` `delta=+1` frame (`min=0, max=1`). OpenCV `CAP_PROP_POS_MSEC` vs extracted JPEG: `60/60` MAE `<= 5.0`. Live `ffmpeg.exe -ss <pts_seconds>` vs JPEG: `46/60` MAE `<= 5.0`, **`14/60` drifted (MAE `5.37–16.30`)**, all 14 having `delta=+1`. |
| Blind dual-reviewer worksheets (60 candidates) | **VERIFIED (Artifacts Ready)** / **PENDING HUMAN REVIEW** | 3 blind worksheets generated (`reviewer_1_blind_worksheet.csv`, `reviewer_2_blind_worksheet.csv`, `adjudication_master_template.csv`) with **zero** prediction/confidence/GT hints, ±5 s context windows, and `19` `test` rows segregated as `TEST_AUDIT_ONLY_NO_TUNING`. Human review completion: **`0/60`**. |
| Validation Positive GT (5 events) | **BLOCKED / PENDING HUMAN REVIEW** | `0/5` events have `annotator_02` agreement (`5/5` `PENDING_REVIEW`). All `5/5` MP4 paths exist and match worksheet SHA-256, **AND NEW INTEGRITY BLOCKER FOUND:** `end_sec_annotator_01` exceeds actual video duration on `VN_POS_07.mp4` (`80.28s > 73.96s`) and `VN_POS_08.mp4` (`25.80s > 10.74s`). |
| Validation Negative Cohort & 5.0 h Exposure Gate | **BLOCKED** | `13/13` MP4s exist and match SHA-256, `0` overlaps with non-val negative videos or `vn_dataset` `train`/`test`. `VN_NEG_48` (`281.50 s`) permanently excluded (`FAIL_TRUNCATED_STREAM`). Cohort 12 = `5,048.23 s` (`1.4023 h` worksheet) / `5,048.19 s` (`1.4023 h` ffmpeg), `0/12` EOF-verified, `0/12` human-verified. Current verified exposure = `0.0 s` (`5.0 h` shortfall); projected remaining shortfall after Cohort 12 = **`12,951.77 s` (`3.5977 h` worksheet)** / **`12,951.81 s` (`3.5977 h` ffmpeg)** — confirming the ~3.60 h gap. |
| Week 6 Validation Gate & Phase 3 Eligibility | **BLOCKED** | `Validation Gate = BLOCKED`, `phase_3_eligible = false`, `0/60` human-verified errors (does NOT satisfy `>= 50` verified errors). |

---

## 1. Step 1 — Git & Repository Verification

- **Repository Root:** `D:\DACN_NCKH`
- **Remote `origin`:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git`
- **Local Branch:** `fix-4`
- **Local HEAD:** `ebf228043e1b7049821c0fbbd5acc35f032df123` (`feat(week6): add cohort preflight, event metrics, and model input checks`)
- **Local `git diff --check`:** Exit `0` (clean whitespace/conflict markers).
- **Live Remote Heads (`git ls-remote --heads origin`, unsandboxed Exit `0`; sandboxed attempt Exit `1` due to DNS block):**
  - `refs/heads/main`: `a829ced69072afc1dc66171016bc53e725fa9771` *(note: live remote `main` is ahead of local tracking ref `a00f0eaea625612039ae767de5420deea205fa26`)*
  - `refs/heads/publish/week6-hardening`: `7d6cb0ac38006d9028e0ce0fdc85c8297f766916`
  - `refs/heads/release/week6-engineering-selective`: `dd46fc22fbbcfd810353b4ea7de545abe1afdd769`
  - `refs/heads/week8/final-integration`: `4dab524f8d5e3fea88fd73a4c9000d4c30196ea`
  - `refs/heads/week8/final-integration-closure`: `700e564c737dfede65606960620106450c213d88`
  - `refs/heads/week8/rc-7d6cb0ac`: `53bf2002a06680c3696dad063b892d287c8a5935`
  - **`refs/heads/fix-4`:** **DOES NOT EXIST ON REMOTE `origin` (VERIFIED).**
- **Preserved Working Tree Invariants (Verified Before & After Audit):**
  - Staged diff (`39` files, `1,754,036 B`): SHA-256 `b3c7bf51f4274cde716861cfc0d3ca8166ac4da936d92f63c64d0b5783a21cec`
  - `MM scripts/run_week6_ablation.py` (`13,970 B`): SHA-256 `bb0801bb8a2cc7ec9acf091b315fd31f8eb6ec9297cf6855db82170f514b748c`
  - `MM tests/test_week6_ablation_execution_guard.py` (`8,670 B`): SHA-256 `312d8914390e1911899a42f332e8a259ce4c30ea5f452a1fe5a212e71437adfb`

---

## 2. Step 2 — M0 Review Package Verification

Audited package: `runs/week6_m0_error_catalog_20261206_ebf22804/`  
Verification receipt: `runs/week6_human_review_audit_20261206_ebf22804/m0_package_verification.json`

- **SHA-256 Manifest Verification:** **`69 / 69` entries verified**, **`0` mismatches**.
- **Row & Schema Consistency:**
  - `error_cases_catalog_m0.csv`: `60` rows
  - `candidate_mapping.csv`: `60` rows
  - `human_review_manifest.csv`: `60` rows
  - `fn_candidate_audit.csv`: `6` rows
- **Checkpoint Provenance Integrity:**
  - `60 / 60` candidates carry exact M0 checkpoint SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` (`all_catalog_m0_sha = true`).
  - `0 / 60` candidates carry Strategy C SHA-256 `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df` (`any_strategy_c_sha = false`).
- **Human Review & Split Discipline:**
  - `60 / 60` candidates have `reviewer_status == PENDING_REVIEW` (`all_pending_review = true`).
  - `60 / 60` candidates have blank `ground_truth` (`all_ground_truth_blank = true`).
  - Split counts: **`val = 1`** (`ERR_006` on `VN_NEG_03`), **`train = 40`**, **`test = 19`** (segregated audit-only).

### Core 8 Files SHA-256 Inventory (Verified On Disk)

| File | Size (Bytes) | Verified SHA-256 |
| :--- | ---: | :--- |
| `error_cases_catalog_m0.csv` | 14,573 | `b0960ebf7f2bb60fd19512611bb86602fa26d5ddec5d6ccb957730a4c103c917` |
| `candidate_mapping.csv` | 18,926 | `95cc92ae740a1c6b792cad1e8a5287d4d763fa4b002bbaf6063b157f080c9f85` |
| `human_review_manifest.csv` | 35,318 | `f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d` |
| `human_review_instructions.md` | 4,382 | `3abc54f4dfdba82922ed337683a6e7ae52da885e668d3027710ada5bc5e221fb` |
| `fn_candidate_audit.csv` | 1,442 | `1606b73ff71c8450f1afa438b78a68856d451110c6ca2ea9c3eafb09e047b5f0` |
| `provenance_summary.json` | 9,601 | `149cbda0ee13b3f8c3b2c24cbe10954f39d8233dc080d8ed33cd668d079f12e3` |
| `WEEK6_M0_ERROR_CATALOG_REBUILD.md` | 7,704 | `534b9a5796b972f751d11bdd7000fa830388fe0a2c373ff478a5fb54b4e3bf5c` |
| `artifact_sha256.txt` | 6,496 | `f12fb672ea8efa0173b09c074fc4ff5ef339c475d22cd0f0b604ac5400e57121` |

---

## 3. Step 3 — PTS & Frame Mapping Audit

Full per-candidate table: `runs/week6_human_review_audit_20261206_ebf22804/pts_frame_mapping_audit.csv` (60 rows)  
Summary receipt: `runs/week6_human_review_audit_20261206_ebf22804/pts_audit_summary.json`

### 3.1 Tool Availability & Honest Limitation
- **`ffprobe`:** **ABSENT** on `PATH` and `D:\DACN_NCKH\.venv\Scripts\` -> **`NOT VERIFIED`** for direct `ffprobe` CLI execution.
- **`ffmpeg.exe`:** **PRESENT** at `D:\DACN_NCKH\.venv\Scripts\ffmpeg.exe` -> used for live stream probing (`fps`, `duration`) and real timestamp decoding (`ffmpeg.exe -ss <pts_seconds> -i <mp4> -frames:v 1`).
- **Archived `framecrc` Receipt:** Cross-checked against `runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/error_pts_raw.json`.
- **Decoder Warnings Observed:** `[h264] mmco: unref short failure` occurred during random seek on source H.264 MP4 streams (logged as an additional reason not to rely exclusively on single seeked JPEGs).

### 3.2 Aggregate Measurements (Zero Invented Tolerances, Zero Timestamp Edits)
- **Source MP4 Integrity:** **`17 / 17`** unique source MP4 files match manifest SHA-256 (`100%`).
- **`manifest_frame_index` (`round(pts_seconds * fps)`) vs `archived_framecrc_packet_rank`:**
  - Exact match (`delta = 0`): **`22 / 60`**
  - Off by `+1` frame (`delta = +1`): **`38 / 60`** (`min = 0`, `max = +1`; zero cases `> 1` or `< 0`).
  - Per-video distribution of the 38 `delta = +1` candidates: `VN_NEG_31` (`16`), `VN_NEG_08` (`3`), `VN_NEG_11` (`3`), `VN_NEG_06` (`3`), `VN_NEG_25` (`2`), `VN_NEG_15` (`2`), `VN_NEG_21` (`2`), `VN_NEG_07` (`1`), `VN_NEG_12` (`1`), `VN_NEG_30` (`1`), `VN_NEG_29` (`1`), `VN_NEG_09` (`1`), `VN_NEG_18` (`1`), `VN_NEG_13` (`1`).
- **OpenCV `CAP_PROP_POS_MSEC` (`pts_seconds * 1000`) vs Extracted JPEG:**
  - **`60 / 60`** aligned within `<= 1` frame and pixel MAE `<= 5.0` (`drifted = 0`).
- **Live `ffmpeg.exe -ss <pts_seconds>` vs Extracted JPEG:**
  - **`46 / 60`** pixel MAE `<= 5.0`.
  - **`14 / 60` drifted (`MAE 5.37 – 16.30`)** — **all 14 (`14/14`) occur on `delta = +1` rows**, where OpenCV's `CAP_PROP_POS_FRAMES` / `CAP_PROP_POS_MSEC` lands on `manifest_frame_index` while `ffmpeg -ss <pts_seconds>` decodes `packet_rank` (1 frame earlier), creating visible pixel differences during motion.

### 3.3 Exact List of 14 `ffmpeg -ss` Drifted Cases (MAE > 5.0)

| Case ID | Video ID | `pts_seconds` | `manifest_frame_index` | `archived_packet_rank` | `delta` | OpenCV `POS_MSEC` MAE | `ffmpeg -ss` MAE |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ERR_027` | `VN_NEG_30` | `32.0320` | `960` | `959` | `+1` | `0.6984` | `16.3013` |
| `ERR_055` | `VN_NEG_31` | `616.2156` | `36936` | `36935` | `+1` | `0.9078` | `14.3083` |
| `ERR_051` | `VN_NEG_31` | `599.5990` | `35940` | `35939` | `+1` | `1.0273` | `12.6403` |
| `ERR_056` | `VN_NEG_11` | `107.0000` | `2675` | `2674` | `+1` | `0.5127` | `10.8861` |
| `ERR_033` | `VN_NEG_31` | `350.7504` | `21024` | `21023` | `+1` | `0.9249` | `10.2106` |
| `ERR_037` | `VN_NEG_31` | `421.0206` | `25236` | `25235` | `+1` | `0.8966` | `9.5598` |
| `ERR_057` | `VN_NEG_31` | `629.0284` | `37704` | `37703` | `+1` | `0.8682` | `7.4919` |
| `ERR_031` | `VN_NEG_31` | `345.3450` | `20700` | `20699` | `+1` | `0.9290` | `7.2791` |
| `ERR_041` | `VN_NEG_31` | `561.9614` | `33684` | `33683` | `+1` | `0.8322` | `7.0754` |
| `ERR_049` | `VN_NEG_31` | `592.5920` | `35520` | `35519` | `+1` | `0.9130` | `6.6709` |
| `ERR_039` | `VN_NEG_31` | `435.4350` | `26100` | `26099` | `+1` | `0.8179` | `6.4401` |
| `ERR_048` | `VN_NEG_08` | `112.6000` | `2815` | `2814` | `+1` | `0.5225` | `6.0049` |
| `ERR_029` | `VN_NEG_31` | `323.5232` | `19392` | `19391` | `+1` | `0.8968` | `5.4867` |
| `ERR_054` | `VN_NEG_11` | `48.2000` | `1205` | `1204` | `+1` | `0.3671` | `5.3657` |

**Audit Conclusion on Step 3:** Because 38/60 rows have a `+1` frame offset between `round(pts * fps)` and packet rank (causing 14 visible frame-difference cases in `ffmpeg -ss`), **reviewers MUST inspect the full ±5 s video context window in the source MP4** rather than relying solely on the static OpenCV-extracted JPEG.

---

## 4. Step 4 — Blind Dual-Reviewer Preparation (60 Candidates)

Generated blind worksheets in `runs/week6_human_review_audit_20261206_ebf22804/`:
1. `reviewer_1_blind_worksheet.csv` (`60` rows)
2. `reviewer_2_blind_worksheet.csv` (`60` rows)
3. `adjudication_master_template.csv` (`60` rows)

### Blinding & Segregation Controls Verified
- **Zero Label/Prediction Hints:** Columns `prediction`, `peak_confidence`, `ground_truth`, and `predicted_class` are **completely excluded** from all three worksheets.
- **Full Context & Provenance Fields Included:** `source_video_path`, `source_video_sha256`, `actual_video_fps`, `timestamp`, `pts_seconds`, `frame_index`, `context_window_start_sec` (`max(0, pts - 5)`), `context_window_end_sec` (`min(dur, pts + 5)`), `evidence_frame_path`, `evidence_frame_sha256`, `checkpoint_sha256` (M0).
- **Split Segregation (`60` total, `0/60` reviewed, `60/60` `PENDING_REVIEW`):**
  - `P1_VALIDATION_SPLIT` (`VAL_PRIORITY_1`): **`1`** candidate (`ERR_006`, `VN_NEG_03`)
  - `P2_TRAIN_SPLIT_NON_TUNING` (`TRAIN_NON_TUNING`): **`40`** candidates
  - `P3_TEST_SPLIT_AUDIT_ONLY` (`TEST_AUDIT_ONLY_NO_TUNING`): **`19`** candidates — strictly segregated for post-freeze audit only; **FORBIDDEN** for Operating Point tuning.
- **Dual-Reviewer Independence & Adjudication Fields:** `reviewer_1_id`, `reviewer_2_id`, `reviewers_distinct_check` (`REQUIRED (reviewer_1_id != reviewer_2_id)`), `disagreement_flag`, `adjudicator_id`, `adjudicated_decision`, `adjudicated_cause`, `adjudicated_timestamp_utc`, `adjudication_notes`.

---

## 5. Step 5 — Validation Data Blocker Audit

Receipts:
- `runs/week6_human_review_audit_20261206_ebf22804/val_positive_blockers.csv`
- `runs/week6_human_review_audit_20261206_ebf22804/val_negative_blockers.csv`
- `runs/week6_human_review_audit_20261206_ebf22804/validation_blocker_audit.json`

### 5.1 Positive Validation Events (`BLOCKED` — `0 / 5` Agreed + **NEW Duration/Offset Integrity Anomaly**)

All `5 / 5` positive events in `runs/audits/week6/validation_gt_review_worksheet.csv` and `data/ground_truth/events.jsonl` remain `PENDING_REVIEW` / `pending_verification` with `annotator_02 = null`. All `5 / 5` referenced MP4 files exist on disk (`datasets/negative_videos/VN_POS_{07,08,17,18}.mp4`) and match worksheet SHA-256 (`5/5`).

**CRITICAL NEW INTEGRITY FINDING (Verified via both OpenCV & `ffmpeg.exe`):**

| Event ID | Video ID | Label | Disk Path (`SHA Match`) | Actual Duration (`ffmpeg` / `cv2`) | `annotator_01` Onset–Offset | Status & Blocker |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `VAL_POS_07_FIRE` | `POS_07` | `FIRE` | `datasets/negative_videos/VN_POS_07.mp4` (`True`) | **`73.96 s`** / `73.88 s` (`1,847 f @ 25.0 fps`) | `0.10 s` – **`80.28 s`** | **BLOCKED:** Missing `annotator_02` + **OFFSET EXCEEDS EOF BY `+6.32 s`** |
| `VAL_POS_08_FIRE` | `POS_08` | `FIRE` | `datasets/negative_videos/VN_POS_08.mp4` (`True`) | **`10.74 s`** / `10.71 s` (`321 f @ 29.98 fps`) | `0.40 s` – **`25.80 s`** | **BLOCKED:** Missing `annotator_02` + **OFFSET EXCEEDS EOF BY `+15.06 s`** |
| `VAL_POS_08_SMOKE` | `POS_08` | `SMOKE` | `datasets/negative_videos/VN_POS_08.mp4` (`True`) | **`10.74 s`** / `10.71 s` (`321 f @ 29.98 fps`) | `8.80 s` – **`25.80 s`** | **BLOCKED:** Missing `annotator_02` + **OFFSET EXCEEDS EOF BY `+15.06 s`** |
| `VAL_POS_17_SMOKE` | `POS_17` | `SMOKE` | `datasets/negative_videos/VN_POS_17.mp4` (`True`) | `1,500.47 s` / `1,500.44 s` (`37,511 f @ 25.0 fps`) | `0.40 s` – `20.10 s` | **BLOCKED:** Missing `annotator_02` (`PENDING_REVIEW`) |
| `VAL_POS_18_SMOKE` | `POS_18` | `SMOKE` | `datasets/negative_videos/VN_POS_18.mp4` (`True`) | `4,425.05 s` / `4,425.00 s` (`132,750 f @ 30.0 fps`) | `11.20 s` – `70.10 s` | **BLOCKED:** Missing `annotator_02` (`PENDING_REVIEW`) |

> [!CAUTION]
> Before `annotator_02` performs blind review on `VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, and `VAL_POS_08_SMOKE`, the project owner MUST reconcile why `end_sec_annotator_01` (`80.28 s`, `25.80 s`) exceeds the physical duration of `VN_POS_07.mp4` (`73.96 s`) and `VN_POS_08.mp4` (`10.74 s`) — e.g., whether the files in `datasets/negative_videos/` are truncated/mismatched copies or `annotator_01` recorded incorrect offsets. Do NOT silently clamp timestamps.

### 5.2 Negative Validation Cohort (`BLOCKED` — `13` Listed, `1` Permanently Excluded, `12` Unverified)
- **File Existence & SHA-256:** `13 / 13` MP4 files exist on disk and match both worksheet and `data/negative_videos_manifest.json` SHA-256 (`all_13_sha_match = true`).
- **Leakage / Split Overlap Audit:** **`0` overlaps** found between the 13 Validation negative videos and either non-val negative videos (by SHA-256) or `datasets/vn_dataset/split_manifest.csv` `train`/`test` splits (`overlap_findings = []`).
- **Permanent Exclusion:** `VN_NEG_48` (`281.50 s` worksheet / `281.51 s` ffmpeg, `8,445` frames @ `30.0 fps`) is permanently excluded (`TRUNCATED_STREAM` / `FAIL_TRUNCATED_STREAM`).
- **Cohort 12 Verification State:** All **`12 / 12`** remaining videos (`VN_NEG_03`, `VN_NEG_42`–`VN_NEG_47`, `VN_NEG_49`–`VN_NEG_53`) are currently **`PROBED_OPENCV_OK_UNVERIFIED_EOF`** (`0/12` full-stream EOF-verified) and **`PENDING_HUMAN_REVIEW`** (`0/12` human-verified).

### 5.3 Exact Exposure Shortfall Reconciliation (`VERIFIED` Arithmetic, Gate `BLOCKED`)

| Metric | Worksheet Duration | Live `ffmpeg.exe` Duration | Gate Status |
| :--- | ---: | ---: | :--- |
| Target Validation Negative Exposure (`MT1`/`Gate`) | `18,000.00 s` (`5.0000 h`) | `18,000.00 s` (`5.0000 h`) | Required |
| All 13 Listed Val Negatives (incl. excluded `VN_NEG_48`) | `5,329.73 s` (`1.4805 h`) | `5,329.70 s` (`1.4805 h`) | Not admissible (`VN_NEG_48` truncated) |
| Cohort 12 (excl. `VN_NEG_48`) | **`5,048.23 s` (`1.4023 h`)** | **`5,048.19 s` (`1.4023 h`)** | `0/12` EOF-verified, `0/12` human-verified |
| **Current Verified Admissible Exposure** | **`0.00 s` (`0.0000 h`)** | **`0.00 s` (`0.0000 h`)** | **BLOCKED (`5.0000 h` current shortfall)** |
| **Projected Shortfall AFTER 100% Cohort 12 Verification** | **`12,951.77 s` (`3.5977 h`)** | **`12,951.81 s` (`3.5977 h`)** | **BLOCKED (Confirms ~3.60 h shortfall)** |

### 5.4 Remaining Validation Gate Protocol Blockers (Beyond Data & Human Review)
1. Approved signer trust root & signed human-review attestation policy not yet integrated (`APPROVED_TRUST_ROOT_AND_REVIEW_SIGNATURE_POLICY_NOT_INTEGRATED`).
2. Signed eligible negative-exposure intervals ledger not yet generated.
3. Physical split/checkpoint lineage receipt binding Validation inference to verified files not yet executed.
4. Run-bound inference coverage receipt covering 100% of verified Validation cohorts not yet executed.

---

## 6. Concrete Action Plan for Human Reviewers & Project Owner

### A. For Human Reviewers (`Reviewer 1`, `Reviewer 2`, `Adjudicator`)
1. **M0 Error Catalog Review (`60` candidates):**
   - `Reviewer 1` fills `reviewer_1_blind_worksheet.csv`; `Reviewer 2` (`reviewer_2_id != reviewer_1_id`) independently fills `reviewer_2_blind_worksheet.csv` without seeing Reviewer 1's labels or model predictions.
   - Start with **`P1` (`ERR_006` on `VN_NEG_03`, `val`)**, then `P2` (`40` `train` non-tuning rows), and keep `P3` (`19` `test` rows) strictly isolated as audit-only.
   - **Mandatory video inspection:** Open `source_video_path` and view the full `[context_window_start_sec, context_window_end_sec]` (±5 s around `pts_seconds`) — especially on the 14 `ffmpeg -ss` drifted cases (`VN_NEG_31`, `VN_NEG_30`, `VN_NEG_11`, `VN_NEG_08`).
   - Merge completed blind sheets into `adjudication_master_template.csv` and have an independent `Adjudicator` resolve every `disagreement_flag = TRUE`.
2. **Validation Positive Events (`5` events):**
   - After Project Owner resolves the `VN_POS_07.mp4` / `VN_POS_08.mp4` duration/offset mismatch, `annotator_02` performs blind onset/offset verification on all 5 events in `validation_gt_review_worksheet.csv`.
3. **Validation Negative Cohort 12 (`12` videos, `1.4023 h`):**
   - Perform independent dual-human content review confirming 0 fire/smoke contamination across all 12 videos (after full-stream EOF verification passes).

### B. For Project Owner (Mai Quốc Việt / Lê Minh Thiên)
1. **Resolve `VN_POS_07.mp4` & `VN_POS_08.mp4` Offset > EOF Anomaly** before `annotator_02` review (confirm source video lineage vs `annotator_01` timestamps).
2. **Install `ffprobe`** (if strict `ffprobe` CLI audit is required by policy) and run full-stream EOF decode verification (`PASS_NORMAL_EOF`) on Cohort 12 (keeping `VN_NEG_48` permanently excluded).
3. **Acquire `>= 12,951.77 s` (`>= 3.60 h`) of additional independent Validation negative surveillance videos** (real-world nuisance scenes, zero SHA/video overlap with `train`/`test`, face/plate blurring before any data publication, no self-ignited fire).
4. **Complete Gate Protocol Bindings:** Integrate signer trust root, generate signed review attestations and eligible intervals ledger, and only after `Validation Gate = PASS` and `phase_3_eligible = true` proceed to Phase 3 (OP tuning / ablation / MT3).
5. **Git Branch Sync:** Note that local `fix-4` is not pushed to `origin` and live `origin/main` has advanced to `a829ced69072afc1dc66171016bc53e725fa9771`; coordinate selective integration before merging.

---

## 7. Commands, Exit Codes, Logs & Environment Limitations

- **Log File:** `runs/week6_human_review_audit_20261206_ebf22804/run.log`
- **SHA-256 Manifest:** `runs/week6_human_review_audit_20261206_ebf22804/artifact_sha256.txt`
- **Environment:** Windows (PowerShell 5.1), Python `.venv/Scripts/python.exe`, OpenCV `cv2`, `.venv/Scripts/ffmpeg.exe`.
- **Environment Limitations:**
  - `ffprobe` binary is absent on host -> `ffprobe` direct verification is **`NOT VERIFIED`**.
  - Sandbox blocks outbound DNS to `github.com` (`git ls-remote` Exit `1` in sandbox, Exit `0` outside sandbox).
  - H.264 stream warning `[h264] mmco: unref short failure` observed during random-access seeks.
- **Key Commands & Exit Codes:**
  1. `git ls-remote --heads origin` (sandboxed): Exit `1` (`Could not resolve host: github.com`); retried unsandboxed: Exit `0`.
  2. `git status` / `git rev-parse HEAD` / `git diff --check`: Exit `0`.
  3. Steps 2–4 verification & blind worksheet builder (`run_human_review_and_gate_audit.py`): Steps 2, 3, and 4 completed and persisted all JSON/CSV outputs; script exited `1` on Step 5 due to CSV header name `target_label` vs `label`.
  4. Standalone Step 5 audit (`step5_validation_blocker_audit.py` using exact schema columns `target_label`, `annotator_01_id`, `annotator_02_id`): Exit `0`.
  5. Positive MP4 duration cross-check (`cv2` + `.venv/Scripts/ffmpeg.exe -i`): Exit `0` (surfaced `VN_POS_07.mp4` and `VN_POS_08.mp4` offset > EOF anomaly).
  6. Final SHA-256 generation, independent verification (`0` mismatches), and Git invariant re-verification: Exit `0` (recorded in `run.log` and `artifact_sha256.txt`).
