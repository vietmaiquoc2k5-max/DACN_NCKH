# FireWatch Week 6 · V6 MT4 Domain Adaptation Readiness (Read-Only) (`week6_closure_v6_20261212T010847Z`)

**Status:** **PARTIAL** (Pilot seed 42 contracts/hashes verified; missed MT4 targets on Val; Seeds `123`, `456` and Independent Test evaluation remain `NOT_RUN`).

## 1. Historical Pilot Seed 42 Re-Verified State ([raw/mt2_mt4_read_only_check.json](raw/mt2_mt4_read_only_check.json))

- **Baseline M0 Verified:** `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (`SHA-256 = f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`).
- **Pilot Strategy Checkpoints On Disk Verified:**
  - `run_full_finetune_seed42`: `weights SHA-256 = 11f460c7bc1408c3da9bd99fb9299da3d7b78c80ac3a36161b39a9652339050b`
  - `run_freeze_backbone_seed42`: `weights SHA-256 = 0fa658c2f041175b36bf33f2fcf59c055b1c19a12e057baf3d079ce4c70546cc`
  - `run_replay_20_percent_seed42`: `weights SHA-256 = 356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df`, `epochs_actually_completed = 30`, `frozen_state_before == frozen_state_after = cdc2c0fb7ea1d5ded905e37ac4a6a81ef184c20f79aba6343d6162015f3a1f05`.
- **Replay Composition (`run_replay_20_percent_seed42/training_receipt.json`):** `585` VN Train presentations + `147` D-Fire Train presentations (`ceil(585/4)`, `20.08%`), strictly disjoint from D-Fire Val/Test.

## 2. Target Gap vs MT4 Protocol Criteria

MT4 Proposal Criteria: `ΔVN mAP@0.5 >= +5.0 pp` AND `D-Fire mAP@0.5 forgetting <= 2.0 pp` (`src/domain_adaptation/eval_da.py`).

| Strategy (Pilot Seed 42 Val) | VN mAP@0.5 | ΔVN vs M0 (`0.4772`) | D-Fire mAP@0.5 | ΔD-Fire vs M0 (`0.8388`) | Compliance |
|---|---:|---:|---:|---:|---|
| Strategy A (Full Fine-tune) | `0.4760` | `-0.12 pp` | `0.7986` | `-4.02 pp` | FAIL (exceeds forgetting limit & drops VN) |
| Strategy B (Freeze Backbone) | `0.4719` | `-0.54 pp` | `0.8127` | `-2.60 pp` | FAIL |
| Strategy C (Freeze + 20% Replay) | `0.4930` | `+1.58 pp` | `0.8083` | `-3.05 pp` | **FAIL / PARTIAL** (`+1.58 < +5.0 pp` and `-3.05 < -2.0 pp`) |

## 3. Pending Work (Requires Approval + Validated Split/Lineage Lock)

1. Approve updated VN reviewed Train/Val manifests and resolve `PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED`.
2. Execute 3-seed runs (`42, 123, 456`) via `scripts/run_week5_domain_adaptation.py` under resource budget gate with validated augmentation/hyperparameter protocol to evaluate mean ± SD.
3. Keep Independent Test evaluation (`630` VN test images / `2,153` D-Fire test images) locked until Validation selection completes.
