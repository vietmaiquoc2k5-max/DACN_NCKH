# FIREWATCH — WEEK 6 P0 EVIDENCE CLOSURE & INTEGRATION PREPARATION

- **Run ID:** `week6_p0_integration_20261206_ebf22804`
- **Date (UTC):** `2026-12-06`
- **Local Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123`
- **Verified Remote `origin/main`:** `a00f0eaea625612039ae767de5420deea205fa26`
- **Host Environment:** `Windows-10-10.0.26300-SP0` | Python `3.10.11` | `pytest 9.2.0` | `PyYAML 6.0.3` | `numpy 2.2.6` | `opencv-python 5.0.0` | `torch 2.5.1+cu121` | `ultralytics 8.4.190`
- **Status Summary (Strict Acceptance Rules):**
  - **POSIX Kernel Verification:** **`NOT_VERIFIED`** *(no Linux/WSL/Docker on host; CI patch not pushed)*
  - **Manifest Parity Integration:** **`PROPOSED`** *(standalone patch verified via `git apply --check`, NOT applied)*
  - **SEC-F1 Threat Model & Enforcement:** **`PARTIAL / BLOCKED`** *(W3/W4 double-rename & POSIX kernel unproven)*
  - **Validation Gate:** **`BLOCKED`** *(0/5 positive GT agreed, 0/13 negative human-verified, 0.0/5.0 h exposure)*
  - **Staged Snapshot (39 files) & 2 `MM` Files:** **`VERIFIED_INTACT`** *(0 commits, 0 pushes, 0 merges, 0 mutations)*

---

## 1. Git HEAD & Remote Branch Topology

Verified via `git rev-parse HEAD`, `git ls-remote --heads origin` (exit `0`), `git merge-base`, and `git rev-list --left-right --count`:

| Branch (`origin`) | Remote HEAD SHA | Merge-Base vs `fix-4` (`ebf22804`) | Ahead (Local) | Behind (Remote) |
| :--- | :--- | :--- | :---: | :---: |
| `main` | `a00f0eaea625612039ae767de5420deea205fa26` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` | `7` | `57` |
| `publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` | `7` | `25` |
| `release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de545abe1afdd769` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` | `7` | `1` |
| `week8/final-integration` | `4dab524f8d5e3fea88fd73a4c9000d4c30196ea` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` | `7` | `38` |
| `week8/final-integration-closure` | `700e564c737dfede65606960620106450c213d88` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` | `7` | `49` |
| `week8/rc-7d6cb0ac` | `53bf2002a06680c3696dad063b892d287c8a5935` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` | `7` | `28` |

- **`refs/heads/fix-4` does NOT exist on remote `origin`.**

---

## 2. Manifest Hash Semantics & Parity Patch (`PROPOSED`)

- **Technical Decision Record:** `runs/week6_p0_integration_20261206_ebf22804/manifest_decision.md`
- **Where Semantics Are Defined vs. Executed:**
  - **Protocol (`configs/experiments/week6_protocol.yaml`):** Declares bare `sha256` strings under `manifests.<name>.sha256` without explicitly naming `hash_algorithm`, `byte_representation`, `line_ending_policy`, or `hash_policy_version`.
  - **Executing Code (`src/week6_ablation_io.py::sha256_file()`, re-exported by `scripts/run_week6_ablation.py`, enforced by `tests/test_week6_infrastructure.py::test_manifest_hashes_match()`):** Strictly computes **SHA-256 over raw binary file bytes (`open(path, "rb")`)** with zero normalization.
  - **Repository Convention (`.gitattributes` L1–19):** Explicitly preserves CRLF raw bytes using `-text whitespace=cr-at-eol` (e.g., `data/ground_truth/events.jsonl`), but omitted `handoff/week5/dataset_manifest.json` and `data/negative_videos_manifest.json`.
- **Proposed Metadata Schema Addition (Non-Breaking, For Approval):** Add `integrity_policy` (`hash_policy_version: "1.1"`, `hash_algorithm: "SHA-256"`, `byte_representation: "raw_file_bytes"`, `line_ending_policy: "exact_crlf_preserved_via_gitattributes_minus_text"`, `normalization_allowed: false`) without changing any hash or manifest content.
- **Standalone Patch (`runs/week6_p0_integration_20261206_ebf22804/proposed_manifest_patch.patch`):**
  - Dry-run verified against `origin/main:.gitattributes` (identical to `HEAD:.gitattributes`): `git apply --check` = **`EXIT 0`**, `git apply` = **`EXIT 0`** (19 → 22 lines; adds only the 2 exact manifest paths, zero wildcards, zero mass renormalization, zero impact on GT/checkpoints/staged files).
  - **Expected Impact After Owner Commit:** Git blobs for `dataset_manifest.json` (`09bfdbc7...` LF → `b72e210b...` CRLF) and `negative_videos_manifest.json` (`3afc88d2...` LF → `5ba1855d...` CRLF) become byte-identical across Windows and Linux checkouts.

