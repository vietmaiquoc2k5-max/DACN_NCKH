# WEEK 6 TEST & REGRESSION RESULTS — `week6/technical-closure-20261208` (V2 AFTER FIXES)

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208` (`base HEAD: 70a2e95061e698d8353ce966ba4d4173efcc0aad`)
- **Python / OS:** `Python 3.10.11`, `Windows-10-10.0.26300-SP0`, `pytest 9.2.0`, `torch 2.5.1+cu121`, `cv2 5.0.0`, `ultralytics` installed (`onnx`/`onnxruntime`/`openvino`/`tensorrt`/`fastapi` absent in default `.venv`)

---

## 1. Bảng đối chiếu Trước vs Sau khi sửa kỹ thuật (Tất cả đều chạy live & lưu log ngoài repo)

| Suite | Command | Exit Code (Sau sửa) | Kết quả Trước (`70a2e950`) | Kết quả Sau sửa | Trạng thái | Log Path |
|---|---|---:|---|---|---|---|
| **EOF Auditor Hardened Suite** | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -ra --basetemp D:\FireWatch_Audit\week6_closure_v2_70a2e950\tmp_eof_final tests/test_negative_video_audit.py` | **0** | `26 passed` (`13.88s`) | **`48 passed`** (`26.40s`) | **PASS** | `D:\FireWatch_Audit\week6_closure_v2_70a2e950\logs\final_eof_tests.log` |
| **Unittest Audit & Poisson CI** | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m unittest tests/test_video_audit_and_consistency.py tests/test_poisson_ci.py -v` | **0** | *(CI Step 5)* | **`66 tests OK`** (`15.48s`) | **PASS** | Captured stdout (`task-13129.log`) |
| **Targeted Week 6, Camera, ONNX, Parity & Ablation** | `... pytest -p no:cacheprovider -v -ra --tb=short tests\test_week6_*.py tests\test_negative_video_audit.py tests\test_webcam_capture.py tests\test_webcam_capture_regression.py tests\test_inference_admission.py tests\test_detector_accounting.py tests\test_onnx_cpu_backend.py tests\test_week7_camera.py tests\test_week7_api.py` | **0** | `182 passed, 1 skipped` (tập Week 6 cũ) + `45 passed, 1 skipped` (CI Step 7) | **`232 passed, 2 skipped`** (`78.76s`; skips: missing `fastapi` + `WinError 1314`) | **PASS** *(Env skips)* | `D:\FireWatch_Audit\week6_closure_v2_70a2e950\logs\final_week6_targeted.log` |
| **Full Non-Hardware Broad Suite** | `... pytest -p no:cacheprovider -v -ra --tb=short -m "not hardware and not external_service and not stability"` | **1** | `1,030 passed, 11 failed, 5 skipped, 4 deselected` (`329.71s`) | **`1,057 passed, 11 failed, 5 skipped, 4 deselected, 83 subtests passed`** (`377.00s`) | **PARTIAL (`11` Windows `BLOCKED_ENVIRONMENT`)** | `D:\FireWatch_Audit\week6_closure_v2_70a2e950\logs\final_broad_suite.log` |
| **Ablation Guards & Dry-Run** | `... -m scripts.run_week6_ablation --dry-run` / `--split test` / `--gate-result ... --phase3-approved` | `0` / `1` / `1` | Same | Dry-run `9` runs (`exit 0`); từ chối `--split test` (`exit 1`); từ chối Gate `BLOCKED` (`exit 1`) | **PASS** *(Guard)* | `D:\FireWatch_Audit\week6_closure_v2_70a2e950\ablation_dryrun\ablation_results.json` |
| **Validation Gate Audit** | `... -m scripts.validate_week6_gate --output-dir D:\FireWatch_Audit\week6_closure_v2_70a2e950\gate` | **0** | Same | `validation_gate_status=BLOCKED`, `phase_3_eligible=false`, `0/5` pos, `0/13` neg, `0.0/5.0h` | **PASS** *(Script)* / **BLOCKED** *(Gate)* | `D:\FireWatch_Audit\week6_closure_v2_70a2e950\gate\validation_gate_result.json` |
| **Error Catalog Validator** | `... -m scripts.week6.validate_failure_catalog --manifest runs\week6_m0_error_catalog_20261206_ebf22804\human_review_manifest.csv ...` | **0** | Same | `VALID_INTEGRITY`, `acceptance_status=BLOCKED`, `60/60` ảnh, `0/50` verified, `0` violations | **PASS** *(Integrity)* / **BLOCKED** *(Review)* | `D:\FireWatch_Audit\week6_closure_v2_70a2e950\catalog_check.json` |
| **Live Export & Benchmark Runner** | `... -m scripts.week6.run_export_parity_and_bench --work-dir D:\FireWatch_Audit\...\export_bench --duration 2.0 --repeats 1` | **0** | *(Crash `relative_to(ROOT)` nếu out-of-repo)* | Wrote `live_export_receipt.json` (`BLOCKED_ENVIRONMENT` exit `3` cho ORT/OV/TRT) & `live_bench_receipt.json` (`6` rows PyTorch CUDA/CPU) | **PASS** *(Runner)* / **BLOCKED_ENVIRONMENT** *(Export deps)* | `D:\FireWatch_Audit\week6_closure_v2_70a2e950\live_export_receipt.json` |

---

## 2. Phân loại chính xác `11` Failed Tests trong Broad Suite (`BLOCKED_ENVIRONMENT`)

Theo nguyên tắc không xóa/skip test để che lỗi, `11` thất bại trong `tests/test_validation_gate.py` được giữ nguyên trong suite và phân loại là **`BLOCKED_ENVIRONMENT`**:
- **5 ca `[WinError 1314] A required privilege is not held by the client`:** `test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]`, `[symlink-escape]`, `test_symlink_loop_is_invalid_path`, `test_symlink_swap_to_outside_between_resolve_and_open_fails_closed`, `test_relative_symlink_escape_is_invalid_path` *(Windows không bật Developer Mode / `SeCreateSymbolicLinkPrivilege`)*.
- **6 ca `[WinError 5] Access is denied` (Windows mandatory open-handle directory/file lock):** `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_replace-...]`, `[os_unlink-...]`, `test_directory_rename_race_before_open_and_during_read[...]`, `test_directory_rename_w3_w4_...` (3 ca).
- **Ghi chú CI Linux:** `.github/workflows/ci.yml` đã thêm nhánh `week6/technical-closure-20261208` và step chạy 9 file test Week 6 cốt lõi; 11 ca symlink/open-handle sẽ thực thi bản địa trên Linux runner khi push. *(Lưu ý: `python -m unittest discover tests -p "test_*.py"` toàn bộ thư mục bị treo/lỗi quyền khi import `Ultralytics\settings.json` / Streamlit `ScriptRunContext` trong chế độ không tương tác; CI Step 5 `unittest test_video_audit_and_consistency.py test_poisson_ci.py` chạy `66/66 OK` trong `15.48s`).*
