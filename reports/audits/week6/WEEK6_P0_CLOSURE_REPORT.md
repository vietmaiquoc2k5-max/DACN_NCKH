# FIREWATCH — WEEK 6 P0 CLOSURE REPORT

- **Run ID:** `week6_p0_closure_20261206_ebf22804`
- **Date (UTC):** `2026-12-06`
- **Repository:** `D:\DACN_NCKH` (`https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git`)
- **Branch / HEAD (Initial & Final):** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123` (`feat(week6): add cohort preflight, event metrics, and model input checks`)
- **Host Environment:** `Windows-10-10.0.26300-SP0` | Python `3.10.11` | `pytest 9.2.0` | `PyYAML 6.0.3` | `numpy 2.2.6` | `OpenCV 5.0.0` | `PyTorch 2.5.1+cu121` | `ultralytics 8.4.190`
- **Overall Week 6 P0 Closure Status:** **`BLOCKED / PARTIAL`** *(Windows engineering, manifest root-cause proof, NTFS reparse-point hardening, and Git invariants are `VERIFIED`; real Linux/POSIX kernel verification of SEC-F1 and Linux manifest parity remain **`NOT_VERIFIED / BLOCKED`** because no local Linux/WSL/Docker environment exists and triggering Ubuntu GitHub Actions requires owner-approved commit/push).*

---

## A. Executive Summary

| P0 Pillar | Status | Evidence Artifact | Commit / OS Scope |
| :--- | :--- | :--- | :--- |
| **Phase 0 — Git Safety Snapshot** | **`VERIFIED`** | `runs/week6_p0_closure_20261206_ebf22804/git_initial_snapshot.txt`, `initial_sha256_inventory.json` | `ebf22804` / Windows |
| **Phase 1 — Manifest Hash Parity (Root Cause & Windows Tests)** | **`VERIFIED` (Root Cause & Windows)**; **`NOT_VERIFIED` (Real Linux Checkout)** | `manifest_hash_audit.json`, `manifest_hash_audit.md`, `proposed_gitattributes_manifest_parity.patch`, `tests/test_week6_manifest_hash_parity.py` (5/5 `PASS`, exit `0`) | `ebf22804` & `origin/main` `a00f0eae` |
| **Phase 2 — SEC-F1 Security Controls** | **`PARTIAL`** (Code `IMPLEMENTED`; Windows `200 PASS / 11 OS-privilege-or-lock FAIL`, `0` unclassified; Unit/Mock `PASS`; **POSIX Kernel `NOT_VERIFIED`**) | `sec_f1_test_summary.json`, `logs/sec_f1_validation_gate.log`, `tests/test_sec_f1_windows_reparse_and_invariants.py` (3/3 `PASS`, exit `0`) | `ebf22804` / Windows (`POSIX NOT_VERIFIED`) |
| **Phase 3 — Linux CI Verification** | **`BLOCKED / NOT_VERIFIED`** | `linux_ci_summary.json` | Local: WSL/Docker/gh absent; Remote: requires owner commit/push |
| **Phase 4 — P0 Regression Suite** | **`PARTIAL`** (`461 passed, 11 failed [Windows OS limits], 2 skipped, 0 errors`, AST/YAML/`git diff --check` `PASS`) | `windows_test_summary.json`, `regression_summary.json`, `logs/*.log` | `ebf22804` / Windows |
| **Phase 5 — Git Invariants** | **`VERIFIED`** (`0` integrity incidents; 39 staged files, 2 `MM` files, manifests, GT, protocol, checkpoints 100% unchanged) | `git_final_snapshot.txt`, `artifact_sha256.txt` | `ebf22804` / Windows |

---

## B. Git Baseline & Final State

- **Initial & Final Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123` (`VERIFIED`, unchanged).
- **Remote State (`git ls-remote --heads origin`, exit `0`):**
  - `refs/heads/main`: `a00f0eaea625612039ae767de5420deea205fa26` (merge-base with `HEAD`: `0275afeb5456428fe88ea9ca71021404f7ad8a67`; `git rev-list --left-right --count origin/main...HEAD` = `57` behind / `7` ahead).
  - `refs/heads/fix-4`: **does NOT exist on remote `origin`** (stale local ref `origin/fix-4` points to `80ccf6ae`).
  - Other remote branches: `publish/week6-hardening` (`7d6cb0ac`), `release/week6-engineering-selective` (`dd46fc22`), `week8/final-integration` (`4dab524f`), `week8/final-integration-closure` (`700e564c`), `week8/rc-7d6cb0ac` (`53bf2002`).
- **Staged & `MM` Invariant Proof (`git_initial_snapshot.txt` vs `git_final_snapshot.txt`):**
  - Staged files: **`39`** files, raw `git diff --cached` size **`1,754,036` bytes**, SHA-256 **`b3c7bf51f4274cde716861cfc0d3ca8166ac4da936d92f63c64d0b5783a21cec`** (`VERIFIED` unchanged).
  - `MM scripts/run_week6_ablation.py`: `13,970` bytes, SHA-256 `bb0801bb8a2cc7ec9acf091b315fd31f8eb6ec9297cf6855db82170f514b748c` (`VERIFIED` unchanged).
  - `MM tests/test_week6_ablation_execution_guard.py`: `8,670` bytes, SHA-256 `312d8914390e1911899a42f332e8a259ce4c30ea5f452a1fe5a212e71437adfb` (`VERIFIED` unchanged).
  - Unmerged paths (`git ls-files -u`): `0` (`exit 0`).
  - `git diff --check`: `exit 0` (`PASS`).
  - Zero commits, pushes, merges, rebases, resets, checkouts, stashes, or deletions performed.

---

## C. Manifest Hash Parity Root Cause (Phase 1)

- **Raw Evidence:** `runs/week6_p0_closure_20261206_ebf22804/manifest_hash_audit.json` & `manifest_hash_audit.md` (command `phase1_manifest_audit.py`, exit `0`; commit `ebf22804`).
- **Protocol Hash Definition (`configs/experiments/week6_protocol.yaml`, SHA-256 `25f1a8386505336a8dfe4b18cd1e950f5133e4e6b890c1d79e3d79a855d273ba`):**
  - `scripts/run_week6_ablation.py::sha256_file()` and `tests/test_week6_infrastructure.py::test_manifest_hashes_match()` compute SHA-256 over **raw file bytes (`open(path, "rb")`)**. No canonicalization rule is defined in `week6_protocol.yaml` v1.
- **Git Config on Host:** `core.autocrlf = true` (system), `core.eol = []`, `core.safecrlf = []`.

| Manifest | Declared Protocol SHA-256 | Windows Disk (Bytes / EOL / Match) | Git `HEAD` & `origin/main` Blob (Bytes / EOL / Match) | `.gitattributes` (`git check-attr`) | Content Drift? |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `handoff/week5/dataset_manifest.json` | `b72e210b29724943...` | `b72e210b...` (`10,925,327 B`, `CRLF`, **`True`**) | `09bfdbc76aee0e8f...` (`10,710,887 B`, `LF`, **`False`**) | **None (`[]`)** | **`False`** (LF bytes & parsed JSON 100% identical) |
| `data/negative_videos_manifest.json` | `5ba1855d624f6533...` | `5ba1855d...` (`119,417 B`, `CRLF`, **`True`**) | `3afc88d254ab3eb7...` (`116,610 B`, `LF`, **`False`**) | **None (`[]`)** | **`False`** (LF bytes & parsed JSON 100% identical) |
| `data/ground_truth/events.jsonl` | `8c6f30bbd057d5b5...` | `8c6f30bb...` (`21,097 B`, `CRLF`, **`True`**) | `8c6f30bb...` (`21,097 B`, `CRLF`, **`True`**) | `text: unset`, `whitespace: cr-at-eol` | **`False`** |

- **Verified Root Cause (`VERIFIED`):** `handoff/week5/dataset_manifest.json` and `data/negative_videos_manifest.json` were pinned in `week6_protocol.yaml` using Windows CRLF disk bytes, but omitted from `.gitattributes` (`-text`). Git stored them as LF blobs. On Windows (`core.autocrlf=true`), checkout expands LF → CRLF so `test_manifest_hashes_match` passes; on Ubuntu CI (`core.autocrlf=false`), checkout writes raw LF blobs (`09bfdbc7...` / `3afc88d2...`), causing CI run `47632926273` to fail.
- **Deterministic Tests Added (`VERIFIED` on Windows):** `tests/test_week6_manifest_hash_parity.py` (`5 passed, 0 failed`, exit `0`) verifies raw-byte LF≠CRLF contract, 1-byte content mismatch detection, missing-file fail-closed `FileNotFoundError`, non-mutation of protocol/manifests, and 0 semantic drift vs Git `HEAD`.
- **Proposed Fix (Not Applied Without Approval):** `runs/week6_p0_closure_20261206_ebf22804/proposed_gitattributes_manifest_parity.patch` adds `-text whitespace=cr-at-eol` for both manifests so an owner-approved commit re-stores exact CRLF blobs (matching `data/ground_truth/events.jsonl`), preserving frozen protocol v1 hashes without altering data.
- **Real Linux Parity Verification:** **`NOT_VERIFIED`** (blocked pending owner commit/push + Ubuntu CI execution).

---

## D. SEC-F1 Threat Model & Security Verification (Phase 2)

- **Raw Evidence:** `runs/week6_p0_closure_20261206_ebf22804/sec_f1_test_summary.json`, `logs/sec_f1_validation_gate.log`, `logs/targeted_p0_additions.log`, `logs/week6_infrastructure_and_gate_fail_closed.log`.
- **Audited Code:** `scripts/validate_week6_gate.py`, `tests/test_validation_gate.py`, `tests/test_week6_gate_fail_closed.py`, `.github/workflows/ci.yml`.
- **New Security Hardening Applied in This Run (Windows Reparse Points):**
  - Found during Phase 2 Group A audit: on Python 3.10 Windows, `stat.S_ISLNK()` does **not** catch NTFS directory junctions (`IO_REPARSE_TAG_MOUNT_POINT = 0xA0000003`, `FILE_ATTRIBUTE_REPARSE_POINT = 0x400`).
  - Added `_is_symlink_or_reparse_point()` in `scripts/validate_week6_gate.py` (unstaged only; not staged/MM) and applied it to Windows `nt` root/parent/leaf checks in `_open_media_file()` and root checks in `verify_media_sha256()`.
  - Verified with 3 additive unit/mock tests in `tests/test_sec_f1_windows_reparse_and_invariants.py` (`3 passed`, exit `0`). *(Explicitly classified as **unit/mock** — OS `mklink /J` returned `rc=1 Access is denied` on this host, so OS-level NTFS junction test remains `NOT_VERIFIED`.)*
- **Threat Model Boundary (Direction 1 — Open-Time Containment + OS Permission Boundary):**
  - **Covered at open-time (`IMPLEMENTED`; POSIX kernel `NOT_VERIFIED`):** `approved_root` pinning (`O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC`), component-by-component `dir_fd` traversal, leaf `O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC`, `S_ISREG` `fstat` verification, fail-closed `ENOTSUP` (no insecure fallback), EBADF-safe `_close_fd_safely()`, Windows `lstat` + reparse-point checks + `os.open` + `fstat`.
  - **Explicit Residual Limitation (NOT Claimed Solved by Userspace Code Alone):** Concurrent directory rename races (`W3`/`W4`: moving a parent directory outside `approved_root` during hashing or double-renaming out-and-back with the same inode before post-read checks) **cannot** be prevented solely by `openat`/`O_NOFOLLOW`/`stat`/`fstat` when an attacker holds write/rename permission inside `approved_root`. Continuous read-time containment requires an external OS write/rename boundary (read-only mount/ACL without concurrent writers).
- **Separated SEC-F1 Test Matrix:**

| Category | Status | Passed / Failed / Skipped | Notes |
| :--- | :--- | :---: | :--- |
| **POSIX Real Filesystem Tests** | **`NOT_VERIFIED`** | `0 / 0 / 0` (`NOT_RUN`) | No local Linux/WSL/Docker; remote Ubuntu CI not yet triggered |
| **Windows Real Filesystem & Validation Gate Suite (`tests/test_validation_gate.py`)** | **`PARTIAL`** (exit `1`) | `200 / 11 / 0` | `5 × WinError 1314` (symlink privilege), `6 × WinError 5/32` (open-handle file/dir lock); **`0` unclassified security failures** |
| **Mock / Unit Security Tests** | **`PASS`** (exit `0`) | `8 / 0 / 0` (`3` reparse + `5` fail-closed; plus POSIX mock tests inside `test_validation_gate.py`) | Logic tests only; **never** equated with POSIX/Windows kernel verification |
| **CI Integration Tests (`posix-validation-gate-security`)** | **`NOT_RUN / BLOCKED`** | `0 / 0 / 0` | Local `.github/workflows/ci.yml` edits are unpushed; requires owner approval to commit/push |

---

## E. POSIX / Linux Verification (Phase 3)

- **Status:** **`NOT_VERIFIED / BLOCKED`** (`runs/week6_p0_closure_20261206_ebf22804/linux_ci_summary.json`).
- **Local Host Probe:**
  - `wsl -l -v` → **exit `1`** (`The Windows Subsystem for Linux is not installed.`).
  - `docker`, `podman`, `gh` → **all `MISSING`** on host PATH.
- **Remote GitHub Actions Feasibility:**
  - `origin/main` (`a00f0eae`) `.github/workflows/ci.yml` has **no** `workflow_dispatch` trigger and **no** `posix-validation-gate-security` job.
  - Local `fix-4` `.github/workflows/ci.yml` defines `workflow_dispatch` and `posix-validation-gate-security` (`ubuntu-latest`, Python `3.10`, YAML `PASS`), but is unpushed and `refs/heads/fix-4` does not exist on `origin`.
  - Per Stop Conditions #4 and #6, no commit or push was executed; Linux/POSIX kernel behavior is honestly reported as **`NOT_VERIFIED`**.

---

## F. Windows Verification & Exact Failure/Skip Classification

Total across all 5 Phase 4 suites on `Windows-10-10.0.26300-SP0`: **`461 passed, 11 failed, 2 skipped, 0 errors`** (`windows_test_summary.json`).

### Exact 11 Failed Tests (`tests/test_validation_gate.py`, exit `1`) — 100% Classified OS/Privilege Constraints
1. `test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]` — `WinError 1314` (missing `SeCreateSymbolicLinkPrivilege`).
2. `test_symlink_resolution_is_checked_against_approved_root[symlink-escape]` — `WinError 1314`.
3. `test_symlink_loop_is_invalid_path` — `WinError 1314`.
4. `test_symlink_swap_to_outside_between_resolve_and_open_fails_closed` — `WinError 1314`.
5. `test_relative_symlink_escape_is_invalid_path` — `WinError 1314`.
6. `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_replace-FILE_CHANGED_DURING_READ]` — `WinError 5` (Windows open-handle lock prevents replacing open file).
7. `test_os_level_threaded_open_handle_replace_and_unlink_during_read[os_unlink-MISSING_FILE]` — `WinError 32` (Windows sharing violation prevents unlinking open file).
8. `test_directory_rename_race_before_open_and_during_read[during_read_move_out-MISSING_FILE]` — `WinError 5` (Windows locks directory with open child file handle).
9. `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_rename_before_first_byte]` — `WinError 5`.
10. `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w4_rename_mid_chunk]` — `WinError 5`.
11. `test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename[w3_w4_double_rename_out_and_back]` — `WinError 5`.

### Exact 2 Skipped Tests (Honest Host Constraints)
1. `tests.test_week6_cohort::test_top_level_manifest_and_symlink_must_stay_inside_root` — `WinError 1314` (symlink privilege unavailable).
2. `tests.test_video_audit_and_consistency.TestVideoAuditComprehensive42::test_ffprobe_records_real_packet_pts_dts_fps_codec_and_counts` — `ffprobe` unavailable on Windows host.

---

## G. CI Run Evidence

- **Latest Referenced Remote CI Run:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/47632926273`
  - **Commit SHA:** `a00f0eaea625612039ae767de5420deea205fa26` (`origin/main`)
  - **Job:** `test` (`ubuntu-latest`, Python `3.10`)
  - **Result:** `45 passed, 4 failed, 1 skipped` (`FAIL`) — root causes diagnosed & mapped in Section C and `WEEK6_EXECUTION_COMPLETION_REPORT.md`.
- **New CI Run Triggered in This Session:** **`NOT_RUN`** (blocked by Stop Condition #4 — no commit/push/branch creation without owner approval, and `origin/main` lacks `workflow_dispatch`).

---

## H. Regression Test Evidence (Phase 4)

| Suite | Files | Exit Code | Passed | Failed | Skipped | Duration | Log Artifact |
| :--- | :---: | :---: | ---: | ---: | ---: | ---: | :--- |
| `targeted_p0_additions` | 3 | **`0`** | 14 | 0 | 0 | 10.02s | `logs/targeted_p0_additions.log` |
| `week6_infrastructure_and_gate_fail_closed` | 2 | **`0`** | 21 | 0 | 0 | 18.76s | `logs/week6_infrastructure_and_gate_fail_closed.log` |
| `sec_f1_validation_gate` | 1 | **`1`** | 200 | 11 | 0 | 48.69s | `logs/sec_f1_validation_gate.log` |
| `week6_remaining_regression` | 9 | **`0`** | 103 | 0 | 1 | 35.51s | `logs/week6_remaining_regression.log` |
| `core_camera_temporal_audit` | 8 | **`0`** | 123 | 0 | 1 | 39.75s | `logs/core_camera_temporal_audit.log` |
| **Static Hygiene (AST 8 files + YAML 2 files + `git diff --check`)** | 10 | **`0`** | **ALL PASS** | 0 | 0 | <1s | `windows_test_summary.json` |
| **Total Test Suites** | **23** | **4×`0`, 1×`1`** | **461** | **11** | **2** | **152.73s** | `regression_summary.json` |

---

## I. File Changes & Staged / MM Invariants (Phase 5)

- **Modified in This P0 Run (unstaged only, NOT staged, NOT `MM`):**
  - `scripts/validate_week6_gate.py`: Added `_is_symlink_or_reparse_point()` checking `FILE_ATTRIBUTE_REPARSE_POINT` and `st_reparse_tag` on Windows `nt` root/parent/leaf checks and `verify_media_sha256()` root checks (+21/-9 lines).
- **Created in This P0 Run (strictly additive):**
  - `tests/test_week6_manifest_hash_parity.py` (5 deterministic raw-byte manifest parity & non-mutation tests).
  - `tests/test_sec_f1_windows_reparse_and_invariants.py` (3 Windows NTFS reparse-point unit tests).
  - `runs/week6_p0_closure_20261206_ebf22804/` (all 10 required deliverables + proposed `.gitattributes` patch + full logs/JUnit XMLs).
  - `reports/audits/week6/WEEK6_P0_CLOSURE_REPORT.md` (this report).
- **Phase 5 Invariant Verdict:** **`VERIFIED_INTACT` (`0` incidents)** — `HEAD`, branch `fix-4`, all `39` staged files (`staged_diff_sha256 = b3c7bf51...`), both `MM` files, all manifests, `week6_protocol.yaml`, `events.jsonl`, and checkpoints are byte-for-byte identical to Phase 0.

---

## J. Remaining P0 Blockers

1. **P0-B1 — Real Linux / POSIX Kernel Execution (`NOT_VERIFIED`):** Must run `.github/workflows/ci.yml` job `posix-validation-gate-security` on `ubuntu-latest` (or a real Linux host) to verify all 11 OS-level symlink, `dir_fd`, open-handle replace/unlink, and W3/W4 directory rename race tests against a real POSIX kernel.
2. **P0-B2 — Manifest CRLF/LF Git Blob Parity on Linux (`BLOCKED` until owner commit):** Requires owner approval to apply `proposed_gitattributes_manifest_parity.patch` (or bump to a versioned canonical protocol v2) and commit renormalized blobs for `handoff/week5/dataset_manifest.json` and `data/negative_videos_manifest.json`, then verify `test_manifest_hashes_match` on `ubuntu-latest`.
3. **P0-B3 — Branch Sync (`fix-4` vs `origin/main` `a00f0eae`, ahead 7 / behind 57):** Owner must decide integration/branch strategy before pushing `.github/workflows/ci.yml`, `scripts/validate_week6_gate.py`, `src/camera_manager.py`, and regression tests to trigger GitHub Actions.
4. **P0-B4 — External OS Write-Isolation Boundary for SEC-F1 W3/W4:** Even after POSIX kernel tests pass, continuous read-time containment against same-inode double-rename requires deploying `datasets/negative_videos` on an OS-enforced read-only mount/ACL without concurrent writers.
5. **P0-B5 — Scientific Validation Gate (Outside Code-Only P0, Still `BLOCKED`):** `0/5` Validation positive events cross-verified, `0/13` negative videos human-verified, `0.0/5.0 h` admissible FAR exposure.

---

## K. Conclusion & Owner Action Steps

**P0 CANNOT be promoted to `VERIFIED` yet** — it remains **`PARTIAL / BLOCKED`** solely because real Linux/POSIX execution (both SEC-F1 kernel tests and Linux checkout manifest parity) requires an owner-approved commit/push to GitHub Actions (or enabling WSL/Docker locally).

### Exact Commands Requiring Owner Approval to Unblock Linux CI & Manifest Parity
1. **Option 1 — Run on GitHub Actions `ubuntu-latest` via a clean dedicated branch (without disturbing `fix-4` staged files):**
   - Review `git status --short` and commit the approved P0 files (`scripts/validate_week6_gate.py`, `tests/test_validation_gate.py`, `tests/test_week6_gate_fail_closed.py`, `tests/test_sec_f1_windows_reparse_and_invariants.py`, `tests/test_week6_manifest_hash_parity.py`, `tests/test_week6_infrastructure.py`, `src/camera_manager.py`, `tests/test_webcam_capture_regression.py`, `.github/workflows/ci.yml`).
   - Apply the manifest `.gitattributes` fix:
     ```powershell
     git apply runs/week6_p0_closure_20261206_ebf22804/proposed_gitattributes_manifest_parity.patch
     git add .gitattributes handoff/week5/dataset_manifest.json data/negative_videos_manifest.json
     ```
   - Push the approved branch to `origin` so GitHub Actions executes `posix-validation-gate-security` and `test` on `ubuntu-latest`, then capture the resulting run ID, job ID, exit codes, and logs.
2. **Option 2 — Local Linux Verification:** Install WSL2 (`wsl --install -d Ubuntu`) or Docker Desktop, mount/clone the repo inside Linux, and run the 4 Phase 3 pytest commands directly on the Linux filesystem.
