# FireWatch Week 6 — Final Technical Report

Audit date: 2026-12-06 (Asia/Jakarta)  
Branch: `fix-4`  
Audited HEAD: `ebf228043e1b7049821c0fbbd5acc35f032df123`

## Executive decision

Technical work is **PARTIAL**. Historical ONNX/OpenVINO CPU parity evidence exists and fresh short CPU runtime benchmarks completed. A fresh PyTorch CPU/GPU local-file benchmark completed. The current Scientific Gate remains **BLOCKED** (`phase_3_eligible=false`); this work did not change GT, split membership, checkpoints, or the Gate decision. No Phase 3 or ablation experiment was run.

Scientific acceptance is **NOT ESTABLISHED**. Positive consensus is 0/5, approved negatives are 0/13, and admissible exposure is 0/18,000 seconds in the latest inspected gate artifact.

## Git identity and preserved working tree

- Branch/HEAD at preflight: `fix-4` / `ebf228043e1b7049821c0fbbd5acc35f032df123`.
- Local tracking ref `origin/fix-4`: `80ccf6aee14d5441ab9b10ea2f63ed3515e2d61e`.
- Merge base: `0275afeb5456428fe88ea9ca71021404f7ad8a67`; local branch was ahead 7 and behind 1 relative to the local tracking ref.
- `git ls-remote origin refs/heads/fix-4` could not reach GitHub because the configured network proxy refused the connection. Actual remote HEAD is therefore **BLOCKED / NOT VERIFIED**.
- The worktree already had extensive staged, unstaged, and untracked content at task start. This task did not stage or commit anything. Existing staged files and unrelated/pre-existing edits were preserved. Task changes are the unstaged edits to `scripts/export_and_benchmark_models.py` plus new `tests/test_week6_export_safety.py`, `requirements-week6-export.txt`, this reproducibility guide, and this report. The final `git status --short` should be consulted to distinguish all pre-existing staged changes from these additions.

## Technical changes made

| Path | Change | Reason / limits |
|---|---|---|
| `scripts/export_and_benchmark_models.py` | Removed hardcoded parity success and fabricated max-difference field; reports parity as not run until measured. Requires a new output directory, refuses silent checkpoint fallback, exports from a run-local checkpoint copy, and uses exclusive output creation. | Prevents a report or rerun from claiming parity without comparator evidence or overwriting prior runs. This script still does not implement a numerical comparator; it fails closed with `NOT_RUN_PARITY_REQUIRED`. |
| `tests/test_week6_export_safety.py` | Four safety tests for false parity claims, missing runtimes, export failure, and output-directory reuse. | These cover fail-closed behavior, not end-to-end export parity. |
| `requirements-week6-export.txt` | Optional pinned versions for ONNX 1.17.0, ONNX Runtime 1.20.1, OpenVINO 2024.6.0. | Separate install profile; no package was installed into the active environment. |
| `docs/WEEK6_EXPORT_REPRODUCIBILITY.md` | Documents export dependencies, historical evidence, native backend availability and reproduction steps. | Clearly distinguishes existing receipts from new execution evidence. |

`git diff --check` returned 0 for the current unstaged diff. Python byte-compilation returned 0. No GT, dataset membership, checkpoint, or source video was modified by this work.

## Week 6 inventory

