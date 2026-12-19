# Verification results

Windows, repository Python 3.10.11 and pytest 9.2.0.

| Run | Exit code | Result |
| --- | --- | --- |
| [SYMLINK_PROBE](raw/SYMLINK_PROBE.log) | 0 | Disposable symlink creation completed |
| [SYMLINK_REGRESSION](raw/SYMLINK_REGRESSION.log) | 0 | 5 passed, 215 deselected in 3.27s |
| [FULL_REGRESSION](raw/FULL_REGRESSION.log) | 1 | 2 failed, 1280 passed, 17 skipped, 1 warning, 30 errors, 81 subtests passed in 582.04s (0:09:42) |
| [TARGETED_FINAL](raw/TARGETED_FINAL.log) | 0 | 33 passed, 1 skipped in 45.14s |
| [FULL_FINAL](raw/FULL_FINAL.log) | 0 | 1317 passed, 15 skipped, 1 warning, 83 subtests passed in 700.66s (0:11:40) |
| [OPENVINO_FINAL](raw/OPENVINO_FINAL.log) | 1 | 1 failed, 19 deselected in 52.39s |
| [OPENVINO_RETRY](raw/OPENVINO_RETRY.log) | 0 | 1 passed, 19 deselected in 14.19s |
| [NATIVE_FINAL](raw/NATIVE_FINAL.log) | 1 | Initial native parity stopped on NumPy allocation failure while other regressions were running |
| [NATIVE_RETRY](raw/NATIVE_RETRY.log) | 0 | Pass |
| [TRAINER_MATRIX_SANDBOX](raw/TRAINER_MATRIX_SANDBOX.log) | 1 | Named pipe permission failure in Ultralytics dataset scan |
| [TRAINER_MATRIX](raw/TRAINER_MATRIX.log) | -1073741819 | Six YOLO cases passed. The process exited with a Windows access violation in the RT-DETR segment |
| [RTDETR_freeze](raw/RTDETR_freeze.log) | 0 | Synthetic trainer step passed |
| [RTDETR_replay](raw/RTDETR_replay.log) | 0 | Synthetic trainer step passed |

The first full run used takeover source under the default sandbox. It failed on Windows fixture capabilities. The second full run used the four source fingerprints listed in the manifest before and after execution.

## Native precision and stream safety

NVIDIA GeForce RTX 4050 Laptop GPU, TensorRT 11.2.1.2. Batch sizes 1–4 used the pinned checkpoint and prior engine artifacts.

| Backend | Minimum IoU | Maximum confidence delta | Unmatched / class mismatches | Alternating batches, stale / dropouts | Verdict |
| --- | --- | --- | --- | --- | --- |
| tensorrt_fp32_static_b4 | 0.999998 | 6e-07 | 0 / 0 | 120, 0 / 0 | PASS |
| tensorrt_fp32_dynamic_b1_4 | 0.999998 | 1e-06 | 0 / 0 | 120, 0 / 0 | PASS |
| tensorrt_fp16_strongly_typed_b4 | 0.985527 | 0.0020167 | 0 / 0 | 120, 0 / 0 | PASS |
| openvino_cpu_fp32_shared_b4 | 0.999998 | 1e-06 | 0 / 0 | CUDA stress out of scope | PASS |

## Actual trainer freeze

The targeted tests establish YOLOv8n and YOLO11n freeze with actual trainer steps. The CPU fixture receipts cover their replay freeze configuration and both configurations of YOLOv8s and YOLO11s. The checks cover `requires_grad`, optimizer membership, BatchNorm buffers, invariant backbone state, and updated neck/head weights. The Replay technical probe exercises the freeze callbacks with the Replay strategy settings.

- RT-DETR-L freeze: PASS in isolated CPU fixture with MKL-DNN disabled.
- RT-DETR-L replay: PASS in isolated CPU fixture with MKL-DNN disabled.

## Remaining actions

- Reserve an idle Studio interval to rerun the CPU and GPU benchmarks on the final snapshot. The CPU benchmark at takeover missed its target.
- Scientific acceptance remains BLOCKED pending real independent reviewer evidence, trust roots, and lineage. `phase_3_eligible=false`.
