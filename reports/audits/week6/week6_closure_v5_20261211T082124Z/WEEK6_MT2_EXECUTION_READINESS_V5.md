# MT2 · Execution readiness V5

**PARTIAL.** The inventory reconciles existing detector runs against the archived D-Fire Test receipt. The frozen cohort, training-source commit, and training-time dataset-content digest still require approval and lineage confirmation. Validation selection and the final held-out Test evaluation are gated.

| Detector family | Variant | Historical seeds | Planned seeds |
|---|---|---|---|
| YOLOv8 | yolov8n | 42, 123, 456 | |
| YOLOv8 | yolov8s | | 42, 123, 456 |
| YOLO11 | yolo11n | 123, 456 | 42 |
| YOLO11 | yolo11s | | 42, 123, 456 |
| RT-DETR | rtdetr-l | | 42, 123, 456 |
| Fourth independent family | Requires protocol owner decision | | Requires 3 approved seeds |

The 10 planned runs cover the existing proposal inventory. A fourth independent family adds three more runs once approved. The two size variants within each YOLO family count as comparisons within that family. The five measured runs, per-class metrics and SHA pins originate from the historical receipt at `deliverables/week6/mt2_standardized_eval_20261208.json` (run `week6_mt2_test_eval_20261208_r1`, source `ec6656eb4ef029188ae33c481a21aa94cbec41cd`). YOLOv8n reported historical mAP50 0.76670 ± 0.00051. YOLO11n reported 0.76856 ± 0.00038 over two seeds. See [current checkpoint and configuration inventory](raw/mt2_supplement.json).

After approval, assign a fresh run ID per row in [the execution matrix](MT2_EXECUTION_PLAN.csv). Pin the source SHA, initialization weights SHA, exact Train/Val image and label manifest digest, device, effective batch, hyperparameters and seed, and preserve args.yaml, logs, exit code and checkpoints. Use Val to make selections. The current standardized evaluator enumerates five historical YOLO checkpoints and its B1 image evaluation explicitly targets Test, including when detector evaluation uses Val. Use a Val-only detector command scoped to the approved checkpoints for selection, then lock the evaluation inventory and run the independent Test evaluation with per-class P/R/AP, mAP50/mAP50:95, FPS, and sample mean ± SD across exactly three seeds. Require D-Fire Test mAP50 ≥0.75 per approved protocol.

## Baselines

- B1 uses HSV/YCbCr and a per-detector MOG2 background subtractor when `use_motion=True`. The historical 2,153-image evaluation disabled motion. V5 uses the first 120 consecutive frames of the existing Val clip VN_NEG_03 for a separately logged motion code-path check. Ground-truth metrics require approved labeled video and a fixed motion warmup and evaluation window. [B1 receipt](raw/mt2_supplement.json)
- B2 defines MobileNetV3-Small with a two-logit head, sigmoid probabilities, `0=smoke` and `1=fire`, with 224×224 ImageNet normalization. The inference wrapper initializes an ImageNet backbone and a new classification head when weights are missing. Evaluation requires the approved trained state dict, verified file hash, per-class and micro/macro multilabel metrics, thresholds selected on Val, and FPS. The expected `models/mobilenetv3_b2.pt` remains missing. Report B2 as frame-level classification with its own metrics.

