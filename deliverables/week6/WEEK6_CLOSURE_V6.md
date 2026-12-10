# FireWatch Week 6 — V6 remaining blockers

**Overall: PARTIAL. Scientific Gate: BLOCKED. Phase 3 eligible: false.**

## Git provenance

| Ref | Verified SHA before changes |
| --- | --- |
| Working branch `fix/week6-eof-auditor-closure-20261208` and its remote | `eb813a6c86bd326f4415dc3703f1860d1c3eadc3` |
| Parent of the working HEAD | `68ed5b9d28f9b27965a2b5f5d3651b760f505e3c` |
| Fetched `origin/main` | `469992308dae646d37ae2036fb9741ec5338d02e` |
| Merge base with main | `3f9ee7d8858c18059e56915224c8f3715382bdb3` |
| Fetched `origin/week6/technical-closure-20261208` | `3c22e125d2786d1590feb8918c1c9d0e1740ff29` |

The working tree was clean and the closure branch was 27 commits ahead of main and 20 behind. The current V6 commit is the commit containing this report. The discovery transcript records the fetched refs, branch graph, changed paths and command output.

The two suspicious filenames, `-remote --heads origin` and `witch fix-4`, are tracked. Both are identical 17,499-byte copies of a terminal pager's LESS command help with SHA-256 `58e245fe68fbb2e6c34c061a796c031a29d538158549c13438b63c52e82bb952`. History attributes them to the bulk snapshot `ac2ad282` and sync `e44d85e4`. V6 leaves cleanup to the repository owner.

## Implemented

- `.github/workflows/ci.yml` runs the Week 6 checkout regression with `-m 'not private_catalog'` and publishes the separate catalog command in the job summary.
- `pytest.ini` and `tests/test_week6_m0_catalog_rebuild.py` classify the 10 tests that validate the original M0 artifacts. The actual catalog checks still run in a full local pytest or an explicit `-m private_catalog` run.
- `tests/test_validation_gate.py` reports native Windows capability exclusions only for observed symlink privilege and open-handle OS errors. The original result assertions still run when the native operation executes. Linux runs those native cases. The production gate and its thresholds are outside the diff.
- This report and [the V6 evidence index](week6_v6_evidence.json) bind the checks, historical receipts and new stage measurements to hashes.

## Hosted CI and Windows findings

The raw log of [GitHub run 48394121994](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48394121994) on `eb813a6c` records 1,095 passed, 1 failed, 9 setup errors and 8 skipped. The V6 prompt's 1,090 passed / 6 failed figures belong to the earlier [run on 68ed5b9d](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48391313594). The earlier run also exposed three gate cases bound to local media and two Windows-emulation tests dependent on incidental `lstat` call order. V5's fixture follow-up corrected those five cases.

| Test(s) in `test_week6_m0_catalog_rebuild.py` | Traceback or assertion on Ubuntu | V6 verification lane |
| --- | --- | --- |
| `test_01_m0_checkpoint_sha_exact_64_hex`, `test_03_raw_events_sha_unchanged`, `test_04_source_video_shas_unchanged` | `FileNotFoundError` during `summary` setup for `provenance_summary.json` | Local catalog |
| `test_02_no_candidate_carries_strategy_c_sha`, `test_07_no_unexpected_duplicate_candidates`, `test_08_all_reviewer_statuses_remain_pending` | `FileNotFoundError` during `catalog_rows` setup for `error_cases_catalog_m0.csv` | Local catalog |
| `test_05_old_new_candidate_mapping_complete`, `test_06_timestamps_and_frame_indices_valid_against_actual_fps` | `FileNotFoundError` during `mapping_rows` setup for `candidate_mapping.csv` | Local catalog |
| `test_09_dual_independent_reviewer_schema_present` | `FileNotFoundError` during `review_rows` setup for `human_review_manifest.csv` | Local catalog |
| `test_10_manifest_and_artifacts_have_verified_sha256` | `assert sha_file.exists()` failed for `artifact_sha256.txt` | Local catalog |

The Windows V5 unrestricted rerun had 1,097 passed, 11 failed and 5 skipped. Five unavailable native symlink cases returned WinError 1314. Six mutations while a file handle was open returned WinError 5 or 32. Unit-level checks of media identity and structured resolver errors remain in the normal suite. The earlier 20 setup errors came from restricted `ssh-keygen` during the signing fixtures. Git and OpenSSH executed in the unrestricted local run, covering the signed fixtures and fresh-clone newline checks with `core.autocrlf=true`. Temporary fixtures use pytest-owned paths.