---

## 3. POSIX Linux CI Workflow (`PROPOSED` — `NOT_VERIFIED` on Real Linux)

- **Standalone Patch (`runs/week6_p0_integration_20261206_ebf22804/proposed_posix_ci_patch.patch`):**
  - Generated directly against `origin/main:.github/workflows/ci.yml` (`a00f0eae`) to avoid merge conflict with Week 8 CI edits.
  - Dry-run verified in isolated repo: `git apply --check` = **`EXIT 0`**, `git apply` = **`EXIT 0`**, `yaml.safe_load()` = **`VALID`** (jobs: `['test', 'posix-sec-f1-filesystem', 'windows-sec-f1-audit']`).
  - **Separation Enforced:**
    - `posix-sec-f1-filesystem` (`ubuntu-latest`): captures `env_metadata.json` (`uname`, kernel, Python, packages, OS flag support, Git SHA), runs mandatory POSIX real-filesystem SEC-F1 tests (symlink, `dir_fd`, `O_NOFOLLOW`, replace/unlink, FD cleanup, W3/W4 directory rename) with **zero skips added**, runs full Validation Gate + fail-closed suite, runs manifest parity & unit/mock tests in a separate step so mocks are never merged into the kernel verdict, and uploads logs + JUnit XML + `env_metadata.json` via `actions/upload-artifact@v4` (`if: always()`).
    - `windows-sec-f1-audit` (`windows-latest`): runs Windows unit/reparse & fail-closed suites explicitly marked as non-substituting for POSIX kernel verification.
  - **Execution Status:** **`NOT_VERIFIED`** (no local Linux/WSL/Docker; workflow patch not pushed).

---

## 4. SEC-F1 Threat Model & Residual Risks (`PARTIAL / BLOCKED`)

- **Full Threat Model:** `runs/week6_p0_integration_20261206_ebf22804/sec_f1_threat_model.md`
- **Key Findings:**
  1. **W3/W4 Double-Rename Out-and-Back (Same Inode):** Cannot be prevented by `openat`/`O_NOFOLLOW`/`stat`/`fstat` when an attacker has write/rename privileges inside `approved_root`. Continuous read-time containment is **NOT** claimed.
  2. **Required OS Permission Boundary:** Dedicated read-only bind/volume mount (no writable sibling mount) or strict immutable OS ownership/ACL (`chattr +i` on Linux / read-only NTFS ACL on Windows). `statvfs(ST_RDONLY)` alone is insufficient.
  3. **Safer Primitive Candidate:** Linux `openat2(2)` with `RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS | RESOLVE_NO_XDEV` for atomic kernel path resolution (still requires OS read-only boundary for post-open read-time containment).
  4. **Fail-Closed Rule:** `_open_media_file()` fails closed with `ENOTSUP` if POSIX `O_NOFOLLOW`/`O_DIRECTORY`/`dir_fd` are absent; Windows `_is_symlink_or_reparse_point()` rejects symlinks & NTFS reparse points (`FILE_ATTRIBUTE_REPARSE_POINT` / `st_reparse_tag`).
  5. **Residual Risks:** POSIX kernel verification (`HIGH` — `NOT_VERIFIED`), W3/W4 double-rename under local writer (`MEDIUM` — requires OS boundary), Windows pre-open micro-window & unprivileged OS symlink/junction testability (`MEDIUM` — `WinError 1314`, `mklink /J` Access Denied).

---

## 5. Integration Conflict Matrix (`fix-4` vs `origin/main` & Week 8 Branches)

Full CSV: `runs/week6_p0_integration_20261206_ebf22804/integration_conflict_matrix.csv` (29 rows analyzed).