| Area | Status | Evidence and limitation |
|---|---|---|
| ONNX export | IMPLEMENTED / historically VERIFIED | Existing run `runs/week6_finalization/week6_final_20261130_115218_331_81ba629b` has opset 17, input `[4,3,640,640]`, output `[4,6,8400]`, M0 checkpoint SHA `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, export hashes, and a successful recorded export command. No new export was needed or created during this pass. |
| Preprocessing and mapping | HISTORICALLY VERIFIED | Receipt records 640 square letterbox, BGR→RGB, NCHW, `/255`, class mapping `{0: SMOKE, 1: FIRE}`, confidence 0.35, NMS IoU 0.70. These are pinned to the historical run; they must be checked again if export/config changes. |
| ONNX/OpenVINO numerical parity | HISTORICALLY VERIFIED; current script guarded | Historical receipt reports 96 frames per backend and 61 matched reference/output detections, max coordinate delta about 0.00526 and max class-score delta about 5.72e-6 (recorded thresholds passed). Current script previously emitted a hardcoded parity claim; that false claim path was removed. No fresh parity run was done in this audit. |
| ONNX Runtime CPU benchmark | TESTED | Fresh run in `runs/benchmarks/week6_runtime_20261206_r1/ort_cpu/`; command exit 0; raw `native_profile.jsonl` and stdout/stderr/command receipts present. Short 12-second repeated file-pipeline/model-only engineering benchmark only. |
| OpenVINO CPU benchmark | TESTED | Fresh run in `runs/benchmarks/week6_runtime_20261206_r1/openvino_cpu/`; command exit 0; raw profile and execution logs present. Same short local benchmark limitation. |
| Exported runtime GPU | BLOCKED | ONNX Runtime exposed CPU provider only; OpenVINO exposed CPU device only. Both explicit GPU runs exited 3 with backend-unavailable error. No silent CPU fallback was accepted. |
| PyTorch benchmark | TESTED, local-file scope | `runs/benchmarks/week6_pytorch_runtime_20261206_r1/` contains raw JSONL, result CSV, hardware profile, stdout/stderr and command receipt. CPU and CUDA were available. It does not measure RTSP, GUI, or end-to-end alert delivery. Queue backlog is null; no real bounded queue was exercised. |
| Benchmark acceptance | PARTIAL / NOT VERIFIED | Run-level FPS, p50/p95/p99 latency and resources are in CSV/raw profiles. Multi-stream slowest-stream rates are below single-stream rates, CPU load was high, and RAM reached 87–94%. These short engineering runs do not establish the protocol's sustained real-camera target. |
| Failure catalog | BLOCKED | `data/error_cases_catalog.csv` contains 60 rows, but is missing the required event ID, source run ID and complete per-candidate image/provenance linkage. Existing review summary says 60 pending, 0 human-reviewed, 0 scientifically verified, and records 60 checkpoint-claim conflicts. Historical inference run data SHA does not match current or historical negative-manifest SHA, so current frames must not be presented as snapshots from that run. No new catalog was fabricated. |
| Image-size/confidence ablation | NOT_RUN | Runner supports these axes, but Gate is blocked. No ablation/test tuning was run. |
| K/N, temporal verification, day/night ablation | PREPARED / NOT_RUN | Runner/plan exists, but these axes require authorized protocol inputs and a PASS Gate/Phase 3 authorization. No Phase 3 run. |
| Scientific Gate | BLOCKED | `runs/audits/week6/gate_hardening_20261206_01/validation_gate_result.json`: `phase_3_eligible=false`; 0/5 positive consensus; 0/13 negatives; 0.0/5.0 exposure hours (18,000 seconds). No Gate criteria were relaxed. |

## Benchmark measurements

Commands, exact raw rows, hardware and versions are in the run directories listed above. Values below are measured local workloads, not production capacity claims.

| Backend / mode | Streams | Per-stream FPS (repeats) | Aggregate FPS (repeats) | Slowest FPS (repeats) |
|---|---:|---:|---:|---:|
| PyTorch CPU, model-only | 1 | 3.32 / 3.52 | 3.32 / 3.52 | 3.32 / 3.52 |
| PyTorch CUDA, model-only | 1 | 26.60 / 28.70 | 26.60 / 28.70 | 26.60 / 28.70 |
| PyTorch CPU, file pipeline | 1 | 4.20 / 3.73 | 4.20 / 3.73 | 4.20 / 3.73 |
| PyTorch CPU, file pipeline | 2 | 2.11, 2.07 / 2.73, 2.70 | 4.18 / 5.43 | 2.07 / 2.70 |
| PyTorch CPU, file pipeline | 4 | see `week6_benchmark_results.csv` | 5.52 / 5.67 | 1.36 / 1.39 |
| PyTorch CUDA, file pipeline | 1 | 18.52 / 16.91 | 18.52 / 16.91 | 18.52 / 16.91 |
| PyTorch CUDA, file pipeline | 2 | see raw CSV | 29.18 / 19.74 | 14.54 / 9.81 |
| PyTorch CUDA, file pipeline | 4 | see raw CSV | 16.79 / 14.55 | 4.12 / 3.56 |
| ORT CPU, exported file pipeline | 4 | per-stream rows in native profile | 6.40 / 6.56 | 1.60 / 1.64 |
| OpenVINO CPU, exported file pipeline | 4 | per-stream rows in native profile | 7.50 / 6.65 | 1.88 / 1.66 |

Benchmark parameters: PyTorch run used 15 seconds, 2 repeats, 10 warmup seconds, CPU and `cuda:0`, 1/2/4 streams, 4 torch threads. Exported backend runs used 12 seconds, 3 seconds model-only, 2 repeats, and 12 warmup seconds. Machine: NVIDIA GeForce RTX 4050 Laptop GPU, 12 logical / 6 physical cores, 16.4 GB RAM. Full package versions and checkpoint/config hashes are recorded in run receipts/profiles. The exported backends had no native GPU provider/device.

## Dataset and provenance blockers

- Physical Train–Val byte-duplicate evidence lists 2,547 groups in `reports/audits/week6/blocker_closure_evidence_20261203/dfire_physical_train_val_byte_groups.csv`; these remain owner-review items. Membership was not changed.
- Handoff SHA reconciliation lists 26 mismatches in `.../dfire_handoff_sha_reconciliation.csv`; owner action remains pending. No manifest was rewritten.
- The existing 60-row failure list is not a valid 50-item provenance-complete failure catalog. It cannot be upgraded without a matching run/video snapshot and a human review path.
- Current Gate evidence has no positive consensus, approved negative cohort, or admissible exposure. It remains the authoritative stop condition for all ablations and Phase 3.

## Tests and commands

All commands below were run from `D:\DACN_NCKH`; command logs/exit codes are under `runs/audits/week6/technical_verification_20261206_r1/` unless a benchmark path is shown.

| Command | Exit | Result |
|---|---:|---|
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_week6_export_safety.py tests/test_week6_ablation_execution_guard.py tests/test_week6_infrastructure.py tests/test_week6_model_inputs.py tests/test_week6_validation_verification.py tests/test_week6_event_metrics.py tests/test_camera_tracker_isolation.py tests/test_week6_gate_fail_closed.py tests/test_validation_gate.py` | 1 | 104 passed, 2 failed in 92.93s. Both failures are legacy assertions in `tests/test_validation_gate.py` expecting `admissible_far=True` from SHA/file integrity or a single full-view/`NORMAL_EOF` record. The hardened rule requires signed eligible intervals and inference-coverage receipts; absent evidence correctly leaves those rows inadmissible. Do not loosen the guard to satisfy these old assertions; update tests only after owner-approved schema/integration exists. |
| `.\.venv\Scripts\python.exe -m pytest -q` | 2 | Collection failed with 19 errors after 365.74s. Pytest recursively collected vendor ONNX tests from historic `runs/.../export_deps/` and tests from a Week 8 snapshot in `runs/`; stale snapshot imports also fail (`src.week7_api`, `DetectionResult`), and duplicate basenames cause import-file mismatch with current camera/event/model-input tests. This is repository test-discovery contamination by archived/vendor artifacts, not a full regression pass. |
| `.\.venv\Scripts\python.exe -m py_compile scripts/export_and_benchmark_models.py tests/test_week6_export_safety.py` | 0 | Syntax compilation succeeded. |
| `git diff --check` | 0 | No whitespace errors in unstaged diff. |
| PyTorch benchmark command recorded in `runs/benchmarks/week6_pytorch_runtime_20261206_r1/execution.txt` | 0 | Local CPU/CUDA model and file pipeline runs completed. |
| ORT CPU benchmark command recorded in `runs/benchmarks/week6_runtime_20261206_r1/ort_cpu.execution.txt` | 0 | Completed. |
| OpenVINO CPU benchmark command recorded in `runs/benchmarks/week6_runtime_20261206_r1/openvino_cpu.execution.txt` | 0 | Completed. |
| ORT GPU benchmark command recorded in `runs/benchmarks/week6_runtime_20261206_r1/ort_gpu.execution.txt` | 3 | Explicitly blocked: no native GPU provider. |
| OpenVINO GPU benchmark command recorded in `runs/benchmarks/week6_runtime_20261206_r1/openvino_gpu.execution.txt` | 3 | Explicitly blocked: CPU-only device list. |
| `git ls-remote origin refs/heads/fix-4` | failed (proxy connection refused) | Remote HEAD not verified. |

