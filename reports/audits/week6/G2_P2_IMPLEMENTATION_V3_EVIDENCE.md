# FireWatch Week 6 G2/P2 Implementation V3

**G2/P2 `PARTIAL`. Windows P2 `BLOCKED_ENVIRONMENT`. Scientific Gate `BLOCKED`, `phase_3_eligible=false`.** This evidence package is for pre-commit review.

## 1. Source and diff

- Repository `D:/DACN_NCKH`, branch `week6/technical-closure-20261208`.
- Base SHA and HEAD before and after implementation `2e28aa0d51efad86e67f7d630b26fcf035f5df25`. This baseline commit added only the previous audit. Its parent is `3e32771a9ba6e67ecad979f1c3c8ece0cc197432`. Working tree and index were clean at preflight. Live GitHub branch matched the base SHA. [Baseline commit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/2e28aa0d51efad86e67f7d630b26fcf035f5df25)
- No new commit SHA. The SHA-256 for the exact tracked implementation patch, excluding this report, is `3ed6509337fcfad0051695e2251f5ac38069e290b437a56a5997f439e0d3d689`.
- Patch path `C:/Users/Admin/AppData/Local/Temp/firewatch-g2-p2-v3-a2f24815acb5412298a22bec350083e2.patch`. `git apply --reverse --check` verified that it matches the current implementation without changing files.

