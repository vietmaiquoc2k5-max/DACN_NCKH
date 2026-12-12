# FireWatch Week 6 · V6 Scientific Gate Audit (Read-Only) (`week6_closure_v6_20261212T010847Z`)

**Status:** **SCIENTIFIC BLOCKED** (`phase_3_eligible = false`, `Validation Gate status: BLOCKED`, fail-closed verified).

## 1. Read-Only Auditor Output ([validation_gate_result.json](raw/gate_audit/validation_gate_result.json) · [validation_gate_final_report.md](raw/gate_audit/validation_gate_final_report.md))

Executed `.venv/Scripts/python.exe -B -m scripts.validate_week6_gate` (exit `0`, zero modifications to GT, timestamps, splits, or membership):

| Gate Requirement | Measured V6 Status | Threshold Required | Verdict |
|---|---|---|---|
| `phase_3_eligible` | `false` | `true` | **BLOCKED** |
| Positive Events Consensus | `0 / 5` | `5 / 5` independent human-reviewed + coordinator consensus | **BLOCKED** (`POS_07` `+6.400s` & `POS_08` `+15.094s` offset anomalies preserved untouched) |
| Verified Negative Videos | `0 / 13` | `>= 13` (`NORMAL_EOF` + full-view human attestation) | **BLOCKED** (`VN_NEG_48 = FAIL_TRUNCATED_STREAM`; legacy `PASS_OPENCV_PROBE_UNVERIFIED_EOF` inadmissible) |
| Admissible Negative Exposure | `0.0000 h` | `>= 5.0 h` Validation exposure | **BLOCKED** |
| False Alarm Rate (FAR/h) | **UNDEFINED** (`exposure = 0`) | `< baseline FAR` by `>= 50%` | **NOT_VERIFIED / PROVISIONAL** |
| Operating Point Status | `PROVISIONAL` (`conf=0.35, K=3, N=8, feat=0.02`) | Gate-certified Validation unlock | **NOT_RUN** (Phase 3 MT3 ablation locked) |

## 2. Dataset Lineage Read-Only Re-Verification

- **D-Fire Disk Counts:** `17,221 Train / 4,700 Val / 2,153 Test` (`PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED` blocker remains open due to 2,547 Train/Val exact-byte cross-groups and unverified historical training commit/dataset content digest).
- **VN Dataset Manifest Counts:** `1,868 Train / 623 Val / 630 Test` (video-level 60/20/20 split, face/plate anonymized).
- **Fail-Closed Guarantee Verified:** All `tests/test_week6_gate_fail_closed.py` & CI Step 9 tests passed (`exit=0`); synthetic positive/negative approvals and Phase 3 ablation runs remain strictly locked out.
