# Firewatch Week 6 — V5 closure evidence

**Overall status: PARTIAL. Scientific Gate: BLOCKED. Phase 3 eligible: false.**

## Repository and provenance

| Reference | SHA at discovery |
| --- | --- |
| `origin/main` | `469992308dae646d37ae2036fb9741ec5338d02e` |
| `origin/fix/week6-eof-auditor-closure-20261208` | `f6cfc89379e87f13d34c4857f0e4129bc3d80908` |
| `origin/week6/technical-closure-20261208` | `3c22e125d2786d1590feb8918c1c9d0e1740ff29` |
| `origin/audit/week6-human-review-20261206` | `e1a48f2a` |
| `origin/sync/fix4-all-files-20261207` | `60d6304b` |
| `origin/optimization/firewatch-v2` | `9ea5d176` |
| `origin/publish/week6-hardening` | `7d6cb0ac` |
| `origin/release/week6-engineering-selective` | `dd46fc22` |
| Main / EOF merge base | `3f9ee7d8858c18059e56915224c8f3715382bdb3` |
| EOF, parity and runtime receipt implementation | `68ed5b9d28f9b27965a2b5f5d3651b760f505e3c` |

The initial EOF branch was 25 commits ahead of main and 20 behind. It carried the EOF auditor, webcam backend cleanup and LF checksum changes. The separately named technical closure branch carried the previous report. The V5 implementation was fast-forwarded to the EOF branch. Main and the prior technical report branch retain their recorded heads.

## Acceptance matrix

| Area | Status | Evidence or dependency |
| --- | --- | --- |
| Video integrity | Technical scenarios verified | CFR/VFR, B-frame ordering, corrupt packet and truncated tail, unknown EOF and SHA-bound external CSV regressions. Two synthetic files have fresh per-file receipts. |
| Scientific Gate | BLOCKED | 0/5 agreed positive events, 0/13 verified negatives, 0/18,000 seconds admissible FAR exposure. |
| MT2 | BLOCKED | Five historical local checkpoints across two architectures, one architecture with three seeds. The D-Fire split has cross-partition duplicates. The approved fourth architecture, complete seed matrix and B2 checkpoint are outstanding. |
| Export and parity | Partial | Results cover the measured CPU backends and retain unavailable GPU backends as environment blockers. |
| Benchmark / MT5 | Partial | Local file and model-only measurements. Physical RTSP and sustained acceptance require authorized sources and a separate run. |
| Failure catalog | BLOCKED | 60 assets present, 0 human-verified, 60 pending, target 50, zero integrity violations in the validator. |
| Ablation | BLOCKED | Synthetic K/N and day/night regression executed. Scientific ablation and MT3 require the gate. |
| Regression | Partial | Detailed results below. |

## Video integrity and CMD provenance

The auditor requires an independent FFprobe presentation timeline, strict FFmpeg decode and reconciled sequential frame count and video duration for `NORMAL_EOF`. Displayed frame PTS is checked in the order returned by FFprobe. Packet DTS is tracked separately, so normal B-frame reordering in packet PTS can coexist with a monotonic presentation timeline. Frame PTS gaps are reported with the preceding frame's declared duration. Review-based negative eligibility requires a matching video SHA. A version 2 trusted receipt requires an explicit `NORMAL_EOF`, native frame coverage and a successful decoder return code. A missing or insufficient receipt leaves `--no-probe` at `UNKNOWN_EOF`.

`--external-decode-csv` consumes per-file `filename,sha256,decode_status,exit_code`. `FULL_DECODE_OK` is an external report with exit code zero. `DECODE_ERROR` requires a nonzero exit code. A matching reported decode failure can block technical clearance. The active inventory CSV contains `ProbeExitCode` and `PROBE_OK`, which describe metadata probing. The historical CMD aggregate of 177 videos has no located per-file raw output from that run. The identities of its three reported failures remain unknown.

