# FireWatch Week 6 · V5 evidence package

Run ID `week6_closure_v5_20261211T082124Z`. **Technical closure PARTIAL. Scientific acceptance BLOCKED.**

The branch `week6/technical-closure-20261208` started with a clean tree at `37fc9b38d6c05f6a2b948192380e1aa8d7fc1f2c`. Fetch, local HEAD and the remote-tracking ref matched. V5 runtime receipts identify that Git base and the modified benchmark source by SHA-256. CI run 48738628888 completed successfully for the V4 base. [Reference Actions run](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48738628888)

| Requirement | V5 status | Evidence |
|---|---|---|
| MT1 Ground truth and Gate | BLOCKED | 0/5 positive consensus, 0/13 negatives, 0.0/5.0 admissible hours, FAR undefined. [Gate audit](WEEK6_GATE_READ_ONLY_AUDIT_V5.md) |
| MT2 detectors and baselines | PARTIAL | Five historical detector checkpoints reconcile by hash, ten proposal runs missing, fourth family pending and B2 weights missing. [MT2 execution readiness](WEEK6_MT2_EXECUTION_READINESS_V5.md) |
| MT3 operating point and ablation | NOT_RUN | Gate remains closed and operating point provisional. [Gate audit](WEEK6_GATE_READ_ONLY_AUDIT_V5.md) |
| MT4 domain adaptation | PARTIAL | Historical seed 42 Replay missed both pilot targets. Additional seeds and Independent Test are pending. [MT4 readiness](WEEK6_MT4_READINESS_V5.md) |
| MT5 runtime | PARTIAL | CPU threshold failed at 3.162 best synchronized FPS per stream with NMS. Four RTSP loopback sources processed frames. Physical soak is blocked. [AVI benchmark](WEEK6_BENCHMARK_FINAL.md) · [RTSP evidence](WEEK6_RTSP_READINESS.md) |
| Failure catalog | BLOCKED | On-disk media and checkpoint SHA match for all 60 rows. The 14 historical PTS holds and 0/50 human reviews remain open. [Catalog](WEEK6_FAILURE_CATALOG_FINAL.md) |

## Source scope

- `scripts/week6/run_export_parity_and_bench.py` fixes the measurement window, frame accounting, timeout, isolated EOF/error handling and queue metrics. It adds export-only receipts, records actual devices and refuses existing outputs.
- `tests/test_week6_export_parity_unit.py` tests the measured window, backpressure, decoder speed, partial batches, EOF, timeout, worker exceptions and cleanup.
- `scripts/verify_week7_rtsp_metrics.py` adds explicit MediaMTX, configuration, published video and checkpoint paths, and records input hashes and source scope.
- `scripts/train_benchmarks.py` adds an optional new output directory for approved training, exercised in CLI dry-run mode. No MT2 or MT4 training was performed.
- Gate code, dataset split manifests and GT, catalog source files, the M0 checkpoint and the MT4 trainer were audited read-only. V5 benchmark scratch retains copied exports and transient runtime packages locally.

The [blocker matrix](WEEK6_FINAL_BLOCKER_MATRIX.csv), [regression report](WEEK6_REGRESSION_FINAL.md), [export report](WEEK6_EXPORT_PARITY_FINAL.md), [commands and exits](COMMANDS_AND_EXIT_CODES.md) and [artifact SHA-256 list](ARTIFACT_SHA256SUMS.txt) bind the technical claims to raw artifacts. Required approvals and owner actions are in [the human-actions checklist](WEEK6_REMAINING_HUMAN_ACTIONS.md).

The final Windows broad run recorded 1,065 passed with exactly 11 known Windows filesystem failures (exit 1). The final focused suite had 60 passed (exit 0). CPU export parity passed for both tested runtimes and batch sizes. Accelerator parity remains blocked by runtime and device availability on this host.
