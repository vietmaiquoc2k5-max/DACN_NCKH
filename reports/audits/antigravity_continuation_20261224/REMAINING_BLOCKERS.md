# FireWatch — Remaining Blockers (2026-12-24)

All blockers below are verified against `main@a47d2070`, `origin/main@862c2b74`, and `week6/technical-closure-20261208@6bde974f`. No blocker status has been downgraded or bypassed.

## P0 — Scientific & Human Governance Blockers (Hard Gate)

1. **Scientific Gate `BLOCKED` (`phase_3_eligible=false`, `signed_scope_present=false`):**
   - Official MT2 (3-seed + Test), MT3 (OP lock, FAR/Recall/Delay, ablations), and MT4 (3 DA strategies + video eval) remain locked (`NOT_RUN`) until admissible evidence passes preflight and owner signs scope + scoped training/evaluation permit.
2. **Positive Ground Truth (`0/5` eligible):**
   - `VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE` lack admissible native V2 intervals and official V2 approval.
   - `VAL_POS_08_SMOKE` retains two locked V1 reviews pending independent reviewer verification.
3. **Negative Exposure (`0 / 18,000 s` eligible):**
   - 3 priority negative sources lack owner references; rights, privacy, physical source/session, split isolation, and canonical evidence must be approved before counting exposure toward the 18,000 s MT1/MT3 requirement.
4. **Error Catalog (`0/50` verified):**
   - M0 PTS R2 is technically `CLOSED` (`34/34` released, `4` held: `ERR_038`, `ERR_040`, `ERR_044`, `ERR_052`), but PTS release establishes timestamp eligibility only. Independent human error review & adjudication (≥ 50 non-Test cases) is still required.
5. **Checkpoint Provenance & Rights:**
   - `M0` (`f3631798...`): `HOLD_NO_TRAINING_SOURCE_COMMIT`.
   - `Strategy C` (`356a288f...`): `OWNER_REVIEW_EMBEDDED_HEAD_CLEAN_TREE_EVIDENCE_MISSING` (and `strategy_c_best.pt` missing on `main` checkout).
   - `D-Fire` 257 near-duplicate groups & `VN` 10% cross-check sample require owner rights/audit sign-off.

## P1 — Technical & Branch Reconciliation Blockers

1. **Branch Divergence (`main` vs `origin/main` vs `week6/technical-closure-20261208`):**
   - Local `main` (`a47d2070`) is 9 commits behind `origin/main` (`862c2b74`).
   - `week6/technical-closure-20261208` (`6bde974f`) is `146` commits ahead of merge-base `3f9ee7d8` and has NOT been selectively integrated into `main` (OpenVINO/TensorRT native backends & latest Studio PTS R2 fixes live on Week 6).
2. **Windows CRLF Line-Ending Mismatch in `test_tc38_39_scientific_artifacts`:**
   - `configs/runtime/week7_baseline_provisional.json` matches the pinned SHA-256 (`96bf7adf...`) with LF endings, but Windows `core.autocrlf=true` checks it out with CRLF (`9eb00d47...`), causing `test_voice_v1.py::test_tc38_39_scientific_artifacts` to fail on Windows.
3. **Cross-Branch Artifact Dependency in `test_week6_m0_catalog_rebuild.py`:**
   - Local `runs/benchmarks/week6_m0_catalog_rebuild/artifact_sha256.txt` references `reports/audits/week6/WEEK6_M0_ERROR_CATALOG_REBUILD.md`, which is tracked on `week6/technical-closure-20261208` but absent on `main@a47d2070`, causing `test_10_manifest_and_artifacts_have_verified_sha256` to fail on `main`.
4. **Field MT5 Verification (`UNVERIFIED`):**
   - End-to-end Telegram alert with photo reaching a real phone in `≤ 5 s` after confirmation, live SMTP, live field RTSP camera, and field GPS remain unverified (`DEFERRED_BY_USER` / requires owner credentials and live test permission).
   - Full-pipeline RTSP benchmark for OpenVINO/TensorRT (beyond local 4-AVI detector/scheduler benchmark) is `NOT_RUN`.
