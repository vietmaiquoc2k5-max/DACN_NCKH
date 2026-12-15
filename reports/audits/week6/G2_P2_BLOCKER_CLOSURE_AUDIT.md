# FireWatch Week 6 G2/P2 blocker closure audit

**Disposition** `BLOCKED_ENVIRONMENT` for Windows P2. **G2/P2 closure** `PARTIAL`, acceptance pending. **Scientific Gate** `BLOCKED`, `phase_3_eligible=false`.

## 1. Git preflight

Branch `week6/technical-closure-20261208`, repository `D:/DACN_NCKH`. The expected HEAD, local HEAD, remote-tracking ref and live GitHub branch all resolved to `3e32771a9ba6e67ecad979f1c3c8ece0cc197432`. Its parent was `5ad20f2ed52d78cac3be1fd2693bc970a409d39d`. Working tree and index were clean at preflight. The commit contains exactly the six files named in the task. [Commit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/3e32771a9ba6e67ecad979f1c3c8ece0cc197432)

The Windows process token lists `SeChangeNotifyPrivilege` and does not list `SeCreateSymbolicLinkPrivilege`. The Developer Mode registry query returned a missing key or value. Together with the recorded `WinError 1314` from real symlink creation under this Windows account, this triggers the requested stop before implementation and regression. The audit continued through source and evidence inspection to support the report.

## 2. Original Windows regression evidence

Read all 94 lines of the original combined regression log from the previous controlled run. The log records **415 passed, 11 failed, 4 deselected**, elapsed **70.64 s**, exit **1**. It has no wall-clock start and end timestamps or JUnit path. The four deselections in the recorded command apply to benchmark provenance, backend parity and two ablation cases. The validation gate module was included in full. The prior targeted G2 run reported **38 passed**, exit **0**. Both are historical evidence, not new execution at this audit.

- Original log `C:/Users/Admin/AppData/Local/Temp/firewatch-g2-controlled-regression-5c98795db78b484ba70f77d2b02b3d83.log`
- Log SHA-256 `ce0841849dfec7afdd89ef8479df22190e3aef3406f34cef383d6fa7a56a46bd`
- Current host probe `Windows-10-10.0.26300-SP0`, CPython 3.10.11, pytest 9.2.0, NumPy 2.2.6, PyYAML 6.0.3. FFmpeg reported 9.1. These are the versions observed during this audit.

## 3. Forensic matrix

