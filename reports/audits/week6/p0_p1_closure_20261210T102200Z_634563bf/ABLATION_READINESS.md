# Ablation Execution Readiness & Fail-Closed Guard Audit (P1.5)

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Source Commit SHA:** `634563bfda03fab08ad61f78ff5e038177b9d67f`
- **Execution Mode:** `PREPARATION_AND_DRY_RUN_ONLY` (Zero real Val/Test ablation executed because Gate=`BLOCKED`, `phase_3_eligible=false`)
- **Primary Script & Config:**
  - `D:\DACN_NCKH\scripts\run_week6_ablation.py`
  - `D:\DACN_NCKH\configs\experiments\week6_protocol.yaml` (SHA-256 `25f1a8386505336a8dfe4b18cd1e950f5133e4e6b890c1d79e3d79a855d273ba`)
  - `D:\DACN_NCKH\runs\benchmarks\week5_domain_adaptation\final_gpu_handoff\checkpoints\strategy_c_best.pt` (SHA-256 `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df`)

## 1. Live Guard Verification Results (Executed in This Run)

| Check Case | Exact Command (with `--output-dir` in Audit Dir) | Expected Behavior | Observed Exit Code | Observed Result | Verdict |
|---|---|---|---|---|---|
| **1. Gate Block Guard** | `python -B -m scripts.run_week6_ablation --gate-result D:\...\gate\validation_gate_result.json --phase3-approved --output-dir D:\...\ablation_guard_test` | Fail-closed refusal even if `--phase3-approved` is forced | **`1`** | Refused with `VALIDATION_GATE_BLOCKED` (`phase_3_eligible=false`) | **`PASS`** |
| **2. Test Split Guard** | `python -B -m scripts.run_week6_ablation --split test --output-dir D:\...\ablation_guard_test` | Refuse tuning/ablation on `test` split | **`1`** | Refused with `TEST_SPLIT_FORBIDDEN_FOR_TUNING` | **`PASS`** |
| **3. Dry-Run Contract** | `python -B -m scripts.run_week6_ablation --dry-run --output-dir D:\...\ablation_dryrun` | Plan 9 runs without scientific execution | **`0`** | Generated `ablation_results.json` & `.csv` (`total_planned_runs=9`, `event_level_status=BLOCKED`, `operating_point_status=PROVISIONAL`, M0 C SHA `356a288f...`) | **`PASS`** |

## 2. Planned 9-Run Ablation Matrix (Locked Config Templates in `week6_protocol.yaml`)
- **Axis `imgsz` (`conf=0.35, k=3, n=8`):** `416`, `640`, `960`
- **Axis `conf` (`imgsz=640, k=3, n=8`):** `0.25`, `0.35`, `0.50`
- **Axis `k/N` / temporal window (`imgsz=640, conf=0.35`):** `(2,6)`, `(3,8)`, `(4,10)`
- Each run generates an isolated deterministic `run_id` (`ablation_<axis>_<val>_<config_hash>`), binds `protocol_sha256`, `data_yaml_sha256`, `model_sha256`, and locks OP on **Val ONLY** before Test.

## 3. Reproducibility Checklist Before Real Execution
1. `validate_week6_gate` MUST return `validation_gate_status == "VERIFIED"` AND `phase_3_eligible == true` (`5/5` agreed positive Val events, all clean Val negatives approved totaling `>= 5.0h` admissible exposure).
2. Human owner must lock whether Strategy C (`356a288f...` — pilot failed `+1.58% VN / -3.05% D-Fire`) or a retrained M0/MT4 checkpoint is evaluated.
3. Execution command only after Gate opens:
   `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m scripts.run_week6_ablation --split val --gate-result <GATE_VERIFIED_JSON> --output-dir runs/ablation/week6_<RUN_ID>`
4. **Never pass `--split test`** to `run_week6_ablation.py`.
