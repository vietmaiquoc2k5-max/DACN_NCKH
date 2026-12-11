# WEEK 6 TEST & REGRESSION RESULTS — `week6/technical-closure-20261208` (V3 CLOSURE)

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208` *(Base `6106ca68`, Đợt 1 `34da117c` -> GH Actions Run `48684941593` Step 8 `success` / Step 9 `failure`)*
- **Python / OS:** `Python 3.10.11`, `Windows-10-10.0.26300-SP0`, `pytest 9.2.0`, `torch 2.5.1+cu121`, `cv2 5.0.0`, `ultralytics` (`onnx 1.17.0` / `onnxruntime 1.20.1` / `openvino 2024.6.0` nạp từ vendored `export_deps` khi chạy parity/bench; `tensorrt` / `fastapi` chưa cài)

---

## 1. Bảng kết quả kiểm thử Live V3 trên mã nguồn sau sửa

| Suite | Command | Exit Code | Kết quả sau sửa V3 | Trạng thái | Log / Receipt Path |
|---|---|---:|---|---|---|
| **Webcam + Week 7 Camera Suite** | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs tests/test_webcam_capture.py tests/test_webcam_capture_regression.py tests/test_week7_camera.py` | **0** | **`27 passed`** (`13.71s`) | **PASS** *(Local)* | `D:\FireWatch_Audit\week6_closure_v3_6106ca68\cam_tests.log` |
| **CI Step 6 Unittest (`Audit + Poisson CI`)** | `.\.venv\Scripts\python.exe -B -m unittest tests/test_video_audit_and_consistency.py tests/test_poisson_ci.py -v` | **0** | **`66 tests OK`** (`46.858s`) | **PASS** *(Local + GH Actions `48688280045` Step 6 `success`)* | `D:\FireWatch_Audit\week6_closure_v3_6106ca68\v3_ci_step6_final2.log` |
| **CI Step 8 (`Scheduler, Detector, ONNX, Camera, API, Infra`)** | `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs tests/test_inference_admission.py tests/test_detector_accounting.py tests/test_onnx_cpu_backend.py tests/test_webcam_capture.py tests/test_week7_camera.py tests/test_week7_api.py tests/test_week6_infrastructure.py` | **0** | **`45 passed, 1 skipped`** (`9.32s`; skip: missing `fastapi`) | **PASS** *(Local + GH Actions `48684941593` & `48688280045` Step 8 `success`)* | `D:\FireWatch_Audit\week6_closure_v3_6106ca68\v3_ci_step8_final2.log` |
| **CI Step 9 (`Week 6 EOF, Parity & Guards`)** | `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs tests/test_negative_video_audit.py tests/test_webcam_capture_regression.py tests/test_week6_export_parity_unit.py tests/test_week6_export_safety.py tests/test_week6_gate_fail_closed.py tests/test_week6_failure_catalog_validator.py tests/test_week6_event_metrics.py tests/test_week6_ablation_execution_guard.py tests/test_week6_manifest_hash_parity.py` | **0** | **`122 passed`** (`43.36s`) | **PASS** *(Local sau khi cô lập `test_week6_gate_fail_closed.py`; chờ xác nhận CI mới)* | `D:\FireWatch_Audit\week6_closure_v3_6106ca68\v3_ci_step9_final3.log` |
| **Targeted Week 6 Full** | `tests/test_negative_video_audit.py`, `test_webcam_capture*.py`, `15 x test_week6_*.py`, `test_inference_admission.py`, `test_detector_accounting.py`, `test_onnx_cpu_backend.py`, `test_week7_{camera,api}.py` | **0*** | **`233 passed, 2 skipped`** (`86.00s`; skips: `fastapi` + `WinError 1314`; `test_week7_{camera,api}` verify lại `rc=0`) | **PASS** *(Local)* | `D:\FireWatch_Audit\week6_closure_v3_6106ca68\v3_targeted_final.log` |
| **Full Non-Hardware Broad Suite** | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs --tb=short -m "not hardware and not external_service and not stability"` | **1** | **`1,058 passed, 11 failed, 7 skipped, 4 deselected, 81 subtests passed`** (`508.30s`) | **PARTIAL** *(`11` fails Windows `BLOCKED_ENVIRONMENT`)* | `D:\FireWatch_Audit\week6_closure_v3_6106ca68\v3_broad_suite.log` |
| **Export & Benchmark Live (`export_deps`)** | `$env:PYTHONPATH='...;...\export_deps'; ... -m scripts.week6.run_export_parity_and_bench ... --duration 4.0 --repeats 1 --include-batched` | **0** | Export `B=1` & `B=4` ORT CPU + OV CPU `48/48` `PARITY_VERIFIED`; Bench `20` rows | **PASS** *(CPU parity & runner)* | `D:\FireWatch_Audit\week6_closure_v3_6106ca68\v3_export_receipt.json` |
| **Gate / Catalog / Ablation Dry-Run** | `validate_week6_gate.py`, `validate_failure_catalog.py`, `run_week6_ablation.py --dry-run` | `0` / `0` / `0` | Gate `BLOCKED` (`0/5`, `0/13`, `0.0/5.0h`); Catalog `VALID_INTEGRITY`/`BLOCKED` (`0/50`); Ablation `9` runs dry-run | **PASS** *(Guards)* / **BLOCKED** *(Science)* | `D:\FireWatch_Audit\week6_closure_v3_6106ca68\` |

---

## 2. Phân loại chính xác `11` Failed & `7` Skipped trong Broad Suite
- **`11` Failed (`tests/test_validation_gate.py` — giữ nguyên không xóa/skip, phân loại `BLOCKED_ENVIRONMENT`):**
  - `5` ca `[WinError 1314]`: `test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]`, `[symlink-escape]`, `test_symlink_loop_is_invalid_path`, `test_symlink_swap_to_outside_between_resolve_and_open_fails_closed`, `test_relative_symlink_escape_is_invalid_path`.
  - `6` ca `[WinError 5]`: `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_replace-...]`, `[os_unlink-...]`, `test_directory_rename_race_before_open_and_during_read[...]`, và 3 ca `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[...]`.
- **`7` Skipped hợp lệ theo môi trường:** `4` ca thiếu `fastapi` (`test_telegram_reconnect.py`, `test_week7_api.py`, `test_week7_security.py`, `test_week7_telegram_management.py`), `2` ca `tests/test_fix4_evidence_gates.py:25` (`git clone` bị giới hạn bởi sandbox MSYS2 `0xC0000022`), và `1` ca `tests/test_week6_cohort.py:222` (`WinError 1314`).
