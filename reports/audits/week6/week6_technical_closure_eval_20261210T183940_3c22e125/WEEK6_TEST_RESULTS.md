# WEEK 6 TEST & REGRESSION RESULTS — `week6/technical-closure-20261208`

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Audited Branch / HEAD:** `week6/technical-closure-20261208` @ `3c22e125d2786d1590feb8918c1c9d0e1740ff29`

---

## 1. Bằng chứng Test đã commit trên `week6/technical-closure-20261208` (`3c22e125`)

Nguồn gốc trực tiếp từ [week6_full_regression_receipt_20261208.json](../../../deliverables/week6/week6_full_regression_receipt_20261208.json) (`run_id = week6_regression_20261208_r1`, `git_sha = ed2acb5f14935511f0f4db0a6da7caf0979d067b`, Windows 10 Python 3.10.11):

| Suite | Command | Exit Code | Counts (Pass / Fail / Skip / Deselect) | Trạng thái | Ghi chú & Nguyên nhân |
|---|---|---:|---|---|---|
| `week6_and_core_targeted` | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -ra -q tests/test_week6_gate_fail_closed.py tests/test_week6_failure_catalog_validator.py tests/test_week6_event_metrics.py tests/test_week6_ablation_execution_guard.py tests/test_week6_manifest_hash_parity.py tests/test_week6_infrastructure.py tests/test_temporal_verifier_bytetrack.py tests/test_camera_tracker_isolation.py tests/test_week7_camera.py tests/test_week7_database.py` | **0** | `110 passed / 0 failed / 0 skipped` | **PASS** *(Targeted)* | Elapsed `34.54s`, raw log SHA `055ea3dae0e57086c1039d2253ebe5dce0157a5b80f3b8dc9a1e397456a1cd6b` |
| `broad_full_suite` | `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -v -ra --tb=short -m "not hardware and not external_service and not stability"` | **1** | `1,030 passed / 11 failed / 5 skipped / 4 deselected` | **FAIL / PARTIAL** | 11 nodeids fail ở `tests/test_validation_gate.py` do Windows từ chối symlink privilege & open-handle rename (`c55e9237...`) |

---

## 2. Hosted GitHub CI Runs liên quan (Verified từ `WEEK6_COMPLETE_CLOSURE_AUDIT_V4_20261210.md`)

| Ref / Commit SHA | CI Run ID | Kết luận | Chi tiết |
|---|---|---|---|
| `46999230...` (`origin/main`) | `48039929536` | **FAIL** (exit 1) | 2 unittest steps pass; pytest step exit `1` (raw logs API trả HTTP 403) |
| `e1a48f2a...` (`audit/week6-human-review-20261206`) | `48022561350` | **FAIL** (exit 1) | Pytest step exit `1` |
| `3c22e125...` (`week6/technical-closure-20261208`) | Không có run theo exact SHA | **NOT_VERIFIED** | Chưa có hosted Linux CI run gắn trực tiếp với `3c22e125` |

---

## 3. Đối chiếu kết quả tham chiếu trên nhánh anh em `fix/week6-eof-auditor-closure-20261208` *(KHÔNG phải code của `3c22e125`)*

- Trên nhánh `fix/week6-eof-auditor-closure-20261208` (`634563bf` / `1ded2028`), các bản vá `43492525` + `68ed5b9d` + `eb813a6c` + `dba26bed` + `f6cfc893` (chưa có trên `3c22e125`) đạt:
  - Targeted (`10` files): `313 passed / 11 skipped`, exit `0`
  - CI Step 7 (`7` files): `53 passed / 1 skipped`, exit `0` (skip thiếu `fastapi`)
  - Broad `-m "not hardware and not external_service and not stability and not private_catalog"`: `1,061 passed / 0 failed / 16 skipped / 14 deselected / 83 subtests passed`, exit `0`
- **Lưu ý quan trọng:** Các kết quả xanh trên `fix/week6` **không được phép** gán cho `week6/technical-closure-20261208` (`3c22e125`) chừng nào `3c22e125` chưa được cập nhật/tích hợp hợp lệ. Vì phiên này chạm STOP CONDITION trên nhánh, không chạy lại pytest sửa code trên `3c22e125`.
