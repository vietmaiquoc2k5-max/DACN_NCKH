# FireWatch — Test Results (2026-12-24)

**Source Revision Tested:** `main` @ `a47d2070`  
**Environment:** `D:\DACN_NCKH\.venv` (`Python 3.10.11`, `pytest 9.2.0`, `pip check` exit `0`)

## 1. Executed Test Commands & Exit Codes

| # | Scope | Command | Result | Exit Code | Raw Log |
|---|---|---|---|---:|---|
| 1 | Dependency integrity | `.venv\Scripts\python.exe -m pip check` | `No broken requirements found.` (`PASS`) | `0` | stdout verified |
| 2 | Full non-hardware regression (initial, missing deps) | `.venv\Scripts\python.exe -m pytest -q -ra tests -m "not hardware and not external_service and not stability"` | 3 collection errors (`openpyxl`, `argon2`) — resolved by syncing `requirements.txt` | `2` | overwritten by run #3 |
| 3 | Full non-hardware regression (`main@a47d2070`, post-dep-sync) | `$env:PYTHONPATH='D:\DACN_NCKH;D:\DACN_NCKH\tests'; .venv\Scripts\python.exe -m pytest -q -ra --tb=short tests -m "not hardware and not external_service and not stability" --basetemp="D:\DACN_NCKH\.tools\pytest_tmp_20261224"` | **`1,657 passed, 3 failed, 14 skipped, 4 deselected, 1 warning, 92 subtests passed`** (`569.98 s`) | `1` | `reports/audits/antigravity_continuation_20261224/logs/pytest_main.log` |
| 4 | Targeted re-run of `MemoryError` test | `.venv\Scripts\python.exe -m pytest -v tests/test_dfire_v9_2_review.py -k test_atomic_batch_preserves_drafts_and_rolls_back` | **`1 passed, 31 deselected`** (`7.69 s`, `PASS`) | `0` | stdout verified |
| 5 | Isolated 5× resource-release check (`RSS`, `Private`, `Handles`, `Threads`) | `.venv\Scripts\python.exe .tools\mem_diag.py` | **`5/5 OK`**, `RSS: 376.1→376.7 MiB` (`+0.6 MiB`), `Private: 826.0→826.6 MiB`, `Handles: 459` (const), `Threads: 15` (const) | `0` | `reports/audits/antigravity_continuation_20261224/logs/memory_error_investigation.log` |
| 6 | Combined module run (`test_dashboard_system.py` + `test_dfire_v9_2_review.py`) + OS commit check | `.venv\Scripts\python.exe .tools\mem_prof_pytest.py` | **`31 passed, 6 skipped`** (`34.81 s`, `PASS`); `WIN_COMMIT_LIMIT_GB=24.88`, `FREE_COMMIT_GB=3.56`, `FREE_PHYS_GB=3.95` | `0` | `reports/audits/antigravity_continuation_20261224/logs/memory_error_investigation.log` |
| 7 | Portable `YOLO11s` checkpoint smoke verification | `.venv\Scripts\python.exe -c "from ultralytics import YOLO; ..."` | `NAMES: {0: 'smoke', 1: 'fire'}` + `CPU_SMOKE_OK: 1 GPU_SMOKE_OK: 1` | `0` | stdout verified |

## 2. Root Cause Analysis of the 3 Failures in Run #3

1. **`tests/test_dfire_v9_2_review.py::TestDFireReview::test_atomic_batch_preserves_drafts_and_rolls_back`**
   - **Empirical Evidence (`memory_error_investigation.log`):**
     - Windows OS commit limit (`Win32_OperatingSystem`): `TotalVirtualMemorySize = 24.88 GB`, **`FreeVirtualMemory = 3.56 GB`** (85.7% already committed by host processes), `FreePhysicalMemory = 3.95 GB / 15.31 GB`.
     - Isolated 5× consecutive runs in one process (`64-bit Python 3.10.11`): `5/5 OK`, `RSS 376.1 → 376.7 MiB` (`+0.6 MiB`), `Private 826.0 → 826.6 MiB` (`+0.6 MiB`), `Handles = 459` (constant), `Threads = 15` (constant) — **zero memory, handle, or thread leak**.
     - Combined `test_dashboard_system.py` + `test_dfire_v9_2_review.py` run in one process: **`31 passed, 6 skipped`** (`34.81 s`, `exit 0`).
   - **Verified Root Cause:** Transient Windows OS commit-charge exhaustion during a single-process 1,674-test session on a host with only `3.56 GB` free OS commit charge, NOT a leak in `TestDFireReview` or `ground_truth_studio/integrity_service.py`. Test was NOT skipped or modified.
2. **`tests/test_voice_v1.py::test_tc38_39_scientific_artifacts`**
   - **Cause:** `configs/runtime/week7_baseline_provisional.json` is hashed as raw bytes (`op.read_bytes()`). With LF endings (as stored in Git), SHA-256 is `96bf7adf55e924f0b589a9a438d48c84f09b5e58de19cedc46ed5459f9d680c2` (exact match). On Windows with `core.autocrlf=true`, working-tree bytes contain CRLF (`9eb00d4750e661bb8216726c73b4985a5cf83f23a96ce0b76a15bbd02d3d808a`).
   - **Disposition:** Reported honestly without modifying the test assertion.
3. **`tests/test_week6_m0_catalog_rebuild.py::test_10_manifest_and_artifacts_have_verified_sha256`**
   - **Cause:** Local untracked/ignored `runs/benchmarks/week6_m0_catalog_rebuild/artifact_sha256.txt` checks `reports/audits/week6/WEEK6_M0_ERROR_CATALOG_REBUILD.md`, which exists on `week6/technical-closure-20261208` (`6bde974f`) but not on `main@a47d2070`.
   - **Disposition:** Cross-branch checkout mismatch; reported honestly without modifying the test.

## 3. Historical Reference Regression on `week6/technical-closure-20261208@6bde974f`

Per `6bde974f:docs/week6/execution-20261224/EVIDENCE.json`:
- `WEEK6_POST_IMPORT_REGRESSION.log`: `PASS` (`22 passed`, exit `0`, SHA-256 `59e1fd75...`)
- `WEEK6_PTS_REPLAY_FIXTURE.log`: `PASS` (exit `0`, SHA-256 `f4f8080d...`)
- `WEEK6_REVIEW_ROUTE_APPTEST.log`: `PASS` (exit `0`, SHA-256 `43edabb7...`)
- Earlier full positive-supplement snapshot: `1,393 passed, 20 skipped` (SHA-256 `6504ea0d...`).
