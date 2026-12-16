# V4 regression evidence

Windows, Python 3.10.11, Streamlit 1.65.0, pytest 9.2.0, OpenCV 5.0.0. Commands ran with `-B --noconftest -p no:cacheprovider`. Review tests used isolated media and SQLite. Cohort integration generated temporary synthetic keys.

| Run | Result | Exit | Elapsed | Evidence |
|---|---|---:|---:|---|
| Final targeted Studio, M0, negative exposure, validator and Phase 3 guard | PASS, 110 passed | 0 | 140.99 s | [Command](targeted_final_execution.json), [log](targeted_final_pytest.log) |
| Full `tests` in sandbox | FAIL, 1,187 passed, 5 failed, 6 skipped, 20 setup errors, 81 subtests passed, 1 warning | 1 | 355.39 s | [Command](full_execution.json), [log](full_pytest.log) |
| Cohort fixture outside sandbox | 19 passed, 1 skipped | 0 | 7.80 s | [Command](cohort_retry_execution.json), [log](cohort_retry_pytest.log) |
| Earlier targeted run before adding the M0 interface test | 109 passed | 0 | 113.91 s | [Command](targeted_execution.json), [log](targeted_pytest.log) |
| Final Git whitespace check | PASS, CRLF normalization warnings | 0 | — | [Commands](COMMAND_LOG.txt) |

The five full-run failures occurred at Windows symlink creation (WinError 1314). The 20 cohort setup errors occurred when the sandboxed OpenSSH fixture's key generation returned 255. The fixture retry recovered 19 cases outside the sandbox and skipped the one case that needs the unavailable symlink privilege. Native symlink coverage still requires a Windows environment with that privilege. All suite results remain separately recorded.

The final target exercises draft revisions and UI refresh, reviewer separation, history preservation, hash/path checks, HOLD submission lock, negative and positive Studio continuity, validator fail-closed behavior and Phase 3 guards. The independent 60-row archive check and 17-case handoff are forensic evidence separately recorded in CSV. No combined full-suite PASS is claimed. Tests did not establish official GT acceptance, actual human consensus, admissible exposure or a scientific Phase 3 result.
