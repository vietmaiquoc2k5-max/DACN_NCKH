# FireWatch Week 6 full decode and closure audit

Audit date: 2026-12-10 (UTC+7)

**Engineering closure: PARTIAL. Scientific acceptance: BLOCKED.** The Windows CMD report records 174 successful decodes and three errors across 177 files. The failed filenames are **UNKNOWN**. The EOF auditor hardening is published on the Week 6 EOF branch and is absent from the audited GitHub `main`. The recorded Validation exposure is 0 of 18,000 seconds. Official FAR is undefined and `phase_3_eligible=false`.

This copy is published on the technical-closure branch. The EOF implementation and forensic receipt are linked to the exact audited branch snapshot.

## Branch heads and integration

Live GitHub heads were verified with `git ls-remote --heads origin`. Commit dates are committer dates in UTC+7. Ahead and behind use the live GitHub `main` as the reference. The table records the state at the read-only recheck, before this report update.

| Branch | Exact HEAD | Date | Parent SHA(s) | Subject | Ahead / behind |
|---|---|---|---|---|---|
| GitHub `main` | `469992308dae646d37ae2036fb9741ec5338d02e` | Dec 8 17:27:31 | `5b0ea721505b9492aed0a02bc5fea758b989416d`, `dd83b70603bb9c4fa08f6345fa84429b7acce4eb` | Merge remote main into integration/week7-v23-final | 0 / 0 |
| Local `main` | `2f768050edb8e5bbd062ff20747df1df2673de51` | Nov 15 19:13:42 | `1ec931670ab1cb0f42b92750bb16cc390dffb2aa` | Add domain adaptation and replay dataset modules and tests | 0 / 109 |
| Local `fix-4` | `ac2ad282caa8b79a755cd6994070ce93821b2e95` | Dec 7 21:30:14 | `13ae2abc81fba6f6c25029feaa2f06bd672160b8` | Commit 121 project files, audits, scripts and tests | 9 / 87 |
| `week6/technical-closure-20261208` | `a852bcc15b9cb60c10395612632583601d239816` | Dec 8 23:47:08 | `0651856ef013695612ed80ccbbae53be8c14f00f` | Add Week 6 P0 blocker verification deliverables | 20 / 20 |
| `fix/week6-eof-auditor-closure-20261208` | `d90d92fec2cfcadb9ff3f1799762d3f32148abe1` | Dec 10 00:33:48 | `3fb01797c9b8aff531fe871155ca8fba06090803` | docs(audit): record Week 6 full decode closure evidence | 23 / 20 |
| `audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | Dec 6 21:34:54 | `a829ced69072afc1dc66171016bc53e725fa9771` | Add human review and Gate blocker package | 0 / 28 |
| `sync/fix4-all-files-20261207` | `60d6304b13be17b339a5832faee59c09f7e31924` | Dec 8 00:15:29 | `0e7d53e4f99f5019a24c56219c45d1c7e9bca68f` | Add Week 6 gap audit and roadmap | 8 / 20 |
| `publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | Nov 30 17:02:53 | `a74415c3261a3da4c0140509e2b584cb32dcb966` | Restore Week 5 APIs and test dependencies | 0 / 62 |
| `release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | Nov 30 16:07:01 | `0275afeb5456428fe88ea9ca71021404f7ad8a67` | Harden ablation execution and resume guards | 0 / 86 |
| Local `hardening/week6-p1-fail-closed`, `recovery/week6-clean-20261129`, `release/week6-complete-selective` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` | Nov 29 13:27:25 | `e26ae1674ce914de7f894fb1ede86a81dfb26d5d` | Publish Week 6 engineering checkpoint | 0 / 87 |
| Local `backup/week6-before-large-file-recovery-20261129` | `1589253bf86f789b255983b0ab4a8a6a13eaede2` | Nov 29 12:55:47 | `cbb0ad362633f6fb0c117695a9a9d3458e8487de` | Add Cohort 12 FFmpeg audits, benchmarks and tests | 5 / 88 |
| `optimization/firewatch-v2` | `9ea5d176487407cd240d450b3122a12a1c6f8d52` | Dec 8 17:05:57 | `dacac7ae4e148476d5ceae740409e94430cb9521` | Record soak evidence and training protocol | 2 / 7 |

