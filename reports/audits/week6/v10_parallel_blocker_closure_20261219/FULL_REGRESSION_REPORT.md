# Task A — Full Regression Closure Report (V10.0)

- **Source Commit:** `a6d94e4850a2b7b98f7b62ae86b2fe81dfd2e102`
- **Branch:** `week6/technical-closure-20261208`
- **Environment:** Windows 10/11 (`10.0.26300`), Python `3.10.11` (`.venv`), `pytest`, isolated `YOLO_CONFIG_DIR` & `LOCALAPPDATA`, non-elevated Windows sandbox token.
- **Command:**
  `.\.venv\Scripts\python.exe -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short tests --basetemp <TEMP>\firewatch-v10-full-<uuid>`
- **Raw Log & Exit Code:** `raw/FULL_REGRESSION.log`, `raw/FULL_REGRESSION.exit` (`exit 1`, duration `392.18s`, pytest wall time `388.21s`).
- **Trạng thái Task A:** `PARTIAL` (đã triệt tiêu **100%** `587/587` lỗi setup `WinError 3` của Codex; `1.277 passed, 0 errors, 81 subtests passed`; `6 failed` còn lại hoàn toàn do quyền OS/sandbox Windows không có `SeCreateSymbolicLinkPrivilege` và chặn `os.link` trong `%TEMP%`, **0 lỗi hồi quy mã nguồn**).

## 1. Root Cause của 587 lỗi `WinError 3` trong `FULL.log` của Codex

- **Nguyên nhân gốc (lỗi môi trường, không phải lỗi mã nguồn):** Script `full-native.ps1` của Codex truyền `--basetemp D:\DACN_NCKH\.tools\geometry149-full-<uuid>` trong khi thư mục cha `D:\DACN_NCKH\.tools` chưa tồn tại. `pathlib.Path.mkdir()` của pytest không tạo thư mục cha, gây `FileNotFoundError: [WinError 3]` ở 587 test dùng fixture `tmp_path`.
- **Xác minh khắc phục:** Khi cấp thư mục cha tồn tại hợp lệ (`%TEMP%\firewatch-v10-full-<uuid>`), số lỗi setup (`ERROR`) giảm từ **`587` xuống `0`**.

## 2. Phân loại kết quả Full Regression (`1.277 passed, 0 errors, 6 failed, 17 skipped, 81 subtests passed`)

| Phân loại | Số lượng | Chi tiết & Nguyên nhân gốc | Có phải hồi quy code? |
| --- | :---: | --- | :---: |
| **PASSED** | `1.277` (+ `81` subtests) | Toàn bộ unit, integration, D-Fire Geometry149, export parity/safety, ablation guard, Gate fail-closed, event eval, camera manager, API, Telegram đạt 100% | Không |
| **ERROR** | `0` | Giảm từ `587` (`WinError 3`) xuống `0` | Không |
| **FAILED — Windows Symlink Privilege** | `5` | `tests/test_validation_gate.py` (5 ca symlink): `OSError: [WinError 1314] A required privilege is not held by the client`. Các test này cố tình `pytest.fail` (fail-closed) khi host không có quyền tạo symlink. Đã được chứng minh PASS khi chạy bằng token có quyền symlink trong `v9_2_5_final_closure`. | **Không** (hạn chế quyền OS Windows không nâng quyền) |
| **FAILED — Sandbox `os.link`** | `1` | `tests/test_week6_v7_candidate.py::TestV7Candidate::test_pins_and_atomic_no_replace`: `PermissionError: [WinError 5]` tại `os.link(scratch, path)` trong `%TEMP%` do Windows sandbox chặn tạo hardlink. | **Không** (hạn chế Windows sandbox) |
| **SKIPPED (lý do hợp lệ)** | `17` | `6` `GT_DFIRE_BROWSER` (đã PASS `6/6` ở `BROWSER_SUITE.log`), `4` `GT_STUDIO_BROWSER`, `2` `git clone` bị sandbox MSYS chặn, `1` `test_week6_cohort.py` symlink `WinError 1314`, `1` `test_week7_integration.py` RTSP 4-cam opt-in, `3` `test_week7_performance.py` hardware opt-in. | Hợp lệ |

Không có test nào bị sửa để che lỗi, không bỏ assertion và không thêm `@skip` tùy tiện.