## MT1–MT5 status matrix

The matrix below treats a metric as complete only when its protocol evidence is available. Engineering artifacts do not substitute for scientific acceptance.

| MT | Technical status | Scientific status | Evidence / remaining blocker |
|---|---|---|---|
| MT1 — positive/negative validation and FAR evidence | Gate validator is implemented with fail-closed checks; targeted tests mostly pass. | BLOCKED | Positive consensus 0/5, negative approvals 0/13, admissible exposure 0/18,000s; missing independent signed review and eligible intervals/inference coverage. |
| MT2 — dataset/split integrity | Existing audits and export inputs are inspectable. | BLOCKED | 2,547 Train–Val byte duplicate groups and 26 handoff SHA mismatches await data-owner adjudication; no membership change is authorized. |
| MT3 — event-level comparison / FAR reduction | Historical experiment artifacts exist. | NOT VERIFIED | Historical run manifest SHA conflicts with available negative manifest lineage; current Gate has no admissible exposure. Historical claims cannot count as current acceptance. |
| MT4 — training/checkpoint comparison | Historical checkpoint and training receipts exist. | BLOCKED | Dataset physical split and handoff lineage unresolved; no new training or test-set tuning performed. Checkpoint lineage must be re-attested to an owner-approved manifest. |
| MT5 — runtime/export/deployment performance | Historical parity plus fresh CPU exported-runtime and PyTorch CPU/CUDA benchmarks. | PARTIAL | Exported GPU unavailable; multi-stream slowest-camera rates and short duration do not establish deployment target; no RTSP/UI/alert end-to-end measurement; full regression cannot collect cleanly. |

