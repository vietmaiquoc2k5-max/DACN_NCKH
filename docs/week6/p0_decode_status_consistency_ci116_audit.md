# Week 6 P0 — Decode status consistency and CI #116

Audited source `57757effd164963998273976d7d035c03941fa73` on `week6/technical-closure-20261208`. Parent `8fc5829e6318531482175616f3cc488654838bdb`, main `469992308dae646d37ae2036fb9741ec5338d02e`, merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`. Week 6 was 78 commits ahead and 20 behind main. The audited commit added the V3 assignment only. The audit read committed evidence and GitHub metadata. It did not execute tests, open videos or regenerate the Gate.

**Scientific Gate remains `BLOCKED`, `phase_3_eligible=false`.** Recovery V1 reports 0/5 agreed positive events, 0/13 verified negatives and 0/18,000 seconds of admissible exposure. FAR is `UNDEFINED`. [V3 assignment](p0_human_review_assignment_v3.md) · [Gate receipt](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## Decode evidence and Gate treatment

V3 transcribes the Recovery V1 technical ledger. The archived Gate receipt uses the legacy OpenCV probe pair for 12 sources. Separate full-decode evidence exists for those same 12 source hashes. The Gate report groups those 12 unverified probe inputs and the one decode failure under 13 technical faults. That counter describes failures of its technical check.

| Status | Meaning and Gate treatment |
| --- | --- |
| `NORMAL_EOF` | The strict auditor requires decoder success and consistent frame count, presentation timeline and duration. Gate treats the status as a candidate for technical pass after SHA and verdict checks. |
| `PROBED_OPENCV_OK_UNVERIFIED_EOF` | Frame probes succeeded without sufficient EOF evidence. The CSV parser recognizes the token. The technical check blocks it. |
| `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | Legacy technical verdict. It expresses the probe producer's result. The Gate blocks its historical pairing with probe-only status. |
| `UNKNOWN_EOF` | Independent proof is incomplete. Parsed and blocked by the technical check. |
| `TRUNCATED_STREAM` | The strict auditor can assign this when the frame deficit exceeds tolerance and earlier error branches do not apply. Legacy probe failures can also produce the label, so retain the method and log. |
| `DECODE_ERROR` | Decoder failure or missing/corrupt decoded output. Blocks technical eligibility. |
| `FAIL_TRUNCATED_STREAM` | Technical verdict carried by the legacy Gate receipt. Disposition still requires the source custodian. |