Every node below belongs to `tests/test_validation_gate.py::TestValidationGateAuditor`. The line numbers match the committed test file at the audited SHA. The race tests synchronize the worker inside `_sha256_stream()`, while `verify_media_sha256()` owns the file stream. Their OS refusal is recorded before the normal result assertions. See [Windows opener](../../../scripts/validate_week6_gate.py#L252) and [open stream and post-read checks](../../../scripts/validate_week6_gate.py#L393).

| ID | Test node suffix | Exception | WinError | File/line | Root cause | Classification and evidence |
| --- | --- | --- | ---: | --- | --- | --- |
| 1 | `test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]` | `OSError` then test failure | 1314 | [1499](../../../tests/test_validation_gate.py#L1499) | Fixture could not create the internal symlink. | Environment/permission. Verifier was not reached. |
| 2 | `test_symlink_resolution_is_checked_against_approved_root[symlink-escape]` | `OSError` then test failure | 1314 | [1499](../../../tests/test_validation_gate.py#L1499) | Fixture could not create the external symlink. | Environment/permission. Verifier was not reached. |
| 3 | `test_symlink_loop_is_invalid_path` | `OSError` then test failure | 1314 | [1511](../../../tests/test_validation_gate.py#L1511) | Fixture could not create the self-referential symlink. | Environment/permission. Runtime loop handling was not exercised. |
| 4 | `test_symlink_swap_to_outside_between_resolve_and_open_fails_closed` | Captured `OSError`, then test failure | 1314 | [1536](../../../tests/test_validation_gate.py#L1536), [1545](../../../tests/test_validation_gate.py#L1545) | Fixture hook could not create the replacement symlink after resolve and before the real opener. | Environment/permission. The test reports the failed setup before asserting the verifier result for a successful swap. |
| 5 | `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_replace-FILE_CHANGED_DURING_READ]` | Captured `PermissionError`, then test failure | 5 | [1789](../../../tests/test_validation_gate.py#L1789), [1817](../../../tests/test_validation_gate.py#L1817) | OS denied replacement of the open target. Worker removes the staged replacement if it remains. | Windows filesystem semantics or access policy. Replacement and expected identity-change result were not established by that case. |
| 6 | `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_unlink-MISSING_FILE]` | Captured `PermissionError`, then test failure | 32 | [1796](../../../tests/test_validation_gate.py#L1796), [1817](../../../tests/test_validation_gate.py#L1817) | Sharing violation while unlinking the open leaf file. | Windows filesystem semantics. Unlink and expected post-read `MISSING_FILE` were not established by that case. |
| 7 | `test_relative_symlink_escape_is_invalid_path` | `OSError` then test failure | 1314 | [2417](../../../tests/test_validation_gate.py#L2417) | Fixture could not create the relative symlink. | Environment/permission. Verifier was not reached. |
| 8 | `test_directory_rename_race_before_open_and_during_read[during_read_move_out-MISSING_FILE]` | Captured `PermissionError`, then test failure | 5 | [2530](../../../tests/test_validation_gate.py#L2530), [2551](../../../tests/test_validation_gate.py#L2551) | OS denied moving the parent while the descendant file was open. | Windows filesystem semantics or access policy. Move and expected post-read `MISSING_FILE` were not established by that case. |
| 9 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_rename_before_first_byte]` | Captured `PermissionError`, then test failure | 5 | [2657](../../../tests/test_validation_gate.py#L2657), [2709](../../../tests/test_validation_gate.py#L2709) | First parent move was denied before the first read, after opening the leaf. | Windows filesystem semantics or access policy. The expected real race did not occur. |
| 10 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w4_rename_mid_chunk]` | Captured `PermissionError`, then test failure | 5 | [2657](../../../tests/test_validation_gate.py#L2657), [2691](../../../tests/test_validation_gate.py#L2691) | First parent move was denied after the first chunk. | Windows filesystem semantics or access policy. The expected mid-read race did not occur. |
| 11 | `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_w4_double_rename_out_and_back]` | Captured `PermissionError`, then test failure | 5 | [2657](../../../tests/test_validation_gate.py#L2657), [2709](../../../tests/test_validation_gate.py#L2709) | The first move was denied, so the second move was not attempted. | Windows filesystem semantics or access policy. This did not exercise the documented boundary of post-read identity checks. |

The verifier uses `os.open(O_RDONLY | O_BINARY)` and `os.fdopen(fd, "rb")` on Windows. The source does not specify an explicit Windows delete-sharing mode. WinError 32 establishes a sharing violation. Native sharing masks, ACLs and other handle owners for the WinError 5 cases are **NOT VERIFIED**. These six cases attempted mutation during the deliberate life of the handle. They do not establish a leak after return. The in-place mutation test is a separate scenario and returned `FILE_CHANGED_DURING_READ` in the recorded regression. The failed mutation cases above cannot establish the expected status of a successful mutation merely from the overall test summary. [Windows share semantics](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew) · [Windows symlink requirements](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-createsymboliclinkw)

## 4. Handle lifecycle and test gaps

| Path | Code and evidence | Status |
| --- | --- | --- |
| `HASH_MATCH` | Return is after the stream context exits. Existing Windows fixture performed replace, parent rename and unlink after return. | VERIFIED on recorded fixture. |
| `HASH_MISMATCH` | A pre-open digest-claim mismatch does not open media. For a digest mismatch after reading, the stream context exits before returning. Existing Windows fixture exercises the latter and performs the same filesystem operations after return. | VERIFIED on recorded fixture. |
| Open failure | Before the OS returns a descriptor there is no owned media handle. Failures in `fstat` or `fdopen` before transfer to the stream call `_close_fd_safely`. Unit cases verify structured errors and descriptor close requests. | VERIFIED in code and existing unit fixtures. |
| Read exception | `stream.read()` executes inside the context manager. The outer exception handler maps read failures after stream exit. No direct read-error fixture asserting post-error Windows release was found. | NOT VERIFIED at runtime for release after direct read error. |
| Stat before read failure | Pre-open stat does not own a media descriptor. Failure of initial `fstat` after OS open uses descriptor cleanup; errors during in-context pre-read stat leave through the context manager. | VERIFIED in code and stat error fixtures; native open-handle release on every path NOT VERIFIED. |
| Stat after read failure | Post-read stat remains inside the stream context. Existing fixture checks fail-closed status, not the lifetime of the native Windows handle after this error. | Classification tested; native release NOT VERIFIED. |
| File mutation during read | Pre/post file identity and metadata comparisons reject the in-place change. Context exit precedes the final status. The mutation fixture asserts status and no returned digest. | Fail-closed status tested; direct post-error handle observation NOT VERIFIED. |
| File disappears during read | Post-read `FileNotFoundError` becomes `MISSING_FILE` after context exit. An injected disappearance fixture checks this path. Real unlink during open read was denied in case 6. | Structured result tested; native unlink race BLOCKED_ENVIRONMENT on the recorded host. |
| Close exception | Stream context exit is inside the outer try. An `OSError` raised there cannot reach `HASH_MATCH`. A close error during another exception can become the effective exception. | Native release and preservation of the primary read error for this double-fault path NOT VERIFIED. |
| Cleanup exception | Raw descriptor cleanup suppresses `EBADF` and logs other `OSError` values. The existing simulated `fdopen`/cleanup `EBADF` test asserts one close attempt and preservation of the original `EMFILE`. | EBADF behavior tested; native release after other close failures NOT VERIFIED. |

Source and fixtures: [descriptor cleanup](../../../scripts/validate_week6_gate.py#L169), [hashing and stat](../../../scripts/validate_week6_gate.py#L303), [filesystem error fixtures](../../../tests/test_validation_gate.py#L1612), [in-place mutation](../../../tests/test_validation_gate.py#L1719), [release on match/mismatch](../../../tests/test_validation_gate.py#L1825), [disappearance status](../../../tests/test_validation_gate.py#L1843) and [double-fault descriptor test](../../../tests/test_validation_gate.py#L2159).

## 5. Ubuntu CI provenance and coverage

GitHub API verified workflow **CI - Test Suite & Video Audit Integrity**, run **#121**, ID **49364319176**, SHA `3e32771a9ba6e67ecad979f1c3c8ece0cc197432`, conclusion **success**. Job **151919684455** used `ubuntu-latest`. GitHub reported run start **15/12/2026 01:46:35 +07** and last update **01:51:42 +07**. The four test steps all show success. Job log API returned **HTTP 403**, so exact node execution, skip counts and per-command totals on the runner are **NOT VERIFIED**. [Run #121](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49364319176) · [Job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49364319176/job/151919684455)

The [committed workflow](../../../.github/workflows/ci.yml#L34) has two explicit pytest lists, neither of which contains `tests/test_validation_gate.py` or `tests/test_week6_collector_eof.py`. Static discovery inspection established the following:

| Module | Collection at this SHA |
| --- | --- |
| `test_validation_gate.py` | Plain pytest class with fixtures and no `load_tests`. The unittest command discovers zero cases from the file. |
| `test_week6_collector_eof.py` | Three top-level pytest functions, including one parametrized over ten cases. The unittest command discovers zero cases from the file. |
| `test_video_audit_v2.py` | 20 `TestV2Gates` and 6 `TestV2ActualDecode` TestCase methods are eligible for unittest discovery. |
| `test_video_audit_and_consistency.py`, `test_poisson_ci.py` | 59 and 7 direct TestCase methods respectively are selected by both the explicit unittest invocation and the discovery command. |

This is a confirmed collection gap independent of the successful Ubuntu conclusion. When execution resumes, add an explicit Ubuntu `pytest -v -rs tests/test_validation_gate.py tests/test_week6_collector_eof.py` step and leave the existing commands in place. Capture JUnit separately. No workflow change was made in this audit because Windows prerequisites triggered the requested stop.

## 6. Windows CI proposal

Use a pinned Windows runner label such as `windows-2022`, Python 3.10, FFmpeg and FFprobe with logged versions, and the project test dependencies including pytest, OpenCV, NumPy and PyYAML. Use synthetic fixtures under runner temp and read-only repository permissions. A runner preflight should exercise actual symlink creation with the same job identity and record the result. If the job cannot create symlinks, emit `BLOCKED_ENVIRONMENT` and fail with a distinct nonzero result. Use an approved compatible Windows runner if the hosted image cannot provide the capability.

Record in separate JUnit files the targeted V2/collector run, the full Validation Gate file, and the G1–G5 regression. Preserve the pytest exit codes and publish logs and JUnit on failure. No skip or continue-on-error for the 11 cases. For the six mutation races, first verify the required filesystem semantics and log the observed sharing behavior. Elevated symlink permissions alone do not make rename/unlink possible while the verifier's file handle is open. Preserve the POSIX job and existing assertions. [GitHub runner selection](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job)

## 7. Suspicious filename provenance

The earliest reachable addition is `ac2ad282caa8b79a755cd6994070ce93821b2e95` on `fix-4`, 07/12/2026 21:30:14 +07. The addition on the ancestor chain of Week 6 is `e44d85e46a36de2374e3b872f5c54e8142ded856`, 07/12/2026 21:34:07 +07. The committed file is regular mode `100644` and contains the same 17,499-byte pager-help blob as `witch fix-4`, `cc43a196718b20bde3e52dddb86941e01832615a`. Earlier blob inspection confirms a 339-line `less` help screen. The exact originating shell command is **NOT VERIFIED**. [Origin commit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ac2ad282caa8b79a755cd6994070ce93821b2e95) · [Week 6 addition](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e44d85e46a36de2374e3b872f5c54e8142ded856)

Literal search at HEAD found 28 report paths and zero matches outside `reports/`. The report hits include normal `git ls-remote --heads origin` command examples and explicit references to the anomalous filename. The tracked source, scripts and workflows contained no literal reference. Its leading hyphen and spaces can cause operator confusion when passed to shell commands, so a literal path and option terminator are appropriate for inspection. [Prior provenance snapshot](../week6_p0_blocker_verification_20261208/git_snapshot.md#L28)

## 8. Changes, execution and acceptance

- **Code/test/workflow changes** None in this audit. The proposed next implementation is explicit pytest coverage and additional lifecycle cases for direct read failure, post-read stat failure and a close error while another error is active. Preserve fail-closed behavior and all existing assertions.
- **Report diff** This report is the only workspace addition. No commit, push or ref mutation.
- **Fresh regression** G2 targeted, collector EOF, Validation Gate, G1–G5, integration and CI-equivalent runs are **NOT RUN** in this audit after the Windows environment stop. No new JUnit file, test counts or run timestamps exist for these commands. Original traceback and test counts are in section 2. No production media, GT, cohort, checkpoint, reviewer or Phase 3 action was taken.
- **G2** `IMPLEMENTED` at the audited commit and `TESTED` on the historical 38-pass fixture run. Fresh regression and overall closure are not accepted.
- **P2** Historical Windows regression `FAIL`, closure `BLOCKED_ENVIRONMENT`. All 11 failures were mapped from the original tracebacks. Required proof is a compatible Windows runner plus independently observable handle release on the remaining error paths.
- **CI** Ubuntu job metadata `VERIFIED` with success. The two pytest collection gaps are `VERIFIED` by workflow and source inspection. Full per-node Ubuntu log evidence and Windows CI success are `NOT VERIFIED`.
- **Scientific acceptance** `BLOCKED`. `phase_3_eligible=false`. Technical test evidence does not grant scientific approval.

## 9. Commands and exit codes

| Command or query | Result |
| --- | --- |
| `git rev-parse --show-toplevel`, `git branch --show-current`, `git rev-parse HEAD origin/week6/technical-closure-20261208` | Exit 0. Correct repository, branch and equal SHAs. |
| `git --no-optional-locks status --short`, `git diff --cached --name-status`, `git diff --name-status`, `git ls-files --others --exclude-standard`, `git show --format='%H %P %s' --name-only HEAD` | Exit 0. Clean before report creation. Six paths in the HEAD commit. |
| `git -c credential.interactive=never ls-remote --exit-code origin refs/heads/week6/technical-closure-20261208` | Exit 0, GitHub SHA matches HEAD. |
| `whoami /priv` | Exit 0. Symlink creation privilege absent from the displayed token. |
| `reg.exe query 'HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock' /v AllowDevelopmentWithoutDevLicense` | Exit 1, key or value not found. |
| Workspace Python `-B` platform/dependency probe; `ffmpeg -version \| Select-Object -First 1` | Python exit 0. FFmpeg printed its version, pipeline recorded native exit -1 with early output selection. |
| `Get-Content -LiteralPath` and `Get-FileHash -Algorithm SHA256` on the log named in section 2 | Exit 0. Full original regression command, tracebacks and exit 1 recovered. |
| GitHub GET `/actions/runs?branch=week6%2Ftechnical-closure-20261208&per_page=30` and `/actions/runs/49364319176/jobs` | HTTP 200; shell exit 0. |
| GitHub GET `/actions/jobs/151919684455/logs` | HTTP 403; shell exit 1. |
| `git show HEAD:.github/workflows/ci.yml`, `rg -n '^(class \|def load_tests\|def test_)'` on the five CI test files discussed above, and Python AST inventory of `tests/test_*.py` | Exit 0. Static collection audit only. |
| `git log --all --full-history --diff-filter=A --format='%H %aI %s' -- '-remote --heads origin'`, `git ls-tree -l HEAD -- '-remote --heads origin' 'witch fix-4'` | Exit 0. Two additions and identical blob confirmed. |
| `git grep -l -F -e '-remote --heads origin' HEAD -- . ':(exclude)reports/**'` and `git grep -l -F -e '-remote --heads origin' HEAD -- reports` | Exit 1 outside reports and exit 0 within reports, 28 paths. |
| Python report structure and local link checks, `git diff --check`, final `git --no-optional-locks status --short --branch` and `git diff --cached --name-only` | Exit 0. All 11 rows and line links checked; only this report is untracked and the index is empty. |

The original combined regression command is preserved verbatim on line 1 of the log in section 2. It was not reissued.
