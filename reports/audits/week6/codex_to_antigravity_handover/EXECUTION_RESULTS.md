# Execution Results — Codex Handover Verification (2026-12-24)

## 1. Commands Executed by Antigravity on `D:\DACN_NCKH_WEEK6`

| # | Scope | Command | Result | Exit Code | Raw Log |
|---|---|---|---|---:|---|
| 1 | Verify Codex uncommitted M0 review queue test | `Set-Location D:\DACN_NCKH_WEEK6; .venv\Scripts\python.exe -m pytest -v tests/test_gt_studio_m0_reviews.py` | **`9 passed in 7.35 s`** (`PASS`) | `0` | stdout verified |
| 2 | 6-suite Week 6 targeted regression (M0, V12.5, catalog validator, fail-closed Gate, positive remediation, canonical policy) | `Set-Location D:\DACN_NCKH_WEEK6; .venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_gt_studio_m0_reviews.py tests/test_week6_v125_execution.py tests/test_week6_failure_catalog_validator.py tests/test_week6_gate_fail_closed.py tests/test_gt_studio_positive_remediation.py tests/test_week6_canonical_policy_v11.py` | **`70 passed, 7 subtests passed in 38.70 s`** (`PASS`) | `0` | `reports/audits/week6/codex_to_antigravity_handover/logs/week6_handover_targeted_regression.log` |

## 2. Inherited Verified Execution Records from Codex (Not Re-Run Unnecessarily)

- **GitHub Actions CI (`6bde974f`):** `runs/51554955357` — `studio-browser: success`, `windows-week6: success`, `test: success`.
- **Export & Engine Parity Readback:** `11/11` ONNX/OpenVINO/TensorRT files match pinned SHA-256 (`m0_fp16_strongly_typed_b4_seed42.engine`: `overall_pass = true`).
- **4-RTSP Loopback Staging (60 s, 8 FPS cap):** `7.80–7.817 FPS`, `p95 = 94–109 ms`, `0` reconnects, `0` memory warnings.
- **Training Lineage Materialization Preflight:** `33,140/33,140` paths found (`0` unresolved, `not_materialized = true`).
- **Antigravity V2 Full Regression (`audit/continuation-20261224@2ba6ce3d`):** `1,690 passed, 0 failed, 0 errors, 15 skipped, exit 0`.