The V5 synthetic CLI run used identical intended frame counts (50 frames at 25 FPS). A two-second B-frame video in a four-second video+audio container returned `NORMAL_EOF`. A separate two-second video with an incorrect four-second manifest duration returned `UNKNOWN_EOF`. Their standalone FFmpeg strict commands both exited 0. FAR eligibility stayed false for both. This run used disposable files and a scratch manifest.

## Scientific dependencies and reviewer handoff

The exact-SHA overlap check on local D-Fire found 2,547 distinct SHA-256 digests shared between train and validation. It enumerated 17,221 train, 4,700 validation and 2,153 test images. It hashed 5,805 candidate files whose byte size occurred across partitions, then grouped by SHA-256. It found zero exact test-vs-other-split digest overlaps in this inventory. Scene-level provenance and checkpoint training lineage still require confirmation. Existing MT2 measurements are reference history. The V5 run preserved checkpoint and data membership and left the metrics acceptance matrix unresolved.

| MT2 run family | Locally verified checkpoint seeds | Remaining evidence |
| --- | --- | --- |
| YOLOv8n | 42, 123, 456 | Verifiable evaluation split and training lineage |
| YOLO11n | 123, 456 | Seed 42 and verifiable lineage |
| YOLOv8s, YOLO11s, RT-DETR-L | None located | Approved checkpoints for seeds 42, 123, 456 |
| B1 | Historical color/motion run | Evaluation on the same approved split and coverage as the detectors |
| B2 | None located | Approved smoke/fire checkpoint and matched evaluation |

Use the existing catalog manifest and reviewer instructions under `runs/week6_m0_error_catalog_20261206_ebf22804/`. Reviewers A and B independently inspect full context and record their own evidence-bound dispositions. A third reviewer resolves disagreements. Main's previous PTS audit flags `ERR_054`, `ERR_037`, `ERR_027`, `ERR_051`, `ERR_049`, `ERR_039`, `ERR_041`, `ERR_033`, `ERR_031`, `ERR_057`, `ERR_029`, `ERR_048`, `ERR_055` and `ERR_056`. Resolve those frame/PTS mappings against the exact source before using them as acceptance evidence. The V5 validator recorded manifest SHA `f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d` and M0 checkpoint SHA `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`.

Run `python -B -m scripts.week6.synthetic_event_ablation` to reproduce the fixture for K/N `(2,8)`, `(3,8)` and `(4,10)` and the two day/night strata. The provisional operating point remains unlocked.

## Export and benchmark results

The fresh run pinned the M0 checkpoint above and the Week 6 protocol hash in the [evidence index](week6_v5_evidence.json). CPU PyTorch, ONNX Runtime and OpenVINO evaluated the same 48 contiguous `1×3×640×640` FP32 tensors with the same NMS and class mapping. Post-NMS matched IoU was at least `0.999997`. The previous FP32 tolerances apply (`1e-3` score, `1e-2` coordinate, matched IoU at least `0.99`).

| Comparison with PyTorch CPU FP32 | Matched frames | Matched boxes | Max raw score delta | Max raw coordinate delta | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| ONNX Runtime 1.20.1 CPU | 48/48 | 42/42 | 0.000005275 | 0.002349854 | PASS |
| OpenVINO 2024.6 CPU FP32 | 48/48 | 42/42 | 0.000008345 | 0.004272461 | PASS |

ORT CUDA EP, OpenVINO GPU and TensorRT were unavailable in the measured runtime. The CUDA FP16 result below uses PyTorch. Benchmark rows use a six-second target, two repetitions and batch size 1. The file-decode runner processes streams round-robin and measures AVI read, letterbox and raw inference. The number of early read failures was zero across its 24 file playback rows.

| Decode through raw inference, four local files | Slowest stream FPS, repeats 1 / 2 |
| --- | ---: |
| PyTorch CUDA FP16 | 4.330 / 4.327 |
| PyTorch CPU FP32 | 1.325 / 1.317 |
| ONNX Runtime CPU FP32 | 2.874 / 2.317 |
| OpenVINO CPU FP32 | 2.582 / 2.810 |

