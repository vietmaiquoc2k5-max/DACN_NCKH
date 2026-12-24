# Task 1 — Regression Closure Report (2026-12-24)

**Final Run:** `1,690 passed, 0 failed, 0 errors, 15 skipped, 4 deselected, 1 warning, 92 subtests passed` in `662.47 s` (`exit 0`)  
**Raw Log:** `reports/audits/antigravity_v2_technical_closure/logs/full_regression_v2.log`

## 1. Closed Failures (4 Real Fixes)

| # | Failure | Root Cause | Fix Applied | Verification |
|---|---|---|---|---|
| 1 | `TestDFireReview.test_atomic_batch_preserves_drafts_and_rolls_back` (`MemoryError`) | Windows host had only `3.56 / 24.88 GB` free commit charge while `StudioCase.setUp()` hashed `self.negative` 79× redundantly per test and `test_dashboard_system.py` retained PyTorch/CUDA `best.pt` after test 1 | Computed `neg_sha` once in `tests/gt_studio_fixtures.py`; added explicit `try...finally` model/CUDA cleanup in `tests/test_dashboard_system.py` (real `best.pt` retained) | `PASS` in isolated 5× run (`RSS 376.1→376.7 MiB`, `Handles 459` const) and in full 1,690-test suite (`exit 0`) |
| 2 | `test_voice_v1.py::test_tc38_39_scientific_artifacts` (SHA-256 mismatch) | `configs/runtime/week7_baseline_provisional.json` lacked an LF rule in `.gitattributes`, causing Windows `autocrlf` to write CRLF (`9eb00d47...`) instead of Git LF (`96bf7adf...`) | Pinned `text eol=lf` in `.gitattributes`, restored exact LF bytes, added `tests/test_byte_integrity_gitattributes.py` (3 tests) | `PASS` (expected hash `96bf7adf...` unchanged) |
| 3 | `test_week6_m0_catalog_rebuild.py::test_10_manifest_and_artifacts_have_verified_sha256` | `reports/audits/week6/WEEK6_M0_ERROR_CATALOG_REBUILD.md` was removed during `origin/main` cleanup while its test and `artifact_sha256.txt` remained active | Restored verbatim from Git blob `e44d85e4` (`7,704` bytes, exact SHA-256 `534b9a57...`) and pinned `text eol=lf` in `.gitattributes` | `PASS` (10/10 in `test_week6_m0_catalog_rebuild.py`) |
| 4 | `test_voice_v1.py::test_tc34_multi_caption` (caught on `origin/main@862c2b74`) | Commit `ac92d04b` removed `with_summary()` from `src/telegram_alerts.py`, breaking Voice V1 multi-floor summary captions | Restored `with_summary()` for non-Level-2 events while keeping Level-2 (`AUTO`/`HUMAN`) isolated to the event's own floor | `PASS` across `test_voice_v1.py`, `test_telegram_event_floor.py`, `test_two_level_integration.py` |

## 2. Disposition of All 15 Skipped Tests (Zero Hidden Failures)

| Count | Test File(s) | Exact Skip Reason |
|---:|---|---|
| 12 | `test_dfire_v9_2_review.py` (6), `test_gt_studio_v61_browser.py` (3), `test_gt_studio_review_statement.py` (1), `test_week6_official_event_workflow.py` (1), `test_week6_v7_browser.py` (1) | Opt-in Playwright browser acceptance job (`GT_STUDIO_BROWSER` not set) |
| 1 | `test_firewatch_v2_optimization.py:232` | Opt-in `FIREWATCH_ONNX_MODEL_PATH` not set in environment |
| 1 | `test_week6_detector_backends.py:458` | Optional `openvino` Python package not installed in main `.venv` |
| 1 | `test_two_level_integration.py:225` | Requires isolated dummy audio device |
