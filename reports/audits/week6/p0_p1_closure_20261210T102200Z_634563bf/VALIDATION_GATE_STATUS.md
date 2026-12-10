# Validation Gate & Scientific Integrity Status (P0 / MT1 / MT3 / MT4)

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Source Commit SHA:** `634563bfda03fab08ad61f78ff5e038177b9d67f`
- **Commands & Exit Codes:**
  - `python -B -m scripts.validate_week6_gate --output-dir D:\...\gate` -> `exit 0` (`validation_gate_status = "BLOCKED"`, `phase_3_eligible = false`)
  - `python -B -m scripts.validate_week6_validation_reviews --output-dir D:\...\review_precheck` -> `exit 0` (`validation_gate_status = "BLOCKED"`)
- **Output Receipt SHA-256:** `69754c101c299cdd57f39df05b9e069c64f3930e5117f9f5045399375e387bfc` (`gate/validation_gate_result.json`)

## 1. Exact Gate Metrics (`validation_gate_result.json`)

| Metric | Observed Value | Required Target | Status |
|---|---:|---:|---|
| `validation_gate_status` | **`BLOCKED`** | `VERIFIED` | **`BLOCKED`** |
| `phase_3_eligible` | **`false`** | `true` | **`BLOCKED`** |
| `positive_events_agreed` | **`0`** | `5` | **`BLOCKED`** (`0/5`, `annotator_02` missing + `POS_07/08/17/18` source collision) |
| `negative_videos_verified` | **`0`** | `13` | **`BLOCKED`** (`1 NORMAL_EOF`, `11 UNKNOWN_EOF`, `1 DECODE_ERROR VN_NEG_48`, `0` human-signed) |
| `admissible_far_exposure_hours` | **`0.0`** | `5.0` | **`BLOCKED`** (shortfall `5.0h`; even all `12` clean Val videos only sum to `1.4019h` = `5,046.89s`) |
| `far_per_hour` (MT3) | **`UNDEFINED`** | `>= 50% reduction` | **`BLOCKED / UNDEFINED`** (`0.0h` admissible exposure -> NEVER report `0`) |
| `operating_point_status` | **`PROVISIONAL`** | `OFFICIAL` (locked pre-Test) | **`PROVISIONAL`** |

## 2. Domain Adaptation (MT4) Reconciliation (No Hiding Pilot Results)
- Source: `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv` & `reports/audits/week6/next_blocker_execution_20261210_150030/mt4_pilot_reconciliation.json`.
- Three strategies initialized from common M0 `f3631798...` (`seed 42` pilot, `scope = validation`):
  1. Full fine-tuning
  2. Freeze backbone (`trainable_modules=[12,15,16,18,19,21,22]`), train neck/head
  3. Freeze + Replay 20% D-Fire (`147/732` images/epoch ≈ `20.08%`, checkpoint `strategy_c_best.pt` `356a288f...`): **`+1.58 percentage points VN` and `-3.05 percentage points D-Fire`**, which **FAILED** both proposal thresholds (`>= +5 pts VN` and `<= -2 pts D-Fire drop`).
- Missing for MT4 acceptance: `seeds 123 & 456`, independent Test evaluation (strictly post-Gate/post-OP-lock), and video-level evaluation.

## 3. Fail-Closed Guarantees Intact
- `phase_3_eligible` remains **`false`**; zero GT lines, splits, timestamps, reviewers, or manifests were altered.