| Category | Count | Key P0 Files | Week 8 Branch Overlap | Recommended Handling |
| :--- | :---: | :--- | :--- | :--- |
| **`INDEPENDENT_SAFE_ADDITIVE`** | **8** | `tests/test_week6_manifest_hash_parity.py`, `tests/test_sec_f1_windows_reparse_and_invariants.py`, `tests/test_week6_gate_fail_closed.py`, `tests/test_webcam_capture_regression.py`, `tests/test_week6_export_safety.py`, `tests/test_week6_failure_catalog.py`, `WEEK6_P0_CLOSURE_REPORT.md`, `WEEK6_P0_INTEGRATION_PREPARATION.md` | `NONE` | Safe to integrate cleanly onto a new branch from `origin/main` |
| **`INDEPENDENT_SAFE_MODIFICATION`** | **5** | `scripts/validate_week6_gate.py`, `tests/test_validation_gate.py`, `tests/test_camera_tracker_isolation.py`, `scripts/export_and_benchmark_models.py`, (+1 committed) | `NONE` | Safe to port cleanly onto `origin/main` (zero Week 8 overlap) |
| **`PROPOSED_PATCH_ONLY`** | **1** | `.gitattributes` | `NONE` | Apply `proposed_manifest_patch.patch` + re-stage 2 manifests in owner commit |
| **`CONFLICT_REQUIRES_CAREFUL_MERGE`** | **7** | `.github/workflows/ci.yml`, `src/camera_manager.py`, `src/detector.py`, `tests/test_week6_infrastructure.py`, (+3 committed) | `week8/final-integration`, `week8/final-integration-closure`, `week8/rc-7d6cb0ac` | For CI: apply `proposed_posix_ci_patch.patch` directly to `origin/main`; for `camera_manager.py`/`detector.py`/`test_week6_infrastructure.py`: selective port onto `origin/main` |
| **`DO_NOT_INTEGRATE_STAGED_OR_MM`** | **4** | `scripts/run_week6_ablation.py` (`MM`), `tests/test_week6_ablation_execution_guard.py` (`MM`), (+2 staged) | `week8/final-integration`, `week8/final-integration-closure` | **Keep untouched** until owner reviews all 39 staged files |
| **`ALREADY_IN_SYNC_WITH_MAIN`** | **4** | Already identical to `origin/main` | N/A | No action needed |

---

## 6. Independent Test Execution Results (`Windows-10-10.0.26300-SP0`, Python `3.10.11`)

Raw JSON: `runs/week6_p0_integration_20261206_ebf22804/test_summary.json` (total: **`229 passed, 11 failed, 0 errors, 0 skipped`**).

| Test File | Exit Code | Passed | Failed | Skipped | Duration | Notes |
| :--- | :---: | ---: | ---: | ---: | ---: | :--- |
| `tests/test_week6_manifest_hash_parity.py` | **`0`** | 5 | 0 | 0 | 2.55s | `PASS` (raw-byte contract, mismatch, missing, non-mutation, zero semantic drift) |
| `tests/test_sec_f1_windows_reparse_and_invariants.py` | **`0`** | 3 | 0 | 0 | 2.03s | `PASS` (unit/mock Windows NTFS reparse-point checks) |
| `tests/test_week6_gate_fail_closed.py` | **`0`** | 5 | 0 | 0 | 11.65s | `PASS` (legacy CSV fail-closed exposure & protocol bindings) |
| `tests/test_validation_gate.py` | **`1`** | 200 | 11 | 0 | 56.09s | `PARTIAL`: 5 × `WinError 1314` symlinks + 6 × `WinError 5/32` open-handle locks (`0` unclassified) |
| `tests/test_week6_infrastructure.py` | **`0`** | 16 | 0 | 0 | 8.81s | `PASS` on Windows (Linux `test_manifest_hashes_match` requires `proposed_manifest_patch.patch` commit) |

---

## 7. Required Owner Approvals Before Execution

1. **Approve Branching & Integration Path:** Create a clean integration branch from `origin/main` (`a00f0eae`), port the `INDEPENDENT_SAFE` SEC-F1/test files, selectively apply the webcam `release()` fix to `origin/main:src/camera_manager.py`, and leave `fix-4`'s 39 staged files & 2 `MM` files untouched.
2. **Approve Manifest Parity Patch (`proposed_manifest_patch.patch`) + Optional `integrity_policy` Metadata:** Apply `.gitattributes` patch and commit re-staged CRLF blobs for `handoff/week5/dataset_manifest.json` and `data/negative_videos_manifest.json`.
3. **Approve POSIX CI Workflow Patch (`proposed_posix_ci_patch.patch`) & Push:** Apply patch to `origin/main:.github/workflows/ci.yml` and push the integration branch so GitHub Actions executes `posix-sec-f1-filesystem` on real `ubuntu-latest` and uploads logs/JUnit XML/`env_metadata.json`.
4. **Approve OS Deployment Boundary for SEC-F1 W3/W4:** Provision `datasets/negative_videos` on a read-only mount/ACL when running formal audits.
5. **Human Scientific Review (Separate from Code P0):** Complete dual-human Verification Gate (`5/5` val positive events, `13` negative videos + `~3.60 h` exposure shortfall) before unblocking Phase 3.

