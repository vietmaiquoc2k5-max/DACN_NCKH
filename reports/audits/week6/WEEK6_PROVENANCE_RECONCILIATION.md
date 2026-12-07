# FIREWATCH — WEEK 6 P0: M0 / STRATEGY C PROVENANCE RECONCILIATION REPORT

- **Run ID:** `week6_provenance_reconciliation_20261206_ebf22804`
- **Date (UTC):** `2026-12-06`
- **Repository:** `D:\DACN_NCKH` (`https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git`)
- **Audited Local Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123` (`feat(week6): add cohort preflight, event metrics, and model input checks`)
- **Live Remote `origin/main` (`git ls-remote --heads origin`, exit `0`):** **`a829ced69072afc1dc66171016bc53e725fa9771`** *(note: local tracking ref `origin/main` is at `a00f0eae...`; remote `main` has advanced; `refs/heads/fix-4` does NOT exist on `origin`)*
- **Git & Data Immutability Invariant:** **`VERIFIED_INTACT`** (`0` commits/pushes/merges/rebases; `39` staged files `b3c7bf51...`, `2` `MM` files, and all `15` audited source files have identical BEFORE/AFTER SHA-256 hashes; `0` changes to GT, split, manifests, checkpoints, OP, or `reviewer_status`).

---

## 1. Executive Verdict (Strictly Separated Statuses)

| Dimension | Status | Verified Evidence |
| :--- | :---: | :--- |
| **Technical Provenance Reconciliation (`60/60` candidates)** | **`VERIFIED_TECHNICAL`** | **60/60** candidates (`ERR_001..ERR_060`) mathematically bound 1-to-1 to raw Week 4 events in `temporal_confirmed_events.json` (`pipeline_b2_events`), `error_pts_raw.json` (60/60), `run_manifest.json` (`run_20261111_233035_neg_full`), `60/60` readable unique JPEGs (`0` duplicate SHA-256s), and `17/17` source MP4 SHA-256s (`0` mismatches). |
| **Actual Producer Checkpoint** | **`VERIFIED_TECHNICAL` (Baseline M0)** | **Baseline M0** (`runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt`, SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, saved `2026-10-28T00:55:42`). |
| **Human Review & ≥ 50 Verified Error Quota** | **`PENDING_HUMAN_REVIEW` / `BLOCKED`** | **`0 / 60` human-verified** (`PENDING_REVIEW = 60`, `UNASSIGNED = 60`, `0` FN candidates). **NOT** claimed as 50 verified errors. |
| **Catalog Checkpoint Governance Decision** | **`UNRESOLVED` / `BLOCKED`** | Legacy `data/error_cases_catalog.csv` and `runs/audits/week6/error_review_manifest.csv` still carry misattributed Strategy C SHA (`356a288f...`); owner must decide whether to regenerate corrected M0-bound review manifest or run fresh Strategy C inference after Gate unblocks. |
| **Scientific Validation Gate** | **`BLOCKED`** | `phase_3_eligible = false`, OP `PROVISIONAL / UNLOCKED`. |

---

## 2. Proven Forensic Chain of the 60/60 Conflict (File, Line & Timestamp Proof)

1. **Actual Inference Producer (`run_20261111_233035_neg_full`):**
   - Receipt: `runs/benchmarks/week4_full_inference/run_20261111_233035_neg_full/run_manifest.json` (`created_at: 2026-11-12T00:00:34.195501`, `source_code_base_commit: 256065e7e54c35c335e6953d0bc373829ac94997`, `full_git_sha: 62785d7b4cdd1b499c99abbd016ecedf6fa1ee35`).
   - Recorded checkpoint: **`runs\detect\runs\benchmarks\yolov8n_seed42\weights\best.pt`** (`checkpoint_sha256: f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, **Baseline M0**).
   - Recorded config (`inference_config.json`): `sample_fps=5.0`, `conf_thresh=0.25`, `eval_conf_thresh=0.35`, `window_n=8`, `confirm_k=3`, `cooldown_sec=5.0`, `feature_threshold=0.02`, `max_event_gap_sec=2.0`.
   - Raw events (`temporal_confirmed_events.json`, `pipeline_b2_events`, 421 events total): All **`60/60`** candidates in `error_candidates_coordinator.csv` (`archive_event_indices`) match exact `video_id`, `label`, `start_sec`, and `confidence` in `temporal_confirmed_events.json`.
2. **Chronological Impossibility of Strategy C Producing These Events:**
   - **Baseline M0 (`f3631798...`)** was saved on **`2026-10-28T00:55:42`**.
   - **Week 4 negative full inference (`run_20261111_233035_neg_full`)** completed on **`2026-11-12T00:00:34`**.
   - **Strategy C (`356a288f...`)** was NOT trained/saved until **`2026-11-17T02:26:23+07:00`** — **5 days AFTER** `run_20261111_233035_neg_full` completed!
   - Full recursive scan of every `run_manifest.json` under `runs/` returned **`[]` (0 runs)** referencing Strategy C's SHA-256 (`356a288f...`).
3. **Exact Code Defect That Created the Misattribution (Commit `5392b319`):**
   - Verified via `git show 5392b319:scripts/extract_week6_error_cases.py`: commit `5392b319` (`feat: add week 6 experiment protocol, audit scripts, and error case catalog`) pointed `--input-events` default to Week 4 M0's `run_20261111_233035_neg_full/temporal_confirmed_events.json`, **but hardcoded `--model-sha256` default = `'356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df'` (Strategy C)**!
   - That wrote `356a288f...` into all 60 rows of `data/error_cases_catalog.csv`.
   - `scripts/prepare_week6_error_review.py` (L72, L107) copied `model_sha256` verbatim into `runs/audits/week6/error_review_manifest.csv` (`checkpoint_sha256 = 356a288f...`) and extracted raw frames (`cv2.CAP_PROP_POS_FRAMES`, L88, with no bbox overlays).
   - Commit `1589253b` later patched `scripts/extract_week6_error_cases.py` (L36–44) to enforce `run_manifest.json` matching (`MODEL_PROVENANCE_MISMATCH`), **but did not regenerate the legacy CSVs**, leaving all 60 rows misattributed.

