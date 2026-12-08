# REGRESSION & INFRASTRUCTURE EVIDENCE AUDIT

- **Audited Commit HEAD:** `e4cfd5a0727d589cbc8ee6b376430c8a1e3cfb7d` (`week6/technical-closure-20261208`)
- **Code Continuity Since Full Regression Receipt (`ed2acb5f`):** `git diff --stat ed2acb5f..e4cfd5a0 -- src/ scripts/ tests/` = **EMPTY (0 files modified)** — all commits between `ed2acb5f` and `e4cfd5a0` (`87f8db30`, `2d277c30`, `b5cb5e3d`, `e4cfd5a0`) are documentation/audit commits only.

---

## 1. Fresh Read-Only Verification Executed in This Audit Session

| Check | Command | Exit Code | Result | Log Location |
|---|---|---:|---|---|
| **Negative Video Technical Audit Suite** | `python -B -m pytest -p no:cacheprovider -v tests/test_negative_video_audit.py` | **`0`** | **`26 passed in 17.92s`** (`0 failed, 0 skipped`) | `logs\pytest_negative_video_audit.log` |
| **Objective C 10-Case EOF Oracle Suite** | `python -B obj_c_eof_validation.py` | **`0`** | Ran 10 real FFmpeg H.264/AAC cases against `NegativeVideoTechnicalAuditor.probe_video_stream`: uncovered `FALSE_NEGATIVE_AUDITOR` on `case10` + `UNKNOWN_EOF` on `case07` + spurious null-muxer stderr on `case05`/`case09` + metadata inflation trap on `case08` | `eof_validation_matrix.csv` |

---

## 2. Committed Clean-SHA Regression Receipts (`D:\DACN_NCKH`)

| Receipt & Branch/SHA | Suite Scope | Exit Code | Counts | Honest Assessment / Limitations |
|---|---|---:|---|---|
| `deliverables/week6/week6_full_regression_receipt_20261208.json` (`week6/technical-closure-20261208`, `ed2acb5f`, `working_tree_clean_before_run: true`) | **Week 6 & Core Targeted (10 files)** | **`0`** | **`110 passed, 0 failed, 0 skipped`** (`34.54s`) | Verified clean SHA (`src/`/`tests/` unchanged through `e4cfd5a0`). |
| Same receipt (`ed2acb5f`) | **Broad Full Suite** (`-m "not hardware and not external_service and not stability"`) | **`1`** | **`1,030 passed, 11 failed, 5 skipped, 4 deselected`** (`288.41s`) | **`11/11` failures are in `tests/test_validation_gate.py` SEC-F1 Windows OS checks** (`WinError 1314` symlink privilege + `WinError 5` Windows open-handle directory rename lock). Tests intentionally do not fake PASS on Windows and require Linux CI verification. |
| `deliverables/week8/validation/FINAL_CI_RECEIPT.json` (`week8` `1fb3ce73`, base `5b0034ae`) | 4 local CI-mirrored suites (`unittest` + `pytest`) | **`0`** | Suite A `66/66`, Suite B `46/47` (1 skip `strategy_c_best.pt`), Suite C `54/54`, Suite D `388/391` (`3` skip) | **Predates** the Windows SEC-F1 tests introduced in `week6/technical-closure-20261208` (`tests/test_validation_gate.py` blob `fbb40d34` vs `main`'s earlier `a0ab6f99`). GitHub Actions `remote_github_actions.total_count = 0` on PR branch. |
| `deliverables/week8/validation/FINAL_RC_REGRESSION_RECEIPT.json` (`1805836e`) | Pre-SEC-F1-upgrade RC suite | **`0`** | Targeted `59/60` (`1` skip); Broad `816 passed, 5 skipped, 4 deselected` | Skips include `datasets/dfire` (3), Windows symlink `test_week6_cohort.py:222` (1), `strategy_c_best.pt` (1). Does not include `tests/test_week6_*` / hardened SEC-F1 checks from `week6/technical-closure-20261208`. |

---

## 3. Infrastructure & Integration Audit Conclusion

- **Regression Verdict:** **`PARTIAL`** — targeted Week 6 & core regression suite is clean (`110/110 PASS` at `ed2acb5f`, source unchanged at `e4cfd5a0`; `26/26 PASS` re-run live on `test_negative_video_audit.py`), while the hardened SEC-F1 symlink/open-handle security tests (`11/11`) fail on non-privileged Windows hosts (`exit_code = 1`) and require POSIX Linux CI execution (`ubuntu-latest`) after selective integration of `week6/technical-closure-20261208` and `origin/main` (`46999230...`).
- **Environment Constraints Observed:** `tensorrt` / `trtexec` / `nvcc`, `onnxruntime-gpu` (`CUDAExecutionProvider`), and `OpenVINO GPU` remain **`BLOCKED_ENVIRONMENT`** (`exit_code = 3`) in `deliverables/week6/week6_export_parity_receipt_20261208.json`.