## Next steps and owners

**Data owner:** adjudicate the 2,547 exact-byte cross-split groups and 26 SHA mismatches under the approved split protocol; provide corrected/approved provenance without silent membership edits.  
**Research coordinator / authorized reviewers:** complete the required independent positive consensus and negative video review/signatures; approve eligible intervals and an inference-coverage receipt contract.  
**MLOps owner:** provide an approved trust root/signer authorization, bind checkpoint/config/dataset hashes to run receipts, and provide GPU-capable ONNX/OpenVINO runtime if GPU export benchmarking is required.  
**Repository maintainer:** exclude archived `runs/` and vendored dependency trees from default pytest discovery (configuration decision), then rerun full regression; retain the old negative-gate tests but migrate their expected behavior only with approved signed evidence schema.  
**Engineering:** implement an actual parity comparator and full catalog linkage after the protocol and source lineage are available; do not emit `VERIFIED` in their absence.

Re-evaluate the Gate only after all required reviewer, dataset, decode, lineage, interval, and inference-coverage evidence is present and validated. Until then `phase_3_eligible=false`; no tuning or Phase 3 execution is authorized.

## Execution update — 2026-12-06

The following implementation and execution occurred after the initial report draft:

| Change / run | Result |
|---|---|
| Added `pytest.ini` with `testpaths=tests` and exclusions for `.git`, `runs`, `.venv`, and generated build/cache folders. | `pytest --collect-only -q` exit 0; 660 tests collected at that point, with no vendor/snapshot test collection from archived `runs/`. |
| Updated two legacy FAR assertions in `tests/test_validation_gate.py` to assert that valid SHA and `NORMAL_EOF` are necessary integrity checks but insufficient for unsigned exposure. The tests also check the missing interval/coverage/protocol blockers. | Focused Gate suite now tests the fail-closed rule instead of expecting the old false-positive admission. |
| Focused regression: `pytest -q tests/test_validation_gate.py tests/test_week6_gate_fail_closed.py tests/test_week6_export_safety.py tests/test_week6_ablation_execution_guard.py tests/test_week6_infrastructure.py tests/test_week6_model_inputs.py tests/test_week6_validation_verification.py tests/test_week6_event_metrics.py tests/test_camera_tracker_isolation.py`. | Exit 0; **106 passed** in 102.07s. Output/command/exit at `runs/audits/week6/p0_regression_20261206_02/`. |
| Added `scripts/build_week6_failure_catalog.py` with source-run/event reference checks, event video/class/time/confidence binding, checkpoint-lineage validation, source-video rehashing, required image evidence, pending-only state, and exclusive output creation; added three unit tests including corrupted event-pointer rejection. | Catalog unit tests exit 0; **3 passed**. Output/command/exit at `runs/audits/week6/p1_catalog_20261206_04/tests.*`. |
| Built a catalog from the existing PTS-linked source queue. | Exit 0; **60 candidates** in `runs/audits/week6/p1_catalog_20261206_04/week6_failure_candidates.csv`, SHA-256 `A2390601624A0F406318E2E70098CF9B4D694F2A14C718524592BA96F69730CA`. Every row is `UNVERIFIED` and `PENDING_REVIEW`. The catalog preserves the source run ID `run_20261111_233035_neg_full`, source event indices, checkpoint SHA, video SHA, preview path/SHA, PTS and prediction. It explicitly marks the historical dataset manifest blob unavailable/not re-attested and image exact-frame/privacy unverified. |
| First full-suite attempt without expanded process rights. | Exit 1 due the sandbox preventing Windows `ssh-keygen` public-key writes and Git's `sh.exe` signal-pipe creation for disposable integration-test fixtures. No test assertions were changed to hide this limitation. |
| Regression command after the catalog edits, with permission for disposable test SSH keys and Git clone fixtures: `.venv\Scripts\python.exe -m pytest -q`. | Exit 0; **652 passed, 11 skipped, 80 subtests passed** in 291.74s within `testpaths=tests`. This is **not a verified full-repository regression**: later discovery audit found five test-pattern files outside `tests/` excluded by `testpaths`. Logs and exit are at `runs/audits/week6/p0_full_regression_20261206_03/`. |
| `.venv\Scripts\python.exe -m py_compile scripts/export_and_benchmark_models.py scripts/build_week6_failure_catalog.py tests/test_week6_export_safety.py tests/test_week6_failure_catalog.py tests/test_validation_gate.py`; `git diff --check`. | Both exit 0; command/stdout/stderr/exit files are saved under `runs/audits/week6/final_verification_20261206_01/`. |