| File | Diff | Purpose |
| --- | ---: | --- |
| [.github/workflows/ci.yml](../../../.github/workflows/ci.yml) | +98 | Direct pytest coverage on Ubuntu and a Windows job with a native capability probe, pytest exit codes and artifacts. |
| [scripts/validate_week6_gate.py](../../../scripts/validate_week6_gate.py#L305) | +21 / −1 | Close the owned stream once and preserve a primary media verification exception if close also fails. |
| [tests/test_validation_gate.py](../../../tests/test_validation_gate.py#L1850) | +109 | Six new regression cases with real file descriptors and targeted exception injection. |
| This report | New, untracked | Review evidence and acceptance decisions. |

The tracked patch has three files, 228 insertions and one deletion. Source/protected data remain at their existing revisions. No staged changes, commit, push, GT/cohort updates, model work, private-media access or Phase 3 execution.

## 2. Root causes and implementation

**G2-1.** The committed CI workflow ran two explicit pytest lists that omitted Validation Gate and Collector EOF. Its unittest discovery selected TestCase classes, including V2, but did not execute the fixture-based tests in these two pytest modules. The V3 Ubuntu step calls both files directly with pytest, records cwd and SHA, writes a log and JUnit, and propagates the pytest or log-write exit code. Existing test steps remain present. [Ubuntu step](../../../.github/workflows/ci.yml#L52) · [Previous collection audit](G2_P2_BLOCKER_CLOSURE_AUDIT.md#5-ubuntu-ci-provenance-and-coverage)

**G2-2.** Added `windows-week6` using `windows-2022`, Python 3.10, project test dependencies, FFmpeg/FFprobe checks, and a real symlink probe in a temporary directory. WinError 1314 fails the probe as `BLOCKED_ENVIRONMENT` with exit 3. Once dependencies are ready, the regression step still runs if the probe fails and keeps its own exit code. Logs and JUnit are uploaded on failed jobs as well. The extracted canary actually ran on local Windows and returned 3. The Windows GitHub runner and its filesystem behavior are not yet verified. [Windows job](../../../.github/workflows/ci.yml#L73) · [GitHub workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)

**G2-3.** V3 added tests first and reproduced three errors against the original opener/stream lifecycle. When a read or post-read stat exception and a close exception occurred together, implicit stream exit replaced the primary failure used for classification. A close-only error was also passed to the path classifier, which interpreted the injected errno as a path fault. The wrapper now passes the original primary exception to the existing classifier, logs the secondary close error with its traceback, and reports a standalone close failure as `UNREADABLE_FILE` with no digest. Raw-descriptor cleanup continues to preserve its original error. The opener, sharing mode, containment/identity checks and EOF classifier retain their behavior. The wrapper attempts close once. It cannot guarantee descriptor release if the OS close fails before actually releasing the resource.

Tests used a real opened Windows stream. Exception injection covers read, post-read stat, close alone, read plus close, stat plus close and raw-descriptor cleanup. The injected close failure is raised after real close, so tests can independently verify `EBADF`, single close, and the subsequent rename. This is fault-injection evidence on a real handle, with native failure-before-release still `NOT_VERIFIED`. Existing tests exercised normal match/mismatch release, real in-place mutation, injected post-read disappearance and `fdopen` plus `EBADF`. [Wrapper](../../../scripts/validate_week6_gate.py#L305) · [Tests](../../../tests/test_validation_gate.py#L1850)

**G2-4.** All 11 original Windows nodes ran again in the direct and broad runs. Five symlink fixtures still failed at setup with 1314. Six race fixtures still received Windows refusal during the operation they require to succeed while a read handle is open. Case 6 reported sharing violation. The specific native access/sharing cause of each WinError 5 beyond the observed operation and timing is `NOT_VERIFIED`. The test results do not demonstrate a post-return leak. No existing assertion was changed, and no Windows case was skipped or deselected to change the outcome. [Original forensics](G2_P2_BLOCKER_CLOSURE_AUDIT.md#3-forensic-matrix) · [Win32 share semantics](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew) · [Win32 symlink privilege](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-createsymboliclinkw)

## 3. Windows comparison of the 11 baseline failures

Full pytest node prefix `tests/test_validation_gate.py::TestValidationGateAuditor::`. Every row is a test failure both before V3 in the previously recorded run and after V3 in the fresh direct and regression logs. Links below identify the V3 fixture failure point.

| # | Node suffix | Original → fresh WinError | Traceback evidence and classification |
| --- | --- | --- | --- |
| 1 | `test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]` | 1314 → 1314 | Symlink to in-root target denied before verifier. [Setup](../../../tests/test_validation_gate.py#L1499) |
| 2 | `test_symlink_resolution_is_checked_against_approved_root[symlink-escape]` | 1314 → 1314 | Symlink to out-of-root target denied before verifier. [Setup](../../../tests/test_validation_gate.py#L1499) |
| 3 | `test_symlink_loop_is_invalid_path` | 1314 → 1314 | Self-referential symlink creation denied. [Setup](../../../tests/test_validation_gate.py#L1511) |
| 4 | `test_symlink_swap_to_outside_between_resolve_and_open_fails_closed` | 1314 → 1314 | Replacement symlink creation denied in the open hook. [Hook](../../../tests/test_validation_gate.py#L1533) |
| 5 | `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_replace-FILE_CHANGED_DURING_READ]` | 5 → 5 | Replacement denied during hash while leaf is open. [Worker](../../../tests/test_validation_gate.py#L1789) |
| 6 | `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_unlink-MISSING_FILE]` | 32 → 32 | Sharing violation on unlink during hash. [Worker](../../../tests/test_validation_gate.py#L1796) |
| 7 | `test_relative_symlink_escape_is_invalid_path` | 1314 → 1314 | Relative symlink creation denied before verifier. [Setup](../../../tests/test_validation_gate.py#L2526) |
| 8 | `test_directory_rename_race_before_open_and_during_read[during_read_move_out-MISSING_FILE]` | 5 → 5 | Parent move denied while descendant handle is open. [Worker](../../../tests/test_validation_gate.py#L2639) |
| 9 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_rename_before_first_byte]` | 5 → 5 | Parent move denied after open, before first read. [Failure](../../../tests/test_validation_gate.py#L2818) |
| 10 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w4_rename_mid_chunk]` | 5 → 5 | Parent move denied after first chunk. [Failure](../../../tests/test_validation_gate.py#L2818) |
| 11 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_w4_double_rename_out_and_back]` | 5 → 5 | First parent move denied, second move was not reached. [Failure](../../../tests/test_validation_gate.py#L2818) |

## 4. Fresh execution, log and JUnit

All local executions ran from `D:/DACN_NCKH` on Windows build 26300, CPython 3.10.11, pytest 9.2.0, OpenCV 5.0.0, NumPy 2.2.6, PyYAML 6.0.3, FFmpeg/FFprobe 9.1. SciPy was absent locally. Test inputs were synthetic. Each directory below is under `C:/Users/Admin/AppData/Local/Temp/` and contains `pytest.log` and `junit.xml`. The log first lines record working directory, exact command and wall clock.

| Run | 15 Dec 2026, UTC+7 start–end | Collected / selected | Pass / fail / skip / deselect | Exit | Log and JUnit directory |
| --- | --- | ---: | ---: | ---: | --- |
| Lifecycle reproduction before source fix | 15:45:57–15:46:03 | 219 / 6 | 3 / 3 / 0 / 213 | 1 | `firewatch-v3-baseline-60535a5160414ab281650009de2b1d46` |
| Lifecycle after source fix | 15:47:13–15:47:18 | 219 / 11 | 11 / 0 / 0 / 208 | 0 | `firewatch-v3-lifecycle-9eefd671378b4cae84794eb581291823` |
| G2 targeted V2 and collector | 15:47:13–15:47:33 | 38 / 38 | 38 / 0 / 0 / 0 | 0 | `firewatch-v3-targeted-a283eb69fadc409aab1d7e924d06ff59` |
| Direct Validation Gate and Collector EOF | 15:47:13–15:47:33 | 231 / 231 | 220 / 11 / 0 / 0 | 1 | `firewatch-v3-direct-9fbdb0a9f511496bab2f808a42e72d19` |
| G1–G5 regression | 15:47:13–15:48:01 | 436 / 432 | 421 / 11 / 0 / 4 | 1 | `firewatch-v3-regression-c9f30dc6efd24b448e9c784527e9bc7b` |

Direct module breakdown: Validation Gate **208 passed, 11 failed**, Collector EOF **12 passed**. G2 targeted includes **26 V2 and 12 collector** tests. The broader suite adds six passing lifecycle cases to the historical 415 pass count and preserves the same 11 failures and four scope exclusions. The broad filter excludes benchmark provenance, a backend parity environment test, and two ablation-path scenarios. None of those four belong to the 11 Windows cases. Integration exercised real synthetic FFmpeg decode, the collector-to-builder receipt replay, and atomic package publication fixtures. No physical dataset, inference, benchmark or Phase 3 job was launched.

Command arguments, in execution order, with each run's archive path supplied to `--junitxml`:

```text
.venv/Scripts/python.exe -B -m pytest --noconftest -p no:cacheprovider -v -ra --tb=short --junitxml=<run>/junit.xml <selection>

Before source fix:
tests/test_validation_gate.py -k "media_error_lifecycle or media_fd_cleanup_reports_secondary"

After source fix, lifecycle:
tests/test_validation_gate.py -k "media_error_lifecycle or media_fd_cleanup_reports_secondary or media_verification_releases_handles or threaded_in_place_mutation_during_read or unit_post_read_disappearance or fdopen_ebadf"

Targeted:
tests/test_video_audit_v2.py tests/test_week6_collector_eof.py

Direct, same module selection as the new Ubuntu step:
tests/test_validation_gate.py tests/test_week6_collector_eof.py

Regression, same module selection and filter as the new Windows job:
tests/test_validation_gate.py tests/test_week6_collector_eof.py tests/test_video_audit_v2.py tests/test_negative_video_audit.py tests/test_negative_video_ingestion_pipeline.py tests/test_week6_gate_fail_closed.py tests/test_week6_human_review_package.py tests/test_week6_ablation_execution_guard.py tests/test_week6_event_metrics.py tests/test_week6_failure_catalog_validator.py -k "not benchmark_provenance and not backend_output_parity and not image_runner_rejects_event_axes_after_authorization and not dry_run_resume"
```

## 5. Platform evidence and acceptance

| Criterion | Status | Evidence and remaining requirement |
| --- | --- | --- |
| G2-1 — Explicit invocation of both modules | IMPLEMENTED | Verified YAML and argument selection statically. Local direct run collected and executed all 231. |
| G2-1 — CI execution and pytest exit 0 | PARTIAL | No V3 Ubuntu workflow run exists. Historical run #121 succeeded at the parent source SHA using the old workflow, which omitted both modules from explicit pytest. Local direct run exit 1. |
| G2-2 — Windows runner and environment reporting | IMPLEMENTED | Windows job configured, scripts parsed locally. Exact symlink canary produced `BLOCKED_ENVIRONMENT`, WinError 1314 and exit 3 on local Windows. |
| G2-2 — Windows CI executes and clears the target cases | BLOCKED_ENVIRONMENT | Windows GitHub job is unrun. All 11 target nodes executed on local Windows and failed with the known environment/operation errors. |
| G2-3 — Primary exception, cleanup and normal release | VERIFIED | Three targeted failures reproduced before source change; six new cases plus five existing controls passed locally afterward. |
| G2-3 — Native close failure and complete Windows lifecycle acceptance | PARTIAL | Fault injection verifies error propagation and real descriptor closure when close succeeds before reporting a secondary failure. Native release on an OS close failure before actual release remains NOT_VERIFIED. |
| G2-4 — Every legacy node, regression and artifacts | TESTED | 11 of 11 mapped to fresh JUnit outcomes; log, timestamps, counts and exits captured. |
| G2-4 — All Windows failures and G1–G5 cleared | FAIL | 421 passed and 11 failed on local Windows. |
| G2 overall and P2 closure | PARTIAL | Targeted EOF and lifecycle criteria pass within their executed scopes. P2 closure remains BLOCKED_ENVIRONMENT, and no Scientific Gate authorization follows. |

**Ubuntu.** GitHub API confirmed #121 at `3e32771a9ba6e67ecad979f1c3c8ece0cc197432` as a successful `ubuntu-latest` job. It did not run the V3 diff. This host has no WSL distribution available for a local Ubuntu run. [Historical run #121](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49364319176) · [Job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49364319176/job/151919684455)

**Windows.** The local regression and native symlink probe above are actual Windows executions. GitHub-hosted Windows V3 is NOT_RUN. A suitable runner must have symlink capability and either support the required concurrent filesystem operations or expose evidence for an approved Windows-specific test design that preserves existing assertions and security guarantees.

## 6. Other verification commands

| Read-only or validation command | Exit and evidence |
| --- | --- |
| `git --no-optional-locks status --short --branch`, `git rev-parse HEAD`, `git diff --cached --name-only`, `git diff --name-only`, `git ls-files --others --exclude-standard` | 0. Preflight clean. Staged index still empty at close. |
| `rg --files --hidden -g AGENTS.md -g '!.git' -g '!.venv*' -g '!runs/**'` | 1, no matching repository instruction file. |
| `git show -1 --format=fuller --stat`; `git diff HEAD^ HEAD --name-status` | 0. Baseline adds only the prior audit. |
| GitHub API GET for workflow run `49364319176` and its jobs; `git -c credential.interactive=never ls-remote --exit-code origin refs/heads/week6/technical-closure-20261208` | 0. Historical CI provenance and live base SHA verified. |
| `whoami /priv`; `ffmpeg -version`; `ffprobe -version`; `wsl.exe --list --quiet` | 0 / 0 / 0 / 1. Token lacks symlink creation privilege; no local Ubuntu via WSL. |
| Local Python actual imports including SciPy; subsequent platform/dependency probe using `find_spec('scipy')` | 1 (`ModuleNotFoundError`) / 0. SciPy absent in the local venv. |
| Workflow YAML loaded via `yaml.BaseLoader`; Windows blocks parsed via `ScriptBlock::Create`; local symlink capability script extracted from YAML | Static checks 0. Native canary 3 with WinError 1314. |
| `git diff --check`; `git diff --numstat`; `git apply --reverse --check <patch>`; `Get-FileHash -Algorithm SHA256 -LiteralPath <patch>` | 0. Review diff matches working tree. |

The review decision is pending. Preserve the production Gate receipt and keep `phase_3_eligible=false` while resolving Windows runner prerequisites and collecting fresh Ubuntu and Windows CI evidence.