---

## 3. Conflict Taxonomy Breakdown (`60 / 60` Candidates)

Raw data: `runs/week6_provenance_reconciliation_20261206_ebf22804/conflict_summary.json` & `candidate_reconciliation.csv`.

| Conflict Category | Count | Finding & Evidence |
| :--- | :---: | :--- |
| **Different Checkpoint (Misattribution)** | **`60`** | Actual = Baseline M0 (`f3631798...`); Legacy Manifest/Catalog Claim = Strategy C (`356a288f...`) from commit `5392b319` hardcoded CLI default. |
| **Different Class Mapping** | `0` | Both M0 and Strategy C use identical `{0: 'smoke', 1: 'fire'}` (verified via `torch.load` in `checkpoint_lineage.csv`). |
| **Different Preprocessing / NMS** | `0` | Both checkpoints trained/configured at `imgsz=640`, `NMS iou=0.70`; preview frames are raw unboxed frames from source MP4s. |
| **Different Confidence Threshold** | `0` | Week 4 `inference_config.json` (`eval_conf_thresh=0.35`, `K=3`, `N=8`, `feat=0.02`, `cooldown=5.0s`) matches `week6_protocol.yaml` provisional OP. |
| **Different Frame / Source Video** | `0` | `17/17` source MP4 SHA-256s match `data/negative_videos_manifest.json` and `error_candidates_coordinator.csv`; `60/60` PTS receipts verified in `error_pts_raw.json`; `60/60` unique readable JPEGs (`0` duplicate SHAs). |
| **Missing Provenance** | `0` | All 60 candidates have full raw event index, run manifest, commit SHA, PTS ticks, and media SHA-256. |
| **Insufficient Evidence** | `0` | Every candidate's producer checkpoint is unambiguously established as Baseline M0. |

---

## 4. Checkpoint Lineage Comparison (`M0` vs. `Strategy C`)

Full table: `runs/week6_provenance_reconciliation_20261206_ebf22804/checkpoint_lineage.csv`.

| Field | Baseline M0 (`yolov8n_seed42/weights/best.pt`) | Strategy C (`strategy_c_best.pt`) |
| :--- | :--- | :--- |
| **SHA-256** | `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` | `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df` |
| **Size (Bytes)** | `6,247,332` | `6,223,523` |
| **Saved Date** | `2026-10-28T00:55:42` | `2026-11-17T02:26:23+07:00` |
| **Architecture & Class Map** | `YOLOv8n`, `{0: 'smoke', 1: 'fire'}` | `YOLOv8n`, `{0: 'smoke', 1: 'fire'}` |
| **Training Config** | `imgsz=640`, `epochs=50`, `seed=42`, `freeze=None` (D-Fire) | `imgsz=640`, `epochs=30`, `seed=42`, `freeze=10` (VN + 20% D-Fire Replay) |
| **Full Neg-Video Inference Run?** | **YES** (`run_20261111_233035_neg_full`, 79 videos / 421 B2 events) | **NO** (`0` `run_manifest.json` runs under `runs/`) |

---

## 5. Human Review Priority Queue & Required Owner Decisions (No AI GT Labels)

Full prioritized queue: `runs/week6_provenance_reconciliation_20261206_ebf22804/human_review_queue.csv` (`reviewer_status = PENDING_REVIEW` preserved on all 60 rows; zero AI GT labels assigned).

| Priority Tier | Split at Archive | Count | Policy & Review Guidance |
| :--- | :---: | :---: | :--- |
| **`P1_VALIDATION_SPLIT`** | `val` | **1** (`ERR_006` on `VN_NEG_03`) | Review FIRST: safe for Week 6 Validation analysis without Test leakage. |
| **`P2_TRAIN_SPLIT_NON_TUNING`** | `train` | **40** | Review SECOND (sorted by peak confidence desc): characterizes M0 domain false alarms across training negative videos. |
| **`P3_TEST_HOLDOUT_AUDIT_ONLY_NO_TUNING`** | `test` | **19** | Review LAST & keep **strictly segregated**: hold-out diagnostic audit ONLY — **NEVER** use to tune thresholds or OP. |

### Required Owner Actions
1. **Decide Target Checkpoint for Week 6 Error Analysis:**
   - **Path 1 (Keep Existing 60 M0 Candidates):** Authorize generating a new, immutable M0-attributed error catalog (`checkpoint_sha256 = f3631798...`) via `scripts/extract_week6_error_cases.py --output-csv <new_path>` (never overwriting historical artifacts) and have 2 independent human reviewers review `human_review_queue.csv` by inspecting the source MP4 at `pts_seconds`.
   - **Path 2 (Strategy C Error Analysis):** After the Scientific Validation Gate unblocks, run Strategy C (`356a288f...`) inference on Validation videos, extract Strategy C failure candidates (both FP and FN) with Strategy C's `run_manifest.json`, and conduct dual-human review.
2. **Add False Negative (FN) Candidates:** All 60 existing candidates are from negative videos (`0` FN). After positive Validation GT (`5/5` events) is cross-verified by `annotator_02`, add FN candidates from positive videos so error taxonomy covers both FP and FN.
3. **Sync Remote `origin/main` (`a829ced6...`):** Note that live `origin/main` has moved past `a00f0eae...` to `a829ced69072afc1dc66171016bc53e725fa9771`; inspect the new commits on `main` before any future integration.