| V6 Windows run | Exit | Result |
| --- | ---: | --- |
| Targeted gate, catalog, EOF and Git/OpenSSH regression | 0 | 322 passed, 12 environment skips |
| Explicit `private_catalog` lane | 0 | 10 passed |
| Full pytest, including private catalog | 0 | 1,097 passed, 16 skips, 83 subtests passed |
| Full `unittest discover` | 0 | 392 run, 2 skipped |

The 16 full pytest skips comprise five unavailable symlink cases in the gate tests, six locked native mutations, one cohort symlink fixture, one opt-in RTSP integration test and three opt-in hardware performance tests. The evidence index records the logs and process return codes.

## MT2 checkpoint and metric inventory

The historical receipt `week6_mt2_test_eval_20261208_r1` identifies `ec6656eb` as its source. That SHA predates the checked-in evaluator `55941296`. V6 verified the weights and training configs for the five historical records below. Exact training execution commits and approved split lineage remain outstanding. The [evidence index](week6_v6_evidence.json) preserves the full checkpoint and config SHA-256 values, per-class Precision, Recall, mAP50, mAP50–95, model-only timing and historical source claims.

| Architecture | Local seeds | Missing approved evidence |
| --- | --- | --- |
| YOLOv8n | 42, 123, 456 | Training execution lineage and approved evaluation split |
| YOLO11n | 123, 456 | Seed 42, training execution lineage and approved evaluation split |
| YOLOv8s, YOLO11s, RT-DETR-L | — | Seeds 42, 123 and 456 |
| B1 color baseline | Historical D-Fire test receipt, 2,153 images | Compare on the approved split, with color and motion configuration and coverage verified |
| B2 MobileNetV3-Small | Historical 200-image frame classifier report | Approved weights, split/config and matching reproducible frame-classification receipt. The trainer/evaluator's `models/mobilenetv3_b2.pt` is absent. |

D-Fire V5 SHA inventory found 2,547 shared image digests between train and validation. B1's historical smoke and fire precision/recall, CPU 29.115 FPS and absence of box AP are represented in the index. The B2 report supplies frame-classification history, with no verified box AP. V6 performed a read-only provenance audit. MT2 new training and evaluation are `NOT_RUN`.

## Catalog and reviewer handoff

V6 checked the physical SHA of 17 source videos and replayed the original archive's aggregation to reproduce all 60 candidate IDs, event windows, predictions, peak confidences and frame indices. The existing validator verified the evidence-frame hashes and manifest integrity. The source inference receipt binds the archive to M0 and run `run_20261111_233035_neg_full`, with source commit `256065e7e54c35c335e6953d0bc373829ac94997`. Historical timestamps and stored frame indices are reference context. Fourteen cases have unresolved native frame/PTS associations in the prior FFmpeg pixel comparison. V6 carried those holds into the private packets.

The held cases are `ERR_054`, `ERR_037`, `ERR_027`, `ERR_051`, `ERR_049`, `ERR_039`, `ERR_041`, `ERR_033`, `ERR_031`, `ERR_057`, `ERR_029`, `ERR_048`, `ERR_055` and `ERR_056`. A fresh FFprobe packet lookup found a timestamp within half a nominal frame in all 14 cases. The image-to-presentation-frame association remains open for each case.

The local evidence root contains separate `reviewer-a.csv`, `reviewer-b.csv` and `adjudication.csv`. Give each reviewer access to their own blank worksheet and the source footage only. Both independently attest full context, bind their evidence to the source SHA, and submit their elapsed time and disposition privately. The coordinator resolves held frame/PTS mappings before submitting affected cases. An independent third reviewer adjudicates disagreements using both sealed submissions and the source clip. All original 60 candidates remain pending. The target is 50 human-verified cases.

## Export parity and measured performance

V6 reviewed the V5 M0 input, comparison bundle and FP32 receipt. ONNX Runtime CPU and OpenVINO CPU matched 48/48 frames and 42/42 detections against PyTorch CPU under the existing preprocessing, class mapping and NMS tolerances. The default measurement environment has PyTorch CUDA 12.1/cuDNN 9.1.0, ONNX Runtime 1.20.1 with CPU and Azure providers, and OpenVINO 2024.6 with CPU only.

V6 reused the same ONNX file and inputs with isolated `onnxruntime-gpu==1.20.2` on the RTX 4050. CUDA matched 48/48 frames and 42/42 detections, with minimum matched IoU 0.999997, maximum raw score delta 0.000008136, and maximum raw coordinate delta 0.009765625. CPU execution fallback and TF32 were disabled. All 8,352 recorded node events named CUDA EP. Diagnostic latency including transfers was 31.93 ms p50 and 39.94 ms p95. This run measures fixed FP32 parity inputs with other host test activity. [ONNX Runtime CUDA compatibility requirements](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html).

