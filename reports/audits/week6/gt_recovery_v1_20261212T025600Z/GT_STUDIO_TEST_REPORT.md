# Ground Truth Studio, BBox QA, EOF & Gate Test Report (`gt_recovery_v1_20261212T025600Z`)

**Status:** **PASS (163 passed, 6 subtests passed, 0 failed, 0 skipped, exit code 0)**

## 1. Execution Provenance

- **Git HEAD:** `b20872ef840af780098cb5658d22fabf24fc4fc2` (`week6/technical-closure-20261208`)
- **Command:**
  ```powershell
  .venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs \
    tests/test_bbox_final_audit.py tests/test_bbox_integrity_recovery.py \
    tests/test_bbox_qa.py tests/test_bbox_resolution.py \
    tests/test_gt_studio_adjudication.py tests/test_gt_studio_annotations.py \
    tests/test_gt_studio_evaluation.py tests/test_gt_studio_independence.py \
    tests/test_gt_studio_independent_rounds.py tests/test_gt_studio_integrity.py \
    tests/test_gt_studio_recovery.py tests/test_gt_studio_ui.py \
    tests/test_gt_studio_video.py tests/test_negative_video_audit.py \
    tests/test_preannotation.py tests/test_preannotation_studio.py \
    tests/test_week6_gate_fail_closed.py
  ```
- **Exit Code:** `0`
- **Duration:** `508.11s` (`0:08:28`)
- **Raw Log:** [raw/gt_studio_and_gate_tests.log](raw/gt_studio_and_gate_tests.log)

## 2. Verified Invariants (17 Suites)

- **Video Playback & VFR PTS (`test_gt_studio_video.py`, `test_preannotation_studio.py`):** Exact ordinal decode, VFR PTS mapping, nonzero MP4 start-time alignment, HTTP Range streaming, SHA mismatch rejection, missing media rejection.
- **Draft/Save/Resume & Concurrency (`test_gt_studio_annotations.py`, `test_gt_studio_ui.py`):** Persistent draft save/resume, multi-process compare-and-swap lock, full Streamlit UI AppTest login → frame nav → mark start/end → save draft → submit → adjudication → export.
- **Reviewer Isolation & Anti-Leakage (`test_gt_studio_independence.py`, `test_gt_studio_independent_rounds.py`):** Single person cannot hold two reviewer roles; Reviewer 02 cannot see Reviewer 01, historical GT, or adjudication; blind re-review creates clean blank draft without double-counting exposure.
- **Export, Backup & Candidate Separation (`test_gt_studio_integrity.py`, `test_gt_studio_recovery.py`, `test_gt_studio_evaluation.py`):** SQLite backup API before migration; external CSV edits block overwrite; exported candidates remain `pending_verification` / `PROVISIONAL`, never promoted to `OFFICIAL_GT`; zero exposure returns `null`/undefined FAR.
- **BBox QA & Quarantine (`test_bbox_*.py`):** Hash-bound bbox validation, empty-label negative approval requirement, quarantine resolution.
- **EOF Auditor & Gate Fail-Closed (`test_negative_video_audit.py`, `test_week6_gate_fail_closed.py`):** Hardened FFmpeg/ffprobe EOF classification (`NORMAL_EOF`, `TRUNCATED_STREAM`, `DECODE_ERROR`, `TIMEOUT`, `UNKNOWN_EOF`), out-of-bounds timestamp block, truncated stream block, zero-exposure undefined FAR block.

*Note: Automated tests validate software invariants using synthetic/controlled fixtures; they are NEVER counted as human review signoff on real dataset videos.*