The export/parity and native benchmark results remain as documented above; no new export parity or benchmark receipt was created in this execution update. Previous fresh CPU/GPU benchmark receipts and the 2026-12-05 parity receipt remain the evidence for those areas. Ablation remains `NOT_RUN_GATE_BLOCKED`.

The newly built catalog is a **review queue**, not 60 verified failures. The source inference run's manifest claim is `75626b6b563bae499848543732cfb1a172e1475773674b1acbd36a80e8e0c1ed`, while the matching historical manifest blob is not present in the archived run; the current manifest and the available Git snapshot do not re-attest that claimed blob. A human/data owner must resolve that provenance before any candidate can become a scientific failure result.

## Commit-closure preflight — 2026-12-06

- Current local Git state is `fix-4` at `ebf228043e1b7049821c0fbbd5acc35f032df123`, upstream `origin/fix-4` at `80ccf6aee14d5441ab9b10ea2f63ed3515e2d61e`: ahead 7 / behind 1 (local tracking refs; no new network fetch was made).
- Against local `origin/main` (`5b0034aea227a8832ee8b84840d3a8f70a3d34b0`), current HEAD is ahead 7 / behind 39; merge-base `0275afeb5456428fe88ea9ca71021404f7ad8a67`.
- Against local `origin/week8/final-integration-closure` (`700e564c737dfede65606960620106450c213d88`), current HEAD is ahead 7 / behind 49; merge-base `0275afeb5456428fe88ea9ca71021404f7ad8a67`.
- `git status --porcelain=v2`: 39 staged paths, 6 unstaged paths, 19 untracked paths, 0 conflicts, 53 ignored entries. `git lfs ls-files` returned no tracked LFS objects. The ignored inventory includes generated/runtime paths; the complete status logs are saved under `runs/audits/week6/commit_closure_20261206_01/`.
- The staged set includes a 17 KB file literally named `witch fix-4`, whose contents resemble pager help, while an untracked file named `-remote --heads origin` contains command-like text. Their ownership is unresolved and neither was changed. A staged diff scan also found one possible credential-pattern line in the unrelated `tests/test_gt_studio_annotations.py`; the line was redacted from the saved diff log and was not included in any proposed commit scope.
- The full unstaged and staged diffs were captured separately. The staged diff is 1,754,036 bytes and contains unrelated material; its saved log is redacted where the generic credential scan matched. The unstaged diff is 22,095 bytes and had no matches. No files were staged/unstaged and no Git ref was moved during this audit.
- **No commit or branch was created.** The commit STOP conditions are met: staged/untracked ownership is unresolved, the working tree has broad unrelated state, and the staged content contains a possible credential-pattern match. Switching branches or creating a commit before these items are resolved would violate the requested ownership/scope safeguards. The reviewed P0/P1 evidence remains valid and local; report and run logs are not committed.