TensorRT initialization returned exit 3 because native TensorRT libraries were unavailable, although the ORT wheel lists its provider. The CPU fallback request was rejected by the test configuration. OpenVINO reported only a CPU device. TensorRT and OpenVINO GPU parity remain blocked.

| 4 local streams | Prior V5 application, slowest stream FPS | V6 application, slowest stream FPS | V6 staged pipeline without event storage, slowest stream FPS |
| --- | ---: | ---: | ---: |
| CPU | 1.67 / 1.50 | 2.00 / 1.50 | 1.31 / 1.53 |
| CUDA | 6.33 / 5.50 | 5.65 / 6.33 | 5.44 / 6.30 |

Each V6 profile used two six-second repeats with eight warmup frames per stream. The staged pipeline timed individual read, letterbox, model, NMS and combined tracking/temporal stages. On stream one, median read was 0.8–1.1 ms, preprocessing 5.6–7.7 ms, shared-forward wait 104.6–550.3 ms, and model execution 40.9–171.4 ms. The model-only runner delivered 4.80–5.82 CPU and 27.38–28.33 CUDA FPS. These measurements make serialized detector service and contention the main observed bottlenecks in this workload.

The application profile also timed the actual FIFO admission path, tracker, feature updates, temporal/event decisions, event snapshot with SQLite write and notification enqueue call with outbound delivery disabled. Median admission wait was 358.5–455.7 ms on CPU and 111.3–123.6 ms on CUDA. Each CPU repeat wrote four event rows and each CUDA repeat wrote seven, including warmup. Median snapshot-plus-SQLite latency was 9.9–10.8 ms. The spans overlap and include warmup and drain. The runtime index keeps the per-stream counts, coverage, p50/p95, resources, skip counters and queue depth. Four-stream throughput remains below both targets of 5 CPU and 15 GPU FPS per stream. The benchmark uses local playback. Physical RTSP and service acceptance still require authorized sources and sustained measurements.

## Scientific Gate and remaining acceptance

| Area | Decision | Evidence or next dependency |
| --- | --- | --- |
| MT1 data integrity | BLOCKED | Signed reviews and verified data/source provenance, including approved split lineage |
| MT2 detection | PARTIAL / BLOCKED | Two verified checkpoint architectures, incomplete seeds, baselines and approved split |
| MT3 FAR and operating point | BLOCKED / NOT_RUN | 0/5 positive events agreed, 0/13 verified negatives, 0/18,000 admissible seconds. Official FAR remains undefined. |
| MT4 domain adaptation and scientific ablation | NOT_RUN in V6 | Prior pilot missed the archived acceptance targets. The gate still prevents scientific ablation. |
| MT5 runtime | PARTIAL | CPU and ORT CUDA parity verified. OpenVINO GPU, TensorRT, throughput and physical RTSP acceptance remain open. |
| Catalog human acceptance | BLOCKED | Independent review and adjudication, including the 14 PTS holds |

The fresh read-only validator exited 0 and returned `BLOCKED` with `phase_3_eligible=false`. It reported 13 technical faults in the old negative review cohort, missing approved signing policy, missing physical split/checkpoint lineage and missing signed positive-review attestations. The operating point remains provisional.

## Reproduction and evidence

Run commands from the repository root with the existing Python 3.10 environment. Create independent scratch directories for outputs. The [evidence index](week6_v6_evidence.json) lists the exact test and benchmark commands, exit codes and hashes. The local evidence root is `%TEMP%/firewatch-week6-v6-20261210-120901`. Test logs, profile runs, original catalog rows and reviewer worksheets contain local evidence and are kept outside Git.

```powershell
python -B -m pytest -q -ra
python -B -m pytest -q -ra -m 'not private_catalog'
python -B -m pytest -q -ra -m private_catalog tests/test_week6_m0_catalog_rebuild.py
python -B -m unittest discover tests -p 'test_*.py' -v
python -B -m scripts.validate_week6_gate --output-dir "$raw/gate"
python -B -m scripts.benchmark_week6_runtime --output "$raw/profile" --seconds 6 --repeats 2 --warmup 8 --streams 4 --torch-threads 4
```

The exact-SHA V6 hosted result is associated with the V6 commit's GitHub Actions checks. V6 claims technical PASS only for the checks whose commands completed successfully in their documented scope.