[Strict classifier](../../scripts/audit_negative_video_technical_integrity.py#L1056) · [Legacy probe producer](../../scripts/prepare_week6_validation_negative_review.py#L161) · [Gate technical check](../../scripts/validate_week6_gate.py#L1422) · [Recovery V1 report](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_final_report.md)

**Evidence classification.** The source SHA in each V3 row matched the technical and Gate references. For 11 videos, the archived strict FFmpeg and FFprobe receipts show exit 0, `progress=end`, matching decoded counts and continuous native PTS. VN_NEG_03 has a separate recovery receipt with 1,053 decoded frames and packet PTS. These are historical source-level results; the inference coverage ledger still reports `UNVERIFIED_TIMESTAMPS_NOT_STORED_PER_FRAME`. All 13 retain `PENDING_HUMAN_REVIEW` in the Gate receipt and zero admissible exposure.

| Video | Source SHA-256 prefix | V3 / Recovery V1 | Historical Gate input | Committed evidence |
| --- | --- | --- | --- | --- |
| VN_NEG_03 | `25fda9ea2b1c` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 1053 frames in separate recovery receipt |
| VN_NEG_42 | `0ee3d9e16ed5` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 8038 frames |
| VN_NEG_43 | `b2eb931d53b5` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 1461 frames |
| VN_NEG_44 | `f258e18b5154` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 8050 frames; coordinator `HOLD` |
| VN_NEG_45 | `0e6a343c81ce` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 4695 frames; coordinator `HOLD` |
| VN_NEG_46 | `346db12914a5` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 10809 frames |
| VN_NEG_47 | `3b6f4e6cda8b` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 98603 frames |
| VN_NEG_48 | `d1d098b094d5` | `DECODE_ERROR` | `FAIL_TRUNCATED_STREAM` | `VERIFIED_DECODE_ERROR`, 2533 strict frames |
| VN_NEG_49 | `e0a2599f06c7` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 1324 frames |
| VN_NEG_50 | `712ab0b47469` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 3305 frames |
| VN_NEG_51 | `90c0a880490c` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 1687 frames |
| VN_NEG_52 | `273294e4a2c3` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 2123 frames |
| VN_NEG_53 | `2c1a0dababe5` | `NORMAL_EOF` | Probe only | `VERIFIED_NORMAL_EOF`, 1877 frames |

VN_NEG_48 pins `d1d098b094d507acf1247a25af855d8ee2cd518cb27363f282b774de31354942`. Strict FFmpeg recorded 2533 frames, exit `3199971767`. Nonfatal FFmpeg recorded 2534 frames, exit `0` and NAL errors. The ledger field `last_frame_pts_sec=84.466667` does not establish the strict run's final PTS. The cause of the damaged stream and the authorized disposition remain open.

[Recovery V1 technical ledger](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv) · [Strict receipt archive at fe6e2299](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/fe6e22998adb1269ec4b0be081fa1815ea94714a/runs/benchmarks/week4_decode_audit_v2/run_20261113/records) · [VN_NEG_03 receipt at 6ec06e40](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/6ec06e407ed8a6043d003dbbdca6958080b5fce6/runs/benchmarks/week4_dataset_recovery/run_20261113_v2/audit_records/VN_NEG_03.json) · [VN_NEG_48 raw logs and ledger at 0651856e](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/0651856ef013695612ed80ccbbae53be8c14f00f/reports/audits/week6_final_closure_20261208) · [Inference coverage](../../runs/benchmarks/week4_final_recovery/inference_coverage_final.csv)

## Static findings and proposed fixes

| Priority | Finding and source | Change and regression criteria |
| --- | --- | --- |
| P0 | Legacy probe verdict originates in `5b605d1f…`. Gate renderer from `3701d2e0…` displays a combined technical-failure count with a hard-coded VN_NEG_48 note. | Display independent-decode evidence and legacy Gate input separately. Render separate counts for probe-only, decode/truncation and invalid input. A 12-probe/one-error fixture must preserve both HOLD rows, zero exposure and blocked Gate. |
| P1 | Gate allowlist in `e44d85e4…` permits the probe token at parse time; technical logic inherited from `5ba7f4b5…` relies on `startswith("PASS")`. A mismatched `NORMAL_EOF` + probe verdict can pass the technical predicate if SHA matches. | Use explicit status/verdict pairs and require a source-bound EOF receipt. Cover valid strict EOF, exact legacy probe pair, the contradictory pair, missing/empty/unknown statuses, named unknown EOF, SHA mismatch, truncation and decode error with nonfatal exit 0. |
| P1 | Legacy prepare script can label nonfatal exit 0 plus frame probes `NORMAL_EOF`. Legacy held-out audit at `5392b319…` can treat probe OK as technically valid. | Use the strict receipt contract for new results and preserve old probe rows as unverified. Test missing PTS, same frame count with a timeline gap and rejection of probe-only Test FAR eligibility. |
| P2 | Gate input provenance lacks the three original payloads in Git at their recorded paths. Full-decode proof does not bind paired inference coverage or independent signed review. | Pin run source, source SHA, command/exit/stderr, timeline, signed interval and coverage hashes in a new versioned receipt. Cover pending/HOLD, zero-exposure FAR, unauthorized permit and legacy receipt compatibility. Preserve archived receipts and source hashes. |

The current Gate blocks the historical probe pair, pending content decisions, unsigned or uncovered exposure and Phase 3 without a trusted permit. It cannot establish true EOF from a CSV label alone. Existing tests cover valid/unknown EOF cases, SHA mismatch, zero-exposure FAR and the trusted-permit guard. The integration and contradictory-pair cases above are proposed. [Legacy FAR path](../../scripts/audit_week6_negative_videos.py#L207) · [Gate fail-closed tests](../../tests/test_week6_gate_fail_closed.py) · [Phase 3 guard tests](../../tests/test_week6_ablation_execution_guard.py)

## CI #116

Final metadata was rechecked on 15 December 2026 in Asia/Jakarta. Run `49339786633`, job `151831553858`, attempt 1, completed with conclusion `success` on **`57757effd164963998273976d7d035c03941fa73`**. This updates the earlier in-progress observation. GitHub marks checkout, Python 3.10, FFmpeg, dependency setup, Video Audit/Poisson, Temporal Verifier/Event Eval, pytest ONNX/camera/API and the Week 6 EOF/parity/Gate guard steps all successful. The completed run was last updated at 00:02:33 UTC+07 on 15 December 2026.

The GitHub job-log endpoint returned HTTP 403 again after completion. Detailed test counts and per-command exit codes are `LOGS_UNAVAILABLE`. The workflow conclusion applies to the audited V3 source SHA. Scientific Gate remains blocked. [CI #116 job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49339786633/job/151831553858)

## Human decisions

Keep coordinator HOLD on VN_NEG_44 and VN_NEG_45 pending source and timeline reconciliation. Request a signed disposition for VN_NEG_48 on the pinned SHA. Assign independent A/B reviewers after source authority, rights and privacy are settled. Gate reconsideration requires signed intervals, paired coverage, provenance and a trusted permit.
