# FIREWATCH — P0 CONTROLLED INTEGRATION BRANCH PREPARATION REPORT

- **Run ID:** `week6_p0_controlled_integration_20261206_a00f0eae`
- **Date (UTC):** `2026-12-06`
- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH` (`D:\DACN_NCKH`)
- **Base SHA (`origin/main`):** `a00f0eaea625612039ae767de5420deea205fa26` *(re-verified via live `git ls-remote --heads origin`, exit `0`; zero drift)*
- **Source Worktree (`fix-4`):** `ebf228043e1b7049821c0fbbd5acc35f032df123` *(100% untouched; 39 staged files & 2 `MM` files byte-for-byte intact)*
- **Source P0 Handoff:** `runs/week6_p0_integration_20261206_ebf22804/` *(`18/18` SHA-256 verified intact before run)*
- **Host Environment:** `Windows-10-10.0.26300-SP0` | Python `3.10.11` | `pytest 9.2.0` | `PyYAML 6.0.3` | `numpy 2.2.6` | `opencv-python 5.0.0` | `torch 2.5.1+cu121` | `ultralytics 8.4.190`
- **Overall Controlled Integration Preparation Status:** **`PARTIAL`** *(Isolated workspace build, strict 7-file `proposed_integration_diff.patch`, `git apply --check`, YAML/workflow validation, and `fix-4` invariants: **`PASS`**; isolated targeted tests on `a00f0eae` surfaced 2 concrete pre-push CI blockers + 11 expected Windows OS constraints: **`PARTIAL`**; Linux/POSIX execution: **`NOT_VERIFIED / NOT_RUN`**; Scientific Validation Gate: **`BLOCKED`** — NO release acceptance and NO Gate promotion).*

---

## 1. Remote Branch Head Re-Verification (Zero Unexpected Changes)

- **Attempt 1 (Sandboxed):** `git ls-remote --heads origin` → `exit 1` (`Could not resolve host: github.com`, standard sandbox network isolation).
- **Attempt 2 (Live Network Query):** `git ls-remote --heads origin` → **`exit 0`**:
  - `refs/heads/main`: `a00f0eaea625612039ae767de5420deea205fa26` (**MATCHES BASE**)
  - `refs/heads/publish/week6-hardening`: `7d6cb0ac38006d9028e0ce0fdc85c8297f766916`
  - `refs/heads/release/week6-engineering-selective`: `dd46fc22fbbcfd810353b4ea7de545abe1afdd769`
  - `refs/heads/week8/final-integration`: `4dab524f8d5e3fea88fd73a4c9000d4c30196ea`
  - `refs/heads/week8/final-integration-closure`: `700e564c737dfede65606960620106450c213d88`
  - `refs/heads/week8/rc-7d6cb0ac`: `53bf2002a06680c3696dad063b892d287c8a5935`
  - `refs/heads/fix-4`: **ABSENT** on remote `origin`.

---

## 2. Three-Way File Classification & Controlled Scope

Full CSV: `runs/week6_p0_controlled_integration_20261206_a00f0eae/integration_file_classification.csv`.

| Classification | Count | Files | Action Taken |
| :--- | :---: | :--- | :--- |
| **`INDEPENDENT_SAFE`** | **7** | `scripts/validate_week6_gate.py`, `tests/test_validation_gate.py`, `tests/test_week6_gate_fail_closed.py`, `tests/test_sec_f1_windows_reparse_and_invariants.py`, `tests/test_week6_manifest_hash_parity.py`, `.gitattributes` (via `proposed_manifest_patch.patch`), `.github/workflows/ci.yml` (via `proposed_posix_ci_patch.patch`) | **Included** in isolated `a00f0eae` workspace & combined `proposed_integration_diff.patch` |
| **`CONFLICT_REQUIRES_PORT`** | **6** | `src/camera_manager.py`, `src/detector.py`, `tests/test_week6_infrastructure.py`, `tests/test_webcam_capture_regression.py`, `tests/test_camera_tracker_isolation.py`, `scripts/export_and_benchmark_models.py` | **Excluded** (concurrent edits on `origin/main` / Week 8 affecting camera/detector/infra, or outside P0 scope) |
| **`DO_NOT_PORT`** | **7 groups** | `scripts/run_week6_ablation.py` (`MM`), `tests/test_week6_ablation_execution_guard.py` (`MM`), remaining `37` staged files on `fix-4`, user `sec_*.patch`, CLI typo files (`witch fix-4`, `-remote --heads origin`), P1/P2 scripts/tests, immutable GT/manifests/protocol/checkpoints | **Strictly excluded & untouched** |

---

## 3. Isolated Workspace Build & File-by-File Patch Verification (`PASS`)

- **Isolation Method:** Read-only `git archive --format=tar a00f0eaea625612039ae767de5420deea205fa26` (`20,418,560` bytes) extracted into isolated scratch directories (`ctrl_int_base_a00f0eae` & `ctrl_int_work_a00f0eae`) — zero writes to `D:\DACN_NCKH\.git/`, zero commits, zero modifications to `fix-4`.
- **Individual Patches Applied Inside Isolated Workspace ONLY:**
  - `proposed_manifest_patch.patch`: `git apply --check` = **`exit 0`**, `git apply` = **`exit 0`**.
  - `proposed_posix_ci_patch.patch`: `git apply --check` = **`exit 0`**, `git apply` = **`exit 0`**.
- **Combined Patch (`runs/week6_p0_controlled_integration_20261206_a00f0eae/proposed_integration_diff.patch`):**
  - Strictly verified against untouched base `a00f0eae`: **`git apply --check` = `exit 0`**.
  - `.github/workflows/ci.yml` parsed via `yaml.safe_load()`: **`PASS`** (`triggers: [push, pull_request, workflow_dispatch]`, `jobs: [test, posix-sec-f1-filesystem, windows-sec-f1-audit]`).
  - `.gitattributes` confirmed containing both exact manifest rules (`handoff/week5/dataset_manifest.json -text whitespace=cr-at-eol` and `data/negative_videos_manifest.json -text whitespace=cr-at-eol`).

---

## 4. Isolated Targeted Test Results on `a00f0eae` (Separated by OS & Category)

Raw JSON & logs: `runs/week6_p0_controlled_integration_20261206_a00f0eae/integration_test_summary.json` and `logs/*.log`.

| Category | Test Suite | Exit | Passed / Failed / Errors / Skipped | Exact Findings | Status |
| :--- | :--- | :---: | :---: | :--- | :---: |
| **Windows Mock / Unit** | `tests/test_sec_f1_windows_reparse_and_invariants.py` | **`0`** | `3 / 0 / 0 / 0` | All 3 Windows NTFS reparse-point unit checks passed on `a00f0eae` | **`PASS`** |
| **Windows Mock / Unit** | `tests/test_week6_gate_fail_closed.py` | **`2`** | `0 / 0 / 1 / 0` | **REAL INTEGRATION FINDING #1:** `ModuleNotFoundError: No module named 'test_validation_gate'` at `L12` because `a00f0eae` lacks `pytest.ini` adding `tests/` to `sys.path`. Requires `PYTHONPATH=.:tests` in CI or import path fix on integration branch! | **`FAIL` (Integration Blocker)** |
| **Windows Real FS** | `tests/test_week6_manifest_hash_parity.py` | **`1`** | `4 / 1 / 0 / 0` | 4/4 core raw-byte/mismatch/missing/non-mutation checks passed; `test_repo_manifests_have_zero_semantic_drift_vs_git_head` failed solely because scratch archive intentionally had no `.git/` directory (`git show HEAD:...` exit `128`). | **`PARTIAL`** |
| **Windows Real FS** | `tests/test_validation_gate.py` | **`1`** | `198 / 13 / 0 / 0` | 11 expected Windows OS privilege/locking failures (`5× WinError 1314`, `6× WinError 5/32`) **+ REAL INTEGRATION FINDING #2:** 2 tests (`test_sha256_on_disk_file_mismatch` L1294, `test_negative_existing_file_with_wrong_sha_is_hash_mismatch` L1393) returned `MISSING_FILE` instead of `HASH_MISMATCH` because they read untracked `ROOT/datasets/negative_videos/VN_NEG_03.mp4` (absent on ephemeral CI runners!). | **`PARTIAL` (CI Fixture Blocker)** |
| **Windows Real FS (a00f0eae baseline)** | `tests/test_week6_infrastructure.py` | **`1`** | `13 / 2 / 0 / 1` | `test_manifest_hashes_match` **PASSED** on Windows checkout; `test_protocol_checkpoint_hashes` **SKIPPED** (`strategy_c_best.pt` gitignored); 2 failures (`test_error_catalog_exists_and_schema_valid`, `test_reviewer_status_strictly_pending`) solely because `data/error_cases_catalog.csv` was omitted from the partial archive pathspec. | **`PARTIAL`** |
| **Linux / POSIX Real FS** | `posix-sec-f1-filesystem` (Ubuntu) | — | `0 / 0 / 0 / 0` | No local Linux/WSL/Docker; branch not pushed. | **`NOT_VERIFIED` (`NOT_RUN`)** |

---

## 5. Actionable Pre-Push Blockers Caught by This Isolated Rehearsal

1. **Blocker CI-1 (`test_week6_gate_fail_closed.py` import path on `origin/main`):** Add `PYTHONPATH=.:tests` to the pytest invocations in `posix-sec-f1-filesystem` & `windows-sec-f1-audit` (or insert `Path(__file__).resolve().parent` into `sys.path` in `test_week6_gate_fail_closed.py` on the integration branch).
2. **Blocker CI-2 (`test_validation_gate.py` L1294 & L1393 untracked `VN_NEG_03.mp4` dependency):** On ephemeral Ubuntu CI runners, `datasets/negative_videos/VN_NEG_03.mp4` does not exist in Git. Those 2 tests must be refactored on the integration branch to use `tmp_path` fixtures so `posix-sec-f1-filesystem` reaches `211/211 PASS` on Ubuntu.
3. **Blocker CI-3 (Manifest CRLF Re-Stage Commit):** Applying `proposed_manifest_patch.patch` updates `.gitattributes` only; the owner must explicitly re-stage `handoff/week5/dataset_manifest.json` and `data/negative_videos_manifest.json` from CRLF bytes before committing so Linux checkouts receive CRLF blobs.
4. **Blocker CI-4 (Real Linux Execution):** Required before SEC-F1 POSIX kernel verification can leave `NOT_VERIFIED`.
5. **Blocker SCI-1 (Scientific Validation Gate):** Remains **`BLOCKED`** (`phase_3_eligible = false`; 0/5 val positive GT, 0/13 negative human-verified, 0.0/5.0 h exposure).

---

## 6. Operational Plans & Invariant Guarantee

- **Linux CI Execution Plan & SEC-F1 Checklist:** `runs/week6_p0_controlled_integration_20261206_a00f0eae/linux_ci_execution_plan.md`
- **Rollback Plan:** `runs/week6_p0_controlled_integration_20261206_a00f0eae/rollback_plan.md`
- **`fix-4` Git Invariants:** Verified byte-for-byte intact after completion (`HEAD = ebf228043e1b7049821c0fbbd5acc35f032df123`, `39` staged files `b3c7bf51...`, both `MM` files untouched, `git diff --check` exit `0`).