The closure and sync branches share merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3` with GitHub `main`. The `fix-4` and optimization merge bases are `0275afeb5456428fe88ea9ca71021404f7ad8a67` and `5bebec60323445f3970b367fc8889eb4d314c1d0`, respectively. GitHub advertised no `fix-4` branch.

The 23 commits absent from GitHub `main`, in chronological order:

- `e44d85e4`, `bf51f2c6`, `5d9010b0`, `0db76436`, `6666364b`, `4e57f04a`, `0e7d53e4`, `60d6304b` cover selective sync and audits.
- `de755fcc`, `ec6656eb`, `55941296`, `55604b3c`, `3012dee6`, `ed2acb5f`, `87f8db30` cover Gate tests, error-catalog validation, detector evaluation, export/runtime and regression.
- `2d277c30`, `b5cb5e3d`, `e4cfd5a0`, `0651856e`, `a852bcc1`, `43492525`, `3fb01797`, `d90d92fe` cover scientific and forensic audits, P0 verification, EOF hardening, V4 status and the Full Decode report. The final three are ahead of the technical-closure branch. The audited change from `3fb01797` to `d90d92fe` adds this Markdown report only, so the source, tests and receipts reviewed in the original audit also apply to the rechecked HEAD. [Branch comparison](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/compare/main...fix/week6-eof-auditor-closure-20261208)

## EOF implementation

| Check | Status | Evidence |
|---|---|---|
| EOF classification | VERIFIED | False or empty `cap.read()` ends traversal. Decoder errors and a readable tail after a sequential stop take priority. With no such errors, deficits above both 10 frames and 0.5% are `TRUNCATED_STREAM`. Smaller unresolved deficits are `UNKNOWN_EOF`. Up to two missing frames can qualify as padding with duration evidence. |
| Decode coverage and errors | PARTIAL | FFprobe inspects packets for `v:0`. Strict FFmpeg decode uses `-err_detect +explode -xerror -map 0:v:0`. Audio and additional video tracks are outside scope. Command, FFmpeg version, error text, return code and timeout are recorded. When either tool is missing, the FFmpeg helper supplies zero return code and OpenCV can still reach `NORMAL_EOF`. The probe can discard stderr when it returns JSON with exit zero. |
| PTS and duration | PARTIAL | Stream and container duration are separate. DTS reversals are checked and sorted packet PTS supports cadence analysis. `pts_monotonic` is hard-coded true. Equal or exceeded frame counts can pass without duration reconciliation. A positive header duration can establish padding without independent decoded-tail proof. |
| SHA-256 and review | PARTIAL | The auditor checks file SHA against the manifest and excludes duplicates, train membership and technical failures from eligible Validation exposure. `--no-probe` links a JSON receipt by video ID and SHA but defaults a missing EOF field to `NORMAL_EOF`. The technical auditor permits review rows with an omitted SHA. The Gate applies separate provenance and attestation checks. |

[Auditor source](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/77917df5c41b0d5f5eb3403746ab8e038d9b4eab/scripts/audit_negative_video_technical_integrity.py) · [Tests](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/77917df5c41b0d5f5eb3403746ab8e038d9b4eab/tests/test_negative_video_audit.py) · [Guide](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/77917df5c41b0d5f5eb3403746ab8e038d9b4eab/docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md)

## Windows Full Decode reconciliation

The user reported that FFmpeg and FFprobe were in PATH. The Windows CMD execution processed 177 files in `datasets/negative_videos`, reporting `FULL_DECODE_OK=174` and `DECODE_ERROR=3`. The Full Decode CSV and the prior metadata CSV export both failed because the intended Desktop directory did not exist. The original report does not preserve the three failed filenames or their individual causes. Their identities remain **UNKNOWN**.

The read-only directory inventory independently counted 177 MP4 files, with 88 `VN_NEG` and 89 `VN_POS` filename prefixes. The committed metadata CSV contains 178 rows. Its extra filename, `VN_POS_51.mp4`, shares a recorded SHA with `VN_POS_50.mp4`. A separate historical forensic receipt records decode errors for `VN_NEG_10.mp4`, `VN_NEG_48.mp4` and `VN_POS_28.mp4`. Its archived probe JSON matched the receipt digest. Neither source links those three names to the CMD execution. [Metadata inventory](../firewatch_video_metadata.csv) · [Historical EOF receipt](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/77917df5c41b0d5f5eb3403746ab8e038d9b4eab/deliverables/week6/week6_eof_auditor_closure_receipt_20261209.json)

The committed CLI has CSV inputs for splits and human review and a JSON input for prior technical receipts. It has no external Full Decode CSV input. The default audit covers 79 manifest entries. A recovered CSV for 177 files can instead be reconciled separately against its run inventory and SHA-256 evidence. Decode outcomes alone add no scientific exposure. [Negative video manifest](../../../data/negative_videos_manifest.json)

## Acceptance evidence

| Criterion | Status | Evidence |
|---|---|---|
| Four distinct detector architectures | PARTIAL | The standardized receipt covers YOLOv8n and YOLO11n. Its full plan has 10 missing runs. Repeated seeds and the B2 classifier add no detector architectures. |
| B1 color and motion | PARTIAL | HSV/YCbCr and MOG2 are implemented. The historical motion report claims 45.7 CPU FPS and 70% fire capture. The standardized static-image run disables motion and reports F1 0.02314. |
| B2 MobileNetV3 | PARTIAL | Frame classifier implemented. Historical 200-image macro F1 is 26.91%, with fire F1 of 0%. The standardized run lacked a checkpoint. |
| D-Fire mAP50 ≥ 0.75 | PASS | Committed D-Fire test results give mean 0.76670 for YOLOv8n and 0.76856 for YOLO11n. The five checkpoint digests and the YAML digest matched the receipt. |
| Three seeds and mean ± SD | PARTIAL | YOLOv8n seeds 42/123/456 yielded 0.76670 ± 0.00051. YOLO11n seeds 123/456 yielded 0.76856 ± 0.00038. |
| Per-class detection metrics | PARTIAL | Five runs report smoke and fire precision, recall, AP50 and AP50–95. Mean smoke/fire AP50 is 0.83009/0.70331 for YOLOv8n and 0.84338/0.69374 for YOLO11n. |
| Image size, confidence, K, N and day/night ablation | BLOCKED | Scientific runs are `NOT_RUN`. The guarded image runner supports image size and confidence. Event-level evaluation and reviewed day/night metadata are required for the remaining axes. |
| ONNX, OpenVINO and TensorRT export | PARTIAL | ONNX and OpenVINO FP32 CPU export hashes matched the receipt. TensorRT FP16 was blocked by the unavailable toolchain, exit 3. |
| Preprocessing, NMS, shape and class parity | PARTIAL | Both CPU backends record 48/48 frame matches, 42/42 detection matches and minimum IoU 0.999997. Shared preprocessing and NMS, static batch-1 shapes and class IDs are recorded. GPU and TensorRT parity remain `NOT_VERIFIED`. |
| At least 50 reviewed error cases | BLOCKED | The 60-candidate manifest digest matches. All 60 are pending and 0/50 are human verified. Catalog split is 40 train, 19 test, 1 validation. |
| Benchmark environment and protocol | PARTIAL | Receipt pins RTX 4050 laptop GPU, software versions, M0 SHA, 640px batch-1 config, eight warm-up iterations, and two about five-second repeats per measured cell. Local AVI and synthetic model-only results are available. Exact CPU model and physical RTSP coverage remain open for this receipt. |
| FPS, latency, queue/drop and resources | PARTIAL | Receipt includes stream and slowest FPS, p50/p95, queue/drop, CPU, process RSS and PyTorch peak VRAM. Four-stream slowest FPS was 2.662–2.798 for ONNX CPU, 3.381–3.434 for OpenVINO CPU and 4.418–4.479 for CUDA FP16. Device-wide GPU utilization is unreported. |

[D-Fire receipt](../../../deliverables/week6/mt2_standardized_eval_20261208.json) · [B1 report](../../../docs/baseline_b1_report.md) · [B2 report](../../../docs/baseline_b2_report.md) · [Ablation runner](../../../scripts/run_week6_ablation.py) · [Export receipt](../../../deliverables/week6/week6_export_parity_receipt_20261208.json) · [Catalog receipt](../../../deliverables/week6/failure_catalog_validation_20261208.json) · [Runtime receipt](../../../deliverables/week6/week6_runtime_benchmark_receipt_20261208.json)

## CI and regression evidence

Counts are passed / failed / skipped. The receipts preserve complete local test commands and artifact paths.

| SHA and run | Suite | Exit and counts | Verification |
|---|---|---|---|
| `469992308dae646d37ae2036fb9741ec5338d02e`, `48039929536` | Two unittest steps and selected `pytest -v -rs` suite | 1, counts `NOT_AVAILABLE` | GitHub verified two successful unittest steps and a failed pytest step. No uploaded artifacts. Raw log endpoint returned HTTP 403. [Job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48039929536/job/147386265547) |
| `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d`, `48022561350` | Same named unittest and pytest steps | 1, counts `NOT_AVAILABLE` | GitHub verified pytest failure. No uploaded artifacts and raw logs `NOT_AVAILABLE`. [Job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48022561350/job/147327034785) |
| `2f768050edb8e5bbd062ff20747df1df2673de51`, `43712781893` | Video audit/Poisson unittest and unittest discovery | Successful job, numeric exit and counts `NOT_AVAILABLE` | GitHub verified those historical unittest steps. No uploaded artifacts and raw logs `NOT_AVAILABLE`. [Job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/43712781893/job/132807780557) |
| `a852bcc15b9cb60c10395612632583601d239816`, `43492525a849d37f2e32014cc3b4796532b88e47`, `3fb01797c9b8aff531fe871155ca8fba06090803`, `d90d92fec2cfcadb9ff3f1799762d3f32148abe1` | GitHub exact-SHA lookup | No runs returned | Hosted CI `NOT_VERIFIED`. The read-only recheck confirmed that run `48039929536` was still the only run for the audited `main` SHA. |
| `ed2acb5f14935511f0f4db0a6da7caf0979d067b`, `week6_regression_20261208_r1` | Targeted `pytest -ra -q` and broad pytest excluding hardware, external-service and stability marks | 0, 110/0/0 and 1, 1030/11/5 | Both archived log hashes and counts match. Targeted elapsed time differs between receipt and log. Broad result is `FAIL`. [Receipt](../../../deliverables/week6/week6_full_regression_receipt_20261208.json) |
| `e4cfd5a0727d589cbc8ee6b376430c8a1e3cfb7d`, Dec 8 closure ledger | `pytest -p no:cacheprovider -v tests/test_negative_video_audit.py` | 0, 26/0/0 | Historical committed log. [Log](../week6_final_closure_20261208/logs/pytest_negative_video_audit.log) |
| Patch corresponding to `43492525a849d37f2e32014cc3b4796532b88e47`, `week6_eof_closure_20261209_r1` | Auditor, dependency pair, targeted regression and broad marked pytest | 0, 46/0/0, then 0, 77/0/0, then 0, 233/0/0, then 1, 1050/11/5 | Archived hashes confirm the 46, 233 and broad counts. The 77 result is receipt-only. The receipt pins the parent SHA and three patch file hashes, which reconcile with checkout line endings. It does not pin a clean tested HEAD. Broad selected-total metadata does not reconcile with the outcome counts. [Receipt](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/77917df5c41b0d5f5eb3403746ab8e038d9b4eab/deliverables/week6/week6_eof_auditor_closure_receipt_20261209.json) |

The two broad Windows logs show 11 Gate cases failing when the host denied symlink creation or open-handle operations. Those cases still require execution on a compatible host. GitHub verified that the latest Linux pytest step exited 1. Its precise failure cause remains **UNKNOWN**. [CI workflow](../../../.github/workflows/ci.yml)

## Scientific Gate and closure actions

The committed EOF receipt records 0 of 5 positive events agreed, 0 of 13 Validation negatives verified, and 0 valid hours against the 5-hour requirement. The corresponding local Gate JSON, exposure reconciliation and worksheets corroborate that state. The original canonical Gate JSON is `NOT_AVAILABLE` as a committed artifact at the audited tips. The committed validator always adds blockers for the approved review trust root, physical split and checkpoint lineage, and signed positive attestations.

The committed split manifest has 3,121 rows across 143 video IDs with zero ID overlap among train, validation and test. Physical dataset lineage remains open. The historical exposure artifact labels `VN_NEG_10.mp4` `PASS/NORMAL_EOF`, in conflict with the negative manifest and hardened forensic evidence. Its train membership already excludes it. Existing pending and hold decisions require human resolution. Only provenance-bound, technically intact, human-reviewed Validation video intervals can count toward the operating-point FAR denominator. [Gate validator](../../../scripts/validate_week6_gate.py) · [Split manifest](../../../datasets/vn_dataset/split_manifest.csv) · [EOF receipt](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/77917df5c41b0d5f5eb3403746ab8e038d9b4eab/deliverables/week6/week6_eof_auditor_closure_receipt_20261209.json)

| Severity | Cause and impact | Owner action and acceptance condition |
|---|---|---|
| P0 | Zero eligible exposure, incomplete GT review, and pending trust and lineage integration block Phase 3 and official FAR. | Research owner resolves source timelines and holds, obtains signed independent reviews, verifies video split and checkpoint lineage, and authorizes a Gate revision. Accept with a current authorized committed receipt and at least 18,000 seconds eligible Validation exposure. |
| P0 | The missing export directory left three CMD failures without a per-file record. | Recover the original logs. If they are unavailable, authorize a new run with an existing output directory outside the repository. Accept a 177-row receipt reconciled by filename, SHA-256, command, software version, exit code and stderr. |
| P1 | Missing-tool fallback, incomplete tail-timing proof and older conflicting EOF evidence reduce confidence in technical exposure. | Authorize auditor changes and regressions covering missing tools, conflicting duration, probe stderr and incomplete receipts. Accept a pinned report that resolves the legacy discrepancy. |
| P1 | EOF hardening is outside `main`, latest `main` CI failed, and the Windows environment prevented 11 Gate scenarios from executing. | Maintainer retrieves the authenticated CI log, diagnoses pytest, and verifies exact-SHA EOF and broad regression on a compatible host. Accept with a passing CI run, raw logs, counts and exit codes. |
| P1 | Detector and seed coverage, comparative B1/B2 evidence, and 50 verified cases are incomplete. | Complete the agreed detector and seed matrix, pin comparable B1 motion and B2 evaluations, and obtain 50 or more provenance-bound reviews. Run the scientific ablation only after Gate approval. |
| P2 | TensorRT tooling and GPU parity are missing. The receipt uses short local and synthetic runs. | Publish deployment-backend exports, parity and representative stream benchmarks with pinned hardware, input and checkpoint hashes, timing, repeats and resource metrics. |

The audit ran no tests or dataset decodes. Further read-only work can inspect exact-SHA source, authenticated CI logs if provided, relevant artifact digests and recovered per-file evidence.