The discovery audit found five source-tree files matching pytest's default test filename patterns outside `tests/`: root `test_integration.py`, `scripts/test_catalog_load.py`, `scripts/split_dfire_val_test.py`, `week4_recovery_toolkit/tests/test_week4_recovery.py`, and `studio_catalog_fix/studio_catalog_fix/test_apply_fix.py`. The new `testpaths=tests` excludes these. Their eligibility/side effects were not reviewed before the explicit STOP condition was reached, so the 652-pass run cannot be represented as full-repository PASS. Do not commit the current pytest configuration until discovery scope is corrected and the whole suite is rerun.

The failure-catalog builder audit also found untested fail-closed gaps: it permits build when the source run's dataset-manifest blob is absent (it only labels the output partial), does not reject duplicate case/event IDs, and does not validate decoded PTS for finite/nonnegative/in-video-range values. The suite covers checkpoint mismatch and event-metrics mismatch, but lacks negative tests for missing dataset provenance, duplicate IDs, source-video SHA mismatch, missing image, malformed records, and out-of-range PTS. The already generated 60-row artifact passed byte/reference rechecks, but builder acceptance remains PARTIAL until those contracts are enforced and tested.

The claimed historical manifest SHA was searched in `runs/`, `reports/`, `data/`, and `handoff/`; only reconciliation references were found, not a matching manifest file. The tracked manifest at the historical packaged commit hashes to `a703fd999779d9887fad34da37309d91ec4e493965388d32d4a5d30d6b6bc8f6`, while the current raw manifest hashes to `5ba1855d624f65339f60fcd741ed2edc874ac5e327529a0d2c99c8460592ef23`. Existing reconciliation records explain the `75626b...` claim as a historical v2.2 manifest with the same 79 physical video hashes as later v2.3; this is a recorded reconciliation assertion, not a byte-for-byte recovered source manifest.
