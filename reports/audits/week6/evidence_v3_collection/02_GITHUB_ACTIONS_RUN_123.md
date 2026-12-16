# GitHub Actions run #123

**VERIFIED** by GitHub Actions run/job metadata and check annotations. Workflow `CI - Test Suite & Video Audit Integrity`, run `49502051768`, attempt 1, event `push`, branch `week6/technical-closure-20261208`, head `e3c72f72dbc5347bc789cca8e3f80099751637c9`. Status `completed`, conclusion `failure`. Start 15/12/2026 15:54:29 UTC+7, final update 15:59:09 UTC+7. [Run](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49502051768)

| Job | ID | Runner label | Status / conclusion | Time, UTC+7 |
| --- | --- | --- | --- | --- |
| `test` | `152394705438` | `ubuntu-latest` | completed / failure | 15:54:31–15:59:09 |
| `windows-week6` | `152394704926` | `windows-2022` | completed / failure | 15:54:32–15:57:53 |

### Ubuntu job steps

Every listed step had status `completed`. [Ubuntu job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49502051768/job/152394705438)

| # | Step | Conclusion |
| --- | --- | --- |
| 1 | Set up job | success |
| 2 | Checkout code | success |
| 3 | Set up Python 3.10 | success |
| 4 | Install FFmpeg | success |
| 5 | Install dependencies | success |
| 6 | Run Video Audit & Poisson CI Unit Tests | success |
| 7 | Run Temporal Verifier & Event Eval Unit Tests | success |
| 8 | Run Pytest Suite (Scheduler, Detector, ONNX, Camera, API) | success |
| 9 | Run Week 6 EOF, Parity, and Guard Suite | success |
| 10 | Run Week 6 Validation Gate and Collector EOF pytest suites | failure |
| 11 | Upload Ubuntu Week 6 pytest evidence | success |
| 21 | Post Set up Python 3.10 | skipped |
| 22 | Post Checkout code | success |
| 23 | Complete job | success |

### Windows job steps

Every listed step had status `completed`. [Windows job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49502051768/job/152394704926)

| # | Step | Conclusion |
| --- | --- | --- |
| 1 | Set up job | success |
| 2 | Run actions/checkout@v4 | success |
| 3 | Run actions/setup-python@v5 | success |
| 4 | Install and verify Windows test dependencies | success |
| 5 | Verify Windows symlink capability | success |
| 6 | Run Windows Validation Gate, Collector EOF, and G1–G5 regression | failure |
| 7 | Upload Windows Week 6 pytest evidence | success |
| 13 | Post Run actions/setup-python@v5 | skipped |
| 14 | Post Run actions/checkout@v4 | success |
| 15 | Complete job | success |

**VERIFIED** Windows step 5 completed successfully. In the pinned script, the step exit comes from the Python canary which creates a symlink, reads it and checks the payload. This supports probe success on this hosted runner, rather than reproducing local WinError 1314 at the probe. The probe's raw log and printed process evidence are **NOT_AVAILABLE**. Windows regression step 6 was executed and failed. Python 3.10 is the configured version. Image build, exact Python patch version, FFmpeg/FFprobe version strings and package versions are **NOT_VERIFIED**; the prerequisite step that checks both tools succeeded.

### Invocation, exit codes and artifact access

The following are the **VERIFIED committed invocations** for steps 10 and 6 respectively. Expanded runner command transcripts are **NOT_AVAILABLE**. [Pinned CI source](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e3c72f72dbc5347bc789cca8e3f80099751637c9/.github/workflows/ci.yml#L52)

```bash
python -B -m pytest --noconftest -p no:cacheprovider -v -ra --tb=short --junitxml="$RUNNER_TEMP/week6-ubuntu.xml" tests/test_validation_gate.py tests/test_week6_collector_eof.py 2>&1 | tee "$RUNNER_TEMP/week6-ubuntu.log"
```

```powershell
python -B -m pytest --noconftest -p no:cacheprovider -v -ra --tb=short "--junitxml=$env:RUNNER_TEMP/week6-windows.xml" tests/test_validation_gate.py tests/test_week6_collector_eof.py tests/test_video_audit_v2.py tests/test_negative_video_audit.py tests/test_negative_video_ingestion_pipeline.py tests/test_week6_gate_fail_closed.py tests/test_week6_human_review_package.py tests/test_week6_ablation_execution_guard.py tests/test_week6_event_metrics.py tests/test_week6_failure_catalog_validator.py -k 'not benchmark_provenance and not backend_output_parity and not image_runner_rejects_event_axes_after_authorization and not dry_run_resume' 2>&1 | Tee-Object -FilePath "$env:RUNNER_TEMP/week6-windows.log"
```

| What can be verified | Ubuntu | Windows |
| --- | --- | --- |
| Failed process annotation | **VERIFIED** `Process completed with exit code 1.`, check path `.github`, annotation line 291. | **VERIFIED** same message, annotation line 529. |
| Exact independent `pytest exit code:` output | **NOT_AVAILABLE**. Source propagates pytest nonzero, otherwise tee status. | **NOT_AVAILABLE**. Source captures and exits with `$LASTEXITCODE` after the pytest pipeline. |
| Step execution versus pytest case execution | Step executed, exit failure. Both modules are command arguments. Actual test-node collection/execution **NOT_VERIFIED**. | Step executed, exit failure. Both modules are command arguments. Actual test-node collection/execution **NOT_VERIFIED**. |
| Collected / passed / failed / skipped / deselected | **NOT_AVAILABLE** | **NOT_AVAILABLE** |
| Pytest output and JUnit | Archive metadata confirms [week6-ubuntu-pytest](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/actions/artifacts/16860421581); [ZIP download API](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/actions/artifacts/16860421581/zip) returned 401. | Archive metadata confirms [week6-windows-pytest](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/actions/artifacts/16859768577); [ZIP download API](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/actions/artifacts/16859768577/zip) returned 401. |

Job and run log APIs returned **403**. Public job HTML returned **200**, but the public step-log URLs advertised there replied **404** for the tested steps. Browser artifact URLs requested anonymously also replied **404**. Raw CI log and JUnit are therefore **NOT_AVAILABLE in this session**. Archive objects are listed as unexpired. Upload success proves completion of the upload step, and archive membership or individual test outcomes require reading the bytes.

**Workflow source review.** Push triggers are `main`, `master` and the Week 6 branch; PR targets are `main` and `master`. Ubuntu installs FFmpeg with apt, then Python test/project dependencies, including the optional requirements file when present. Windows uses read-only repository permissions, a 25-minute timeout, installs FFmpeg through Chocolatey if missing, checks both FFmpeg and FFprobe, and installs pytest, NumPy, OpenCV headless, SciPy and PyYAML. The V3 pytest/upload steps are conditional on dependency success and no cancellation. A failed symlink probe does not suppress Windows pytest if dependencies succeeded. There is no `continue-on-error` and no `if: always()` in these steps. Upload uses `actions/upload-artifact@v4`. Post-Python cleanup was skipped in both jobs; no evidence links that post-step to a pytest skip.

The checks API also returned a Node.js 20 deprecation warning for the actions. The warning is separate from the exit-1 annotation. No CI node failure is assigned from these annotations.
