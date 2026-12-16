# Local V3 pytest results

**VERIFIED** from current read access to the existing `pytest.log` and parsed `junit.xml` for each listed run. No test was invoked during collection. All runs used working directory `D:/DACN_NCKH`. Logs give Python 3.10.11, pytest 9.2.0 and Windows platform. The committed [V3 environment inventory](../G2_P2_IMPLEMENTATION_V3_EVIDENCE.md#4-fresh-execution-log-and-junit) separately reports Windows build 26300, OpenCV 5.0.0, NumPy 2.2.6, PyYAML 6.0.3, FFmpeg/FFprobe 9.1 and absence of SciPy. Those additional versions are **REPORTED** from the review inventory, rather than direct fields in the pytest/JUnit documents.

| Existing local directory, relative to `%TEMP%` | Start to end, 15/12/2026 UTC+7 | Collected / selected | Passed / failed / skipped / deselected | Exit |
| --- | --- | ---: | ---: | ---: |
| `firewatch-v3-baseline-60535a5160414ab281650009de2b1d46` | 15:45:57.925 to 15:46:03.458 | 219 / 6 | 3 / 3 / 0 / 213 | 1 |
| `firewatch-v3-targeted-a283eb69fadc409aab1d7e924d06ff59` | 15:47:13.735 to 15:47:33.465 | 38 / 38 | 38 / 0 / 0 / 0 | 0 |
| `firewatch-v3-lifecycle-9eefd671378b4cae84794eb581291823` | 15:47:13.712 to 15:47:18.788 | 219 / 11 | 11 / 0 / 0 / 208 | 0 |
| `firewatch-v3-direct-9fbdb0a9f511496bab2f808a42e72d19` | 15:47:13.710 to 15:47:33.596 | 231 / 231 | 220 / 11 / 0 / 0 | 1 |
| `firewatch-v3-regression-c9f30dc6efd24b448e9c784527e9bc7b` | 15:47:13.723 to 15:48:01.158 | 436 / 432 | 421 / 11 / 0 / 4 | 1 |

Each directory contains raw `pytest.log` and `junit.xml`. Absolute JUnit argument and command are written on line 3 of each log. The common command and verified selections are below. `<run-dir>` represents the specific existing directory in the table.

```text
.venv/Scripts/python.exe "-B" "-m" "pytest" "--noconftest" "-p" "no:cacheprovider" "-v" "-ra" "--tb=short" "--junitxml=<run-dir>/junit.xml" <selection>

baseline: "tests/test_validation_gate.py" "-k" "media_error_lifecycle or media_fd_cleanup_reports_secondary"
targeted: "tests/test_video_audit_v2.py" "tests/test_week6_collector_eof.py"
lifecycle: "tests/test_validation_gate.py" "-k" "media_error_lifecycle or media_fd_cleanup_reports_secondary or media_verification_releases_handles or threaded_in_place_mutation_during_read or unit_post_read_disappearance or fdopen_ebadf"
direct: "tests/test_validation_gate.py" "tests/test_week6_collector_eof.py"
regression: "tests/test_validation_gate.py" "tests/test_week6_collector_eof.py" "tests/test_video_audit_v2.py" "tests/test_negative_video_audit.py" "tests/test_negative_video_ingestion_pipeline.py" "tests/test_week6_gate_fail_closed.py" "tests/test_week6_human_review_package.py" "tests/test_week6_ablation_execution_guard.py" "tests/test_week6_event_metrics.py" "tests/test_week6_failure_catalog_validator.py" "-k" "not benchmark_provenance and not backend_output_parity and not image_runner_rejects_event_axes_after_authorization and not dry_run_resume"
```

**VERIFIED (local)** targeted XML contains 26 V2 nodes plus 12 collector nodes, all passed. Lifecycle XML contains 11 passed tests listed in [04](04_LIFECYCLE_TEST_EVIDENCE.md). Direct XML contains 208 successful Validation Gate cases, 11 failed Validation Gate cases and 12 successful collector cases. Regression lists exactly the same 11 failures in [03](03_WINDOWS_11_FAILURES.md). Deselect counts come from pytest log collection summaries; deselected cases are not counted as JUnit passes.

**SOURCE_SHA_NOT_VERIFIED.** The raw local pytest logs and JUnit do not record a Git commit, tree or worktree hash at test launch. The linked V3 report identifies the base HEAD `2e28aa0d51efad86e67f7d630b26fcf035f5df25` and describes execution before the V3 commit. The archived tracked implementation patch has the same bytes as the three-file diff committed in `e3c72f72dbc5347bc789cca8e3f80099751637c9` ([01](01_COMMIT_DIFF_AND_SOURCE.md)). This establishes diff equivalence between the saved review artifact and the commit, not a direct checkout or runtime attestation for any local run.
