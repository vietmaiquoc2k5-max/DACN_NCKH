# FireWatch Week 6 · V6 POSIX & Windows Regression Audit (`week6_closure_v6_20261212T010847Z`)

**Status:**
- **Local POSIX / Linux Runner Execution:** `NOT_RUN` (WSL not installed: `wsl -l -v` failed `exit=1`; Docker CLI absent on host PATH and default install location).
- **Local Windows Post-Edit Targeted & Broad Suites:** `EXECUTED` (Zero product/logic failures; all `11` failures belong to the Windows OS symlink/open-handle constraints in `tests/test_validation_gate.py`).

## 1. Local Windows Test Execution Matrix (Executed After All V6 Code Edits)

| Suite | Raw Log | Command Exit | Result Summary | Analysis |
|---|---|---:|---|---|
| Unit Export Parity (`tests/test_week6_export_parity_unit.py`) | [ci_step9.log](raw/ci_step9.log) | `0` | `15 passed` (included in Step 9) | Covers 3 new V6 optimization tests (`fast_blob`, OV properties, NMS staging). |
| CI Step 6 (`test_video_audit_and_consistency.py`, `test_poisson_ci.py`) | [ci_step6.log](raw/ci_step6.log) | `0` | `66 passed` | Exact CI Step 6 parity on Windows. |
| CI Step 7 (`unittest discover tests` with `YOLO_CONFIG_DIR`) | [ci_step7_with_cfg.log](raw/ci_step7_with_cfg.log) | `1` | `396 run, 4 errors, 2 skipped` | All `4` errors are `unittest` top-level `pytest.importorskip("fastapi")` (`_pytest.outcomes.Skipped` caught as `ImportError` by `unittest.loader`) because `fastapi` is absent in Windows `.venv` (installed in Ubuntu CI `requirements.txt`). |
| CI Step 8 (7 pytest suites) | [ci_step8.log](raw/ci_step8.log) | `0` | `45 passed, 1 skipped` | Skipped: `tests/test_week7_api.py` (`fastapi` absent in Windows `.venv`). |
| CI Step 9 (9 pytest suites) | [ci_step9.log](raw/ci_step9.log) | `0` | `132 passed, 0 skipped` | Full Week 6 EOF, parity, gate-fail-closed, catalog, metrics, guards PASS. |
| Validation Gate Standalone (`tests/test_validation_gate.py`) | [validation_gate.log](raw/validation_gate.log) | `1` | `200 passed, 11 failed` | Preserved fail-closed checks: 5 `WinError 1314` (symlink privilege) + 5 `WinError 5` + 1 `WinError 32` (NTFS open-handle lock). |
| Broad Windows Pytest Suite (`-m "not hardware and not external_service and not stability"`) | [broad_pytest.log](raw/broad_pytest.log) | `1` | `1,068 passed, 11 failed, 7 skipped, 4 deselected, 81 subtests` | `0` setup errors; exact same `11` Windows OS failures in `test_validation_gate.py`; `7` skipped (`4` fastapi, `2` `test_fix4_evidence_gates.py` sandbox git MSYS2 `0xC0000022`, `1` `test_week6_cohort.py` `WinError 1314`). |

## 2. Eleven Windows `test_validation_gate.py` Failures Classification

All 11 failing cases are preserved **unmodified** (zero skipping, zero relaxed assertions) because they test POSIX filesystem attack vectors against the Scientific Validation Gate:
- **5 × `WinError 1314`:** Symlink resolution inside/outside root, symlink loop, TOCTOU symlink swap, relative symlink escape (unprivileged Windows account lacks `SeCreateSymbolicLinkPrivilege`).
- **6 × `WinError 5` / `WinError 32`:** Threaded open-handle `os.replace`, `os.unlink`, and directory rename/double-rename races during file read (Windows NTFS kernel forbids renaming/unlinking paths with open file descriptors).

## 3. POSIX Requirement

- Ubuntu CI (`ubuntu-latest`) verified CI Steps 6–9 green on V5 (`48750991692`) and will be re-verified after pushing V6. Note `.github/workflows/ci.yml` executes Steps 6–9 and does **not** run `tests/test_validation_gate.py` directly on `ubuntu-latest`; standalone Linux/POSIX execution of `test_validation_gate.py` remains `NOT_RUN` on host and requires a Linux runner or WSL/CI addition authorized by CI owner.
