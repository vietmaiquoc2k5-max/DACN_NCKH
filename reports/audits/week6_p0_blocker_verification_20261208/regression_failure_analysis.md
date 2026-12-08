# TASK E.1 — RAW REGRESSION FAILURE ANALYSIS (`P0_20261208_234019`)

- **Clean Source Continuity:** `git diff --stat ed2acb5f..0651856e -- src/ scripts/ tests/` = **EMPTY** (`0` code/test files changed since regression receipt commit `ed2acb5f`).

---

## 1. Raw Logs Verified Directly by SHA-256 (`week6_full_regression_receipt_20261208.json`)

| Suite | Receipt `git_sha` & `run_id` | Raw Log File & Verified SHA-256 | Exact Command & Exit Code | Raw Observed Summary | Status |
|---|---|---|---|---|---|
| **Negative Video Audit Tests (Re-Run Live)** | `e4cfd5a0` / `0651856e` (`week6_final_closure_20261208_225642`) | `reports/audits/week6_final_closure_20261208/logs/pytest_negative_video_audit.log` | `python -B -m pytest -p no:cacheprovider -v d:\DACN_NCKH\tests\test_negative_video_audit.py` -> **`exit 0`** | **`26 passed in 17.92s`** (`0 failed, 0 skipped`) | **`PASS`** |
| **Week 6 & Core Targeted (10 files)** | `ed2acb5f14935511f0f4db0a6da7caf0979d067b` (`week6_regression_20261208_r1`) | `targeted_regression.log` SHA `055EA3DAE0E57086C1039D2253EBE5DCE0157A5B80F3B8DC9A1E397456A1CD6B` | `python -B -m pytest -ra -q tests/test_week6_gate_fail_closed.py ... tests/test_week7_database.py` -> **`exit 0`** | **`110 passed in 32.56s`** (`0 failed, 0 skipped`) | **`PASS`** |
| **Broad Full Suite** | `ed2acb5f14935511f0f4db0a6da7caf0979d067b` (`week6_regression_20261208_r1`) | `broad_regression.log` SHA `C55E92372E8815952459259955E08C9437D04CB03C70B7CE82A861AABBF4BB89` | `python -B -m pytest -v -ra --tb=short -m "not hardware and not external_service and not stability"` -> **`exit 1`** | **`11 failed, 1030 passed, 5 skipped, 4 deselected, 83 subtests passed in 285.20s`** | **`PARTIAL` (`FAIL` exit 1)** |

*Note on Skip Breakdown in `broad_regression.log` (`5 skipped`):** `4` skipped via `pytest.importorskip("fastapi")` (`test_telegram_reconnect.py:6`, `test_week7_api.py:17`, `test_week7_security.py:20`, `test_week7_telegram_management.py:22`) + `1` skipped in `test_week6_cohort.py:222` (`WinError 1314` symlink privilege).*

---

## 2. Exact Breakdown of All 11 Broad Regression Failures (`tests/test_validation_gate.py`)

All `11 / 11` failures belong to the SEC-F1 Windows OS security-race suite in `tests/test_validation_gate.py` (intentionally fail-closed — does NOT fake `PASS` on non-privileged Windows hosts):

| # | Test NodeID & Line (`broad_regression.log`) | Raw Windows Exception Class | Root Cause | Remediation Path |
|---:|---|---|---|---|
| 1 | `test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]` (`L1490-1492`) | **`WinError 1314`** (`privilege not held`) | Symlink creation requires Windows Developer Mode or SeCreateSymbolicLinkPrivilege | Run on POSIX Linux CI (`ubuntu-latest`) |
| 2 | `test_symlink_resolution_is_checked_against_approved_root[symlink-escape]` (`L1490-1492`) | **`WinError 1314`** | Same as above | Same as above |
| 3 | `test_symlink_loop_is_invalid_path` (`L1502-1504`) | **`WinError 1314`** | Same as above | Same as above |
| 4 | `test_symlink_swap_to_outside_between_resolve_and_open_fails_closed` (`L1536`) | **`WinError 1314`** | Same as above | Same as above |
| 5 | `test_relative_symlink_escape_is_invalid_path` (`L2389-2391`) | **`WinError 1314`** | Same as above | Same as above |
| 6 | `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_replace-FILE_CHANGED_DURING_READ]` (`L1808`) | **`WinError 5`** (`Access is denied`) | Windows NTFS blocks `os.replace` onto a file held open by another reader handle | Verify atomic-open invariants on POSIX Linux CI |
| 7 | `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_unlink-MISSING_FILE]` (`L1808`) | **`WinError 32`** (`used by another process`) | Windows NTFS sharing lock blocks `os.unlink` while handle is open | Same as above |
| 8 | `test_directory_rename_race_before_open_and_during_read[during_read_move_out-MISSING_FILE]` (`L2523`) | **`WinError 5`** (`Access is denied`) | Windows locks open handle's parent directory against `rename`/`move` | Same as above |
| 9 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_rename_before_first_byte]` (`L2681`) | **`WinError 5`** | Same Windows NTFS open-handle parent directory lock | Same as above |
| 10 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w4_rename_mid_chunk]` (`L2681`) | **`WinError 5`** | Same as above | Same as above |
| 11 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_w4_double_rename_out_and_back]` (`L2681`) | **`WinError 5`** | Same as above | Same as above |

- **Totals by OS Error:** `5 × WinError 1314` (symlink privilege) + `5 × WinError 5` (directory/replace open-handle lock) + `1 × WinError 32` (sharing violation on `os.unlink`) = **`11 / 11` SEC-F1 Windows OS checks**.
- **CI Drift Note:** `.github/workflows/ci.yml` on `origin/main` has not integrated `tests/test_validation_gate.py` blob `fbb40d34` from `week6/technical-closure-20261208`.