---

## 8. Final Handoff Verification Addendum (`2026-12-06`)

### 8.1 Explanation of Earlier Remote-Branch Verification Exit Code `1`
- **Attempt 1 (Sandboxed):** `git ls-remote --heads origin` returned **`exit 1`** (`fatal: unable to access 'https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git/': Could not resolve host: github.com`). Root cause: standard execution sandbox blocks outbound DNS/network access; this was an environment boundary, not a repository or remote outage.
- **Attempt 2 (Unsandboxed Network Query):** `git ls-remote --heads origin` returned **`exit 0`**, returning all 6 remote heads (`main` `a00f0eae...`, `publish/week6-hardening` `7d6cb0ac...`, `release/week6-engineering-selective` `dd46fc22...`, `week8/final-integration` `4dab524f...`, `week8/final-integration-closure` `700e564c...`, `week8/rc-7d6cb0ac` `53bf2002...`) and proving `refs/heads/fix-4` is absent on `origin`.

### 8.2 Strict Isolated Patch Verification Against Exact Base SHA `a00f0eaea625612039ae767de5420deea205fa26`
- **Isolation Method:** Read-only `git archive --format=tar a00f0eaea625612039ae767de5420deea205fa26` extracted to an isolated temporary git repository in scratch (`git worktree add` directly inside the sandbox returned `exit 128: Permission denied` on primary `.git/worktrees/`, confirming primary `.git/` remained strictly read-only).
- **`proposed_manifest_patch.patch`:** Strict `git apply --check` (no `--ignore-whitespace`) = **`EXIT 0`**; `git apply` = **`EXIT 0`** on exact `a00f0eae:.gitattributes`.
- **`proposed_posix_ci_patch.patch`:** Strict `git apply --check` = **`EXIT 0`**; `git apply` = **`EXIT 0`** on exact `a00f0eae:.github/workflows/ci.yml`; `yaml.safe_load()` = **`PASS`** (`triggers: ['push', 'pull_request', 'workflow_dispatch']`, jobs: `test` [ubuntu-latest, 7 steps], `posix-sec-f1-filesystem` [ubuntu-latest, 8 steps, `upload-artifact@v4`], `windows-sec-f1-audit` [windows-latest, 5 steps, `upload-artifact@v4`]).
- **Working Branch Safety:** Neither patch was applied to local `fix-4`.

### 8.3 Separated Verification Matrix (Windows vs. POSIX vs. Mock vs. Real FS)
| Verification Dimension | Status | Exact Results | Evidence Path |
| :--- | :--- | :--- | :--- |
| **Windows Real Filesystem & Repo Tests** | **`PARTIAL`** | `test_week6_manifest_hash_parity.py`: 5/5 (`exit 0`); `test_week6_infrastructure.py`: 16/16 (`exit 0`); `test_validation_gate.py`: 200 passed, 11 failed (`exit 1` — 5× `WinError 1314`, 6× `WinError 5/32`, 0 unclassified) | `runs/week6_p0_integration_20261206_ebf22804/logs/*.log`, `test_summary.json` |
| **Linux / POSIX Real Filesystem Tests** | **`NOT_VERIFIED` (`NOT_RUN`)** | 0/0/0 — no local Linux/WSL/Docker; CI patch unpushed pending owner approval | `runs/week6_p0_integration_20261206_ebf22804/test_summary.json` |
| **Mocked / Unit Security Tests** | **`PASS`** *(does NOT verify kernel)* | `test_sec_f1_windows_reparse_and_invariants.py`: 3/3 (`exit 0`); `test_week6_gate_fail_closed.py`: 5/5 (`exit 0`) | `runs/week6_p0_integration_20261206_ebf22804/logs/*.log` |
| **Proposed Manifest & POSIX CI Patches** | **`PASS` (Syntax & `git apply --check`)** / **`NOT_RUN` (Remote CI)** | Strict `git apply --check` `exit 0` on both against `a00f0eae`; YAML `PASS` | `proposed_manifest_patch.patch`, `proposed_posix_ci_patch.patch` |
| **Git Safety Invariants (39 Staged + 2 MM)** | **`PASS`** | `HEAD=ebf22804...`, `fix-4`, staged diff `1,754,036 B` (`b3c7bf51...`), both MM files unchanged, `git diff --check` `exit 0` | `artifact_sha256.txt` |
| **Scientific Validation Gate** | **`BLOCKED`** | `phase_3_eligible=false`, 0/5 positive GT agreed, 0/13 negative human-verified, 0.0/5.0 h FAR exposure | `runs/week6_exec_20261206_ebf22804/gate/validation_gate_result.json` |