`benchmark_local_pipeline` uses the real camera workers, shared detector, tracker, temporal verifier, event processing, a latest-frame queue and a new SQLite database per repeat. It captures sampling/admission counters and records event rows. Its p50/p95 use sampled frame latencies. The run used the provisional M0 profile with outbound notification delivery disabled.

| Application, four local files | Slowest FPS, repeats 1 / 2 | Frames captured / processed | SQLite event rows including warmup |
| --- | ---: | --- | ---: |
| PyTorch CPU | 1.67 / 1.50 | 557/40, 556/39 | 6 / 7 |
| PyTorch CUDA | 6.33 / 5.50 | 560/155, 557/134 | 5 / 7 |

For these four-file runs, the slowest stream was below the 5 FPS CPU and 15 FPS GPU targets. The maximum sampled queue depth was 1 in every stream. All repeats recorded SQLite `quick_check=ok`. The app's captured-versus-processed differences and skip counters are preserved in the evidence index. The experiment exercised SQLite event writes and measured zero notification jobs.

## Regression and hosted CI

| Run | Exit | Result |
| --- | ---: | --- |
| Staged regression on the initial implementation SHA | 0 | 126 passed |
| Staged follow-up regression including the portable gate fixtures | 0 | 141 passed |
| Local full pytest on Windows | 1 | 1,078 passed, 11 failures, 20 setup errors, 6 skipped |
| Windows SSH fixture and fresh-clone tests, rerun with Git/OpenSSH access | 0 | 29 passed, 1 skipped, 10 subtests passed |
| Local `unittest discover` | 0 | 392 run, 2 skipped |
| Gate fixture portability regression | 0 | 15 passed |
| GitHub Actions on `68ed5b9d28f9b27965a2b5f5d3651b760f505e3c` | 1 | 1,090 passed, 6 failures, 9 setup errors, 8 skipped in full pytest. Earlier unittest and targeted pytest steps completed successfully. |

The Windows full run encountered symlink privilege and open-handle rename/delete constraints. Its separate setup errors came from `ssh-keygen` under the restricted shell. The hosted run also revealed five gate test failures caused by private local media assumptions and platform-specific `lstat` call ordering in the test harness. The fixture follow-up makes the gate tests exercise the same assertions with temporary bytes and named open/read boundaries. Its production gate logic and evidence are unchanged. Ten hosted catalog tests require the actual local catalog artifacts. Full hosted acceptance remains blocked while those artifacts are unavailable on the runner. [CI run and step results](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48391313594).

## Reproduction commands

Run from the repository root on Python 3.10. Use fresh paths for `$raw` and its output subdirectories. The SHA index records the actual commands, source hashes, return codes and local raw evidence. Raw input tensors, checkpoint copies, videos, SQLite states and local logs are retained outside Git.

```powershell
python -B -m scripts.validate_week6_gate --output-dir "$raw/gate"
python -B -m scripts.week6.validate_failure_catalog `
  --manifest runs/week6_m0_error_catalog_20261206_ebf22804/human_review_manifest.csv `
  --negative-manifest data/negative_videos_manifest.json `
  --expected-checkpoint-sha256 f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6 `
  --output-json "$raw/catalog.json"
python -B -m scripts.week6.synthetic_event_ablation
python -B -m scripts.week6.run_export_parity_and_bench --run-id week6_v5_68ed5b9d `
  --work-dir "$raw/export" --export-receipt "$raw/export.json" --bench-receipt "$raw/bench.json" `
  --duration 6 --repeats 2
python -B -m scripts.week6.benchmark_local_pipeline --output "$raw/pipeline-cpu" --device cpu
python -B -m scripts.week6.benchmark_local_pipeline --output "$raw/pipeline-cuda" --device cuda:0
python -B -m pytest -q -ra
python -B -m unittest discover tests -p 'test_*.py' -v
```
