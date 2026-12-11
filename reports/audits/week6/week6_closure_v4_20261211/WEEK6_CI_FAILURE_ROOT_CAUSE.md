# WEEK 6 CI & BROAD SUITE FAILURE ROOT CAUSE ANALYSIS (`week6_closure_v4_20261211`)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208`
- **Base HEAD kiểm tra CI:** `a65b343af9a7a49b19f704722a5311d8784461c3` (sau V3)
- **GitHub Actions CI Green Runs đã xác minh trực tiếp:**
  - Run `48692018959` (`3960ab8d`): `completed / success` (Steps 1–19 `success`)
  - Run `48693141798` (`a65b343a`): `completed / success` (Steps 1–19 `success`, gồm Step 6, Step 7, Step 8, Step 9)

---

## 1. Tóm tắt nguyên nhân gốc khiến CI trước V3 fail & cách đã đóng

| Sự cố CI | Run fail | Nguyên nhân gốc | Cách sửa đã xác minh | Kết quả CI sau sửa |
|---|---|---|---|---|
| **Step 8 fail** | `48544234546` (`6106ca68`) | `tests/test_webcam_capture.py::test_webcam_skips_backend_that_only_returns_black_frames` gọi `preferred_backend="CAP_DSHOW"` mà không ghim `src.camera_manager.os.name = "nt"` khi chạy trên Ubuntu runner | Ghim `monkeypatch.setattr("src.camera_manager.os.name", "nt")` trong test Windows fallback, giữ nguyên nhánh POSIX | Step 8 **`success`** (`48684941593` → `48693141798`) |
| **Step 9 fail** | `48684941593`, `48688280045`, `48690788459` | `tests/test_week6_gate_fail_closed.py::gate_env` trỏ `ValidationGateAuditor` vào `ROOT/datasets/negative_videos/*.mp4` (file bị gitignore không có trên runner) + 1 lỗi khóa `relative_path` vs `file_path` + edge-case FFmpeg 6.x (`trailing_dur`, `-fps_mode passthrough`, `stream_start_time_sec > 0`) | Cô lập `isolated_repo/datasets/negative_videos/*.mp4` trong `tmp_path`, sửa `row["file_path"]`, và vá FFmpeg 6.x EOF parity | Step 9 **`success`** (`48692018959` & `48693141798`, `122/122` → V4 `123/123`) |

---

## 2. Phân tích đầy đủ 11 lỗi Broad Suite (`tests/test_validation_gate.py`)

- **Lệnh xác minh:** `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v -rs --tb=long tests/test_validation_gate.py` → `11 failed, 200 passed in 48.09s` (`rc = 1`, log `v4_validation_gate.log`)
- **Full Broad Suite sau sửa cuối V4:** `1,059 passed, 11 failed, 7 skipped, 4 deselected, 81 subtests passed in 485.66s` (`rc = 1`, log `v4_broad_suite.log`)
- **Phân loại chung:** **`BLOCKED_ENVIRONMENT`** (`5` ca **Permission / Windows symlink privilege** + `6` ca **Windows NTFS open-handle locking**). Không phải lỗi production logic và không phải lỗi test; các test cố tình gọi `pytest.fail(...)` fail-closed để không giả mạo PASS trên host không thực thi được OS invariant. **Không xóa, không skip, không hạ assertion.**

| # | Test Node ID (`tests/test_validation_gate.py`) | Mã lỗi hệ điều hành quan sát | Phân loại gốc | Có phải product/test defect? |
|---:|---|---|---|---|
| 1 | `TestValidationGateAuditor::test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]` | `OSError: [WinError 1314] A required privilege is not held by the client` | Permission / Windows symlink privilege | Không (fail-closed đúng thiết kế) |
| 2 | `TestValidationGateAuditor::test_symlink_resolution_is_checked_against_approved_root[symlink-escape]` | `OSError: [WinError 1314] A required privilege is not held by the client` | Permission / Windows symlink privilege | Không |
| 3 | `TestValidationGateAuditor::test_symlink_loop_is_invalid_path` | `OSError: [WinError 1314] A required privilege is not held by the client` | Permission / Windows symlink privilege | Không |
| 4 | `TestValidationGateAuditor::test_symlink_swap_to_outside_between_resolve_and_open_fails_closed` | `OSError: [WinError 1314] A required privilege is not held by the client` | Permission / Windows symlink privilege | Không |
| 5 | `TestValidationGateAuditor::test_relative_symlink_escape_is_invalid_path` | `OSError: [WinError 1314] A required privilege is not held by the client` | Permission / Windows symlink privilege | Không |
| 6 | `TestValidationGateAuditor::test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_replace-FILE_CHANGED_DURING_READ]` | `PermissionError: [WinError 5] Access is denied` | Environment incompatibility (Windows open-handle lock) | Không (invariants đã được cover thêm bằng mocked tests pass) |
| 7 | `TestValidationGateAuditor::test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_unlink-MISSING_FILE]` | `PermissionError: [WinError 32] The process cannot access the file because it is being used by another process` | Environment incompatibility (Windows open-handle lock) | Không |
| 8 | `TestValidationGateAuditor::test_directory_rename_race_before_open_and_during_read[during_read_move_out-MISSING_FILE]` | `PermissionError: [WinError 5] Access is denied` | Environment incompatibility (Windows open-handle directory lock) | Không |
| 9 | `TestValidationGateAuditor::test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_rename_before_first_byte]` | `PermissionError: [WinError 5] Access is denied` | Environment incompatibility (Windows open-handle directory lock) | Không |
| 10 | `TestValidationGateAuditor::test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w4_rename_mid_chunk]` | `PermissionError: [WinError 5] Access is denied` | Environment incompatibility (Windows open-handle directory lock) | Không |
| 11 | `TestValidationGateAuditor::test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_w4_double_rename_out_and_back]` | `PermissionError: [WinError 5] Access is denied` | Environment incompatibility (Windows open-handle directory lock) | Không |
