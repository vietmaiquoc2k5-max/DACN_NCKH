# MT4 — Mức sẵn sàng bằng chứng

Ba cấu hình có artifact pilot trên validation, seed 42. Protocol chuẩn bị ba seed 42, 123, 456, điểm khởi tạo M0 chung `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` và chiến lược freeze có neck/head trainable. Kiểm tra hiện tại chỉ đọc artifact. Phạm vi comparison là `validation`, trạng thái chọn là `NOT_SELECTED_REQUIRES_LOCKED_VIDEO_ACCEPTANCE`.

| Pilot | Seed | VN mAP50 | Delta VN (điểm %) | D-Fire mAP50 | Delta D-Fire (điểm %) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 42 | 0.47723 | +0.00 | 0.83877 | +0.00 |
| freeze_backbone | 42 | 0.47187 | -0.54 | 0.81272 | -2.60 |
| full_finetune | 42 | 0.47598 | -0.12 | 0.79857 | -4.02 |
| replay_20_percent | 42 | 0.49304 | +1.58 | 0.80832 | -3.05 |

Replay 20% đạt +1,58 điểm phần trăm VN và −3,05 điểm phần trăm D-Fire, so với tiêu chí +5 điểm và giới hạn suy giảm 2 điểm. Pilot `FAIL_ACCEPTANCE` theo các ngưỡng này. Hai seed bổ sung, independent Test và FAR/recall/delay đủ điều kiện khoa học `NOT_VERIFIED`. MT3 và ablation phụ thuộc Gate `NOT_RUN`.

| Checkpoint pilot | SHA-256 hiện tại | Training receipt khớp báo cáo |
| --- | --- | --- |
| full_finetune | `11f460c7bc1408c3da9bd99fb9299da3d7b78c80ac3a36161b39a9652339050b` | MATCH |
| freeze_backbone | `0fa658c2f041175b36bf33f2fcf59c055b1c19a12e057baf3d079ce4c70546cc` | MATCH |
| replay_20_percent | `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df` | MATCH |

| Input được comparison ghim | SHA hiện tại |
| --- | --- |
| `handoff/week5/dataset_manifest.json` | MATCH |
| `handoff/week5/protocol.json` | MATCH |
| `runs/benchmarks/week5_domain_adaptation/execution_20261116/baseline/baseline_receipt.json` | MATCH |
| `runs/benchmarks/week5_domain_adaptation/gpu_training/run_full_finetune_seed42/training_receipt.json` | MATCH |
| `runs/benchmarks/week5_domain_adaptation/gpu_training/run_full_finetune_seed42/locked_inputs.json` | MATCH |
| `runs/benchmarks/week5_domain_adaptation/gpu_training/run_freeze_backbone_seed42/training_receipt.json` | MATCH |
| `runs/benchmarks/week5_domain_adaptation/gpu_training/run_freeze_backbone_seed42/locked_inputs.json` | MATCH |
| `runs/benchmarks/week5_domain_adaptation/gpu_training/run_replay_20_percent_seed42/training_receipt.json` | MATCH |
| `runs/benchmarks/week5_domain_adaptation/gpu_training/run_replay_20_percent_seed42/locked_inputs.json` | MATCH |

Nguồn: `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv`, `comparison.json` và `configs/research/week5_execution_protocol_v2.json`. Comparison CSV SHA `5394a5c203d95887335c8af6aac2dc994fa352e1869d6e5f0d62d20a6b323d65`.
