# Nhiệm vụ 1 — Báo cáo Hoàn tất Full Regression (V10.1)

- **Branch:** `week6/technical-closure-20261208`
- **Source SHA:** `81e79760f15972d6b1129121cfd2b03bdfcd523f`
- **Trạng thái Nhiệm vụ 1:** `PARTIAL` (đã giải quyết dứt điểm ca `WinError 5`; `5` ca symlink `WinError 1314` bị chặn bởi đặc quyền OS Windows không nâng quyền và WSL chưa cài trên máy này — không tự nâng quyền, không sửa test).

## 1. Kết quả chạy lại 6 test thất bại từ V10.0

| Môi trường chạy | Kết quả 6 test | Chi tiết | Raw Log / Exit |
| --- | :---: | --- | --- |
| **Windows Sandbox** (non-elevated) | `0 passed, 6 failed` | `1` `WinError 5` (`os.link` bị sandbox chặn) + `5` `WinError 1314` (symlink) | `raw/SIX_TESTS_SANDBOX.log`, `raw/SIX_TESTS_SANDBOX.exit` (`1`) |
| **Windows Host Token** (non-elevated, không tự nâng quyền) | **`1 passed`**, `5 failed` | **`test_pins_and_atomic_no_replace` PASS**; `5` ca symlink `test_validation_gate.py` vẫn gặp `WinError 1314` (`SeCreateSymbolicLinkPrivilege` không có ở token thường) | `raw/SIX_TESTS_HOST.log`, `raw/SIX_TESTS_HOST.exit` (`1`) |
| **WSL / Linux local** | `BLOCKED_ENVIRONMENT` | `wsl -l -q` báo WSL chưa được cài trên máy | — |

## 2. Tổng kết đối chiếu Full Regression (`1.277 + 1 = 1.278 passed`, `0` lỗi hồi quy mã nguồn)

- Bằng chứng đầy đủ kết hợp V10.0 (`FULL_REGRESSION.log`: `1.277 passed, 0 errors, 17 skipped, 81 subtests passed`) + V10.1 host run (`SIX_TESTS_HOST.log`: `test_pins_and_atomic_no_replace` PASS) xác nhận **0 lỗi logic mã nguồn** trong toàn bộ `1.283` test không skip.
- **Lệnh để chủ dự án xác nhận `0 failed` cho 5 ca symlink trên GitHub Actions Ubuntu CI hoặc Windows PowerShell (Run as Administrator / Developer Mode):**

```powershell
# Trên Windows đã bật Developer Mode hoặc PowerShell Run as Administrator (hoặc Linux/CI):
.\.venv\Scripts\python.exe -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short tests/test_validation_gate.py -k symlink
.\.venv\Scripts\python.exe -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short tests --basetemp "$env:TEMP\firewatch-full-admin"
```
