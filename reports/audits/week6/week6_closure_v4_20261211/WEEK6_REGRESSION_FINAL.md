# WEEK 6 FULL REGRESSION & TEST VERIFICATION FINAL (`week6_closure_v4_20261211`)

- **Environment:** `Python 3.10.11`, `Windows-10-10.0.26300-SP0`, `pytest 9.2.0`, `torch 2.5.1+cu121`, `cv2 5.0.0`, `ultralytics`.

---

## 1. Bảng kết quả kiểm thử Live sau chỉnh sửa cuối V4

| Suite | Command | Exit Code | Kết quả thực tế | Trạng thái | Log / Evidence |
|---|---|---:|---|---|---|
| **GitHub Actions CI (Ubuntu 24.04)** | `.github/workflows/ci.yml` (`a65b343a` Run `48693141798`) | **0** | Steps 1–19 **`completed success`** (Step 6, 7, 8, 9 xanh) | **PASS** *(trên `a65b343a`; sẽ xác minh lại sau push V4)* | [Run 48693141798](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48693141798) |
| **CI Step 6 (`unittest` Audit + Poisson CI)** | `.\.venv\Scripts\python.exe -B -m unittest tests/test_video_audit_and_consistency.py tests/test_poisson_ci.py -v` | **0** | **`66 tests OK`** (`45.816s`) | **PASS** | `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_ci_step6.log` |
| **CI Step 8 (`Scheduler, Detector, ONNX, Camera, API, Infra`)** | `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs tests/test_inference_admission.py tests/test_detector_accounting.py tests/test_onnx_cpu_backend.py tests/test_webcam_capture.py tests/test_week7_camera.py tests/test_week7_api.py tests/test_week6_infrastructure.py` | **0** | **`45 passed, 1 skipped`** (`13.85s`; skip: missing `fastapi`) | **PASS** | `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_ci_step8.log` |
| **CI Step 9 (`Week 6 EOF, Parity & Guards`)** | `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs tests/test_negative_video_audit.py tests/test_webcam_capture_regression.py tests/test_week6_export_parity_unit.py tests/test_week6_export_safety.py tests/test_week6_gate_fail_closed.py tests/test_week6_failure_catalog_validator.py tests/test_week6_event_metrics.py tests/test_week6_ablation_execution_guard.py tests/test_week6_manifest_hash_parity.py` | **0** | **`123 passed`** (`40.64s`) | **PASS** | `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_ci_step9.log` |
| **Export Parity & Safety Unit Tests** | `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs tests/test_week6_export_parity_unit.py tests/test_week6_export_safety.py` | **0** | **`10 passed`** (`8.34s`) | **PASS** | `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_export_bench.log` |
| **Targeted Week 6 Full (23 test files)** | `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q -rs ...` (23 files Week 6/7/camera/EOF/guard) | **-1073741816*** | **`234 passed, 2 skipped`** (`66.76s`; skips: `fastapi` + `WinError 1314`; `*` teardown handle `0xC0000008` sau khi pytest xong `[100%]`) | **PARTIAL** *(0 assertion fail; Windows teardown exit code)* | `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_targeted.log` |
| **Validation Gate Standalone** | `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs --tb=long tests/test_validation_gate.py` | **1** | **`200 passed, 11 failed`** (`48.09s`; `11` fails `BLOCKED_ENVIRONMENT`) | **PARTIAL** *(Env)* | `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_validation_gate.log` |
| **Full Non-Hardware Broad Suite** | `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs --tb=short -m "not hardware and not external_service and not stability"` | **1** | **`1,059 passed, 11 failed, 7 skipped, 4 deselected, 81 subtests passed`** (`485.66s`) | **PARTIAL** *(`11` fails `BLOCKED_ENVIRONMENT`)* | `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_broad_suite.log` |

## 2. Kiểm tra code quality `src/` (`git diff 3f9ee7d8..HEAD`)
- `src/camera_manager.py`: Chỉ vá OS backend check (`os.name == "nt"` vs POSIX `CAP_ANY`) và `cap.release()` khi khung đen/lỗi; giữ nguyên tracker isolation theo camera và không làm leak worker.
- `src/detector.py`: Bổ sung `getattr(..., None)` an toàn cho `_inference_condition` / `_inference_waiters` (tương thích mock/partial init), giữ nguyên FIFO admission lock & inference timeout.
- `src/config.py`: Fallback `load_dotenv` an toàn khi thiếu `python-dotenv` trong môi trường tối giản.
- `src/week6_event_metrics.py` & `src/week6_ablation_io.py`: Giữ nguyên fail-closed coverage/denominator `None` khi thiếu phơi nhiễm và atomic pointer generation không ghi đè run cũ.
