# Regression & CI Report (P1.4)

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Source Commit SHA:** `634563bfda03fab08ad61f78ff5e038177b9d67f`
- **Environment:** Windows 10 (`10.0.26300`), Python `3.10.11`, `torch 2.5.1+cu121`, `ultralytics 8.4.190`, `opencv-python 5.0.0`, `pytest 9.2.0` (`fastapi`, `onnx`, `onnxruntime`, `openvino`, `tensorrt` absent from default `.venv`)
- **Overall Engineering Regression Status:** **`PARTIAL / PASS_WITH_ENV_SKIPS`** (`0` failures across `1,061` non-hardware/non-external/non-stability/non-private tests; `16` environment/OS skips on Windows + missing `fastapi`; live Linux CI run on `634563bf` already **`success`**, whereas `main` run `48039929536` failed due to unmerged webcam Linux fix)

## 1. Test Suites Executed Live on `634563bf`

| Suite | Command | Exit Code | Duration | Counts | Raw Log Path & SHA-256 |
|---|---|---:|---:|---|---|
| **Targeted Week 6 Regression (10 files)** | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -ra --basetemp D:\...\pytest_tmp_targeted tests/test_negative_video_audit.py tests/test_week6_m0_catalog_rebuild.py tests/test_week6_gate_fail_closed.py tests/test_week6_manifest_hash_parity.py tests/test_week6_ablation_execution_guard.py tests/test_week6_export_evidence.py tests/test_week6_export_safety.py tests/test_onnx_cpu_backend.py tests/test_validation_gate.py tests/test_webcam_capture.py` | **`0`** | `112.48s` (`wall 115.52s`) | **`313 passed, 11 skipped, 0 failed`** | `logs\targeted_regression.log`<br>`49B202EC9198E6D3B6067577F3C73D1206ED18FF4273CD6D688E684C5422ED21` |
| **Exact CI Step 7 Suite (7 files)** | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs --basetemp D:\...\pytest_tmp_ci tests/test_inference_admission.py tests/test_detector_accounting.py tests/test_onnx_cpu_backend.py tests/test_webcam_capture.py tests/test_week7_camera.py tests/test_week7_api.py tests/test_week6_infrastructure.py` | **`0`** | `25.22s` (`wall 28.92s`) | **`53 passed, 1 skipped, 0 failed`** | `logs\ci_step7_regression.log`<br>`EACB329670008EF8802E13C42F83DAD96C5D16AE03B7631C7CAE2BE6302B23A7` |
| **Full Non-Hardware Regression Suite** | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -ra -m "not hardware and not external_service and not stability and not private_catalog" --basetemp D:\...\pytest_tmp_full` | **`0`** | `553.92s` (`wall 560.93s`) | **`1,061 passed, 16 skipped, 14 deselected, 83 subtests passed, 0 failed`** | `logs\full_regression.log`<br>`F5E716836C58EE6C257600D99D96971E85DF15169F9A502C9CFA7FF1822DD257` |

## 2. Breakdown of All 16 Skips & 14 Deselected Tests (Full Regression)
- **`4` Optional Dependency Skips (`fastapi` missing in `.venv`):**
  - `tests\test_telegram_reconnect.py:6`
  - `tests\test_week7_api.py:17`
  - `tests\test_week7_security.py:20`
  - `tests\test_week7_telegram_management.py:22`
- **`6` Windows Privilege Skips (`WinError 1314`, Native Symlink Privilege Denied):**
  - `5` in `tests\test_validation_gate.py:75`
  - `1` in `tests\test_week6_cohort.py:222`
- **`6` Windows Open-Handle Filesystem Mutation Skips (`WinError 5` & `WinError 32`):**
  - `5` `WinError 5` + `1` `WinError 32` in `tests\test_validation_gate.py:84`
- **`14` Deselected Tests:** excluded by `-m "not hardware and not external_service and not stability and not private_catalog"`.

## 3. GitHub Actions CI Reconciliation
- **`main` (`46999230`), Run `48039929536` (`ubuntu-latest`):** `conclusion = failure` at `Run Pytest Suite (Scheduler, Detector, ONNX, Camera, API)` because `main` lacks Linux `tests/test_webcam_capture.py` / `src/camera_manager.py` fixes (`f6cfc893`/`9aa21e6e`).
- **`fix/week6-eof-auditor-closure-20261208` (`634563bf`), Run `48517860650` (`ubuntu-latest`):** `conclusion = success`.
- Because `16` Windows/optional-dep skips exist locally (plus `14` marker-deselected tests), this run is reported transparently as **`PARTIAL` (local zero failures, Linux/full-env clean re-verification still needed once `fastapi` & symlink privileges are enabled)**.
