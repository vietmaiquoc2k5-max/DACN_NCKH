# FIREWATCH — WEEK 6 FINAL BLOCKER CLOSURE V2 REPORT

- **Audit Run ID:** `week6_final_closure_20261208_225642`
- **Repository:** `D:\DACN_NCKH` (`https://github.com/vietmaiquoc2k5-max/DACN_NCKH`)
- **Checked-out Branch / HEAD:** `week6/technical-closure-20261208` @ `e4cfd5a0727d589cbc8ee6b376430c8a1e3cfb7d` (Clean Working Tree)
- **Live Remote `origin/main`:** `469992308dae646d37ae2036fb9741ec5338d02e` (`20` behind / `18` ahead from `merge-base = 3f9ee7d8858c18059e56915224c8f3715382bdb3`)
- **Live Remote `origin/optimization/firewatch-v2`:** `9ea5d176487407cd240d450b3122a12a1c6f8d52`
- **Final Scientific Verdict:** **`WEEK 6: BLOCKED`** (`phase_3_eligible = false`, `official_far = null`)
- **Technical / Forensic Audit Verdict:** **`VERIFIED_READ_ONLY`** (100% dataset & repository integrity preserved)

---

## 1. Executive Summary Across Objectives A–F

1. **Git Integrity (Objective A — `git_snapshot.txt`):** `D:\DACN_NCKH` is clean on `week6/technical-closure-20261208` (`e4cfd5a0727d589cbc8ee6b376430c8a1e3cfb7d`), matching `origin/week6/technical-closure-20261208`. Runtime/test code is byte-identical since regression receipt `ed2acb5f`. Note that `origin/main` moved forward (`46999230...`, including PR #8 human-review package and PR #9 V2.3/week8 artifacts) and `origin/optimization/firewatch-v2` moved to `9ea5d176...`.
2. **EOF Tool Code Review & Validation (Objectives B & C — `eof_code_review.md`, `eof_validation_matrix.csv`):**
   - Existing `tests/test_negative_video_audit.py` passes **`26/26`** (`exit_code = 0`), but relies on synthetic `mp4v`/mock captures and does NOT catch real H.264/fMP4 defects.
   - Testing `NegativeVideoTechnicalAuditor.probe_video_stream` against **10 independent synthetic H.264/AAC cases** revealed critical remaining flaws in `HEAD` (`e4cfd5a0`):
     - **Critical False Negative (`case10_corrupt_pframe_concealment`):** `ffmpeg -xerror` catches `corrupt decoded frame` (`exit=3199971767`), while OpenCV conceals and returns `100/100` frames; `L404–410` ignores `decoder_errors` when `diff <= 0`, and `L380–392` omits `-xerror` + silently skips `ffmpeg` after a hardcoded `timeout=15` (`VN_NEG_10` itself timed out at `150s` in our probe subprocess).
     - **Truncated Final Packet Misclassified (`case07`):** Returns `UNKNOWN_EOF` instead of `DECODE_ERROR` despite explicit FFmpeg `Invalid NAL unit size`.
     - **VFR / Null-Muxer & Duration Bugs (`case05`, `case08`, `case09`):** `ffmpeg -f null -` triggers false-positive `"invalid"` DTS muxer warnings on valid VFR/PTS-gap streams; `is_vfr` is never returned; `audit_all()` L603 computes `decoded_dur = dec_fc / fps`; feeding container duration (`audio > video`) into `expected_frames` triggers false `TRUNCATED_STREAM`.
     - **Docs Drift:** `docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md:19,33` still documents the superseded `15beff46` seek/binary-search heuristic and the false claim that `VN_NEG_10` decoded to frame 29,804.
     - **Real Manifest Impact:** Confirmed `runs/audits/week6/far_exposure_reconciliation.json:110` & `negative_video_integrity_manifest.csv:9` still carry `VN_NEG_10` as `PASS / NORMAL_EOF` from the historical probe.
3. **Three-Video Forensics Revalidation (Objective D — `three_video_integrity.csv`, `container_box_analysis.md`, `packet_frame_analysis.csv`):**
   - **SHA-256 Unchanged:** All three dataset files match metadata CSV and remain unmodified (`sha_unchanged = True`).
   - **`VN_NEG_10.mp4` (`291,944,941` B, `DECODE_FAILED`):** `moof`/`mdat`/`mfra` boxes intact (`81` fragments), AAC audio (`21,413` pkts, `497.23s`) decodes clean (`a_xerr=0`), video stops at `443.08s` (`26,558` pkts vs `26,557` nonfatal frames / `26,556` `-xerror` frames), leaving `+54.15s` audio-only tail. **Only 1 packet fails AVCC (`pkt_idx_0=26557`, `nal_len=7937 > 7149` remaining).** Auditor `probe_video_stream` exceeded `150s` timeout (`TIMEOUT_150S`).
   - **`VN_NEG_48.mp4` (`48,545,679` B, `DECODE_FAILED`):** `55` top-level boxes ending in `moof[26]` (`pos=44,152,997`, `raw_size32=0`). Nested `mdat` starts at `44,187,645` (`hdr=00427b486d646174`, `size=4,356,936`) + `mfra` (`pos=48,544,581`, `sz=1,098`, exact EOF `48,545,679`). Video stops at `86.57s` (`2,597` pkts, `2,534` nonfatal / `2,533` `-xerror`) vs `281.51s` audio (`12,122` pkts, `a_xerr=3199971767`). **Confirmed 2-layer defect:** `-8B` `trun.data_offset` (`+0B` `0/63` -> **`+8B` `62/63`** valid AVCC) PLUS truncated final video sample (`#62` `nal_len=338884 > 147446` remaining).
   - **`VN_POS_28.mp4` (`17,181,663` B, `DECODE_FAILED`):** `19` top-level boxes ending in `moof[8]` (`pos=12,063,429`, `raw_size32=0`). Nested `mdat` starts at `12,113,357` (`hdr=004d54746d646174`, `size=5,067,892`) + `mfra` (`pos=17,181,249`, `sz=414`, exact EOF `17,181,663`). Video stops at `33.87s` (`1,016` pkts, `991` nonfatal / `990` `-xerror`) vs `320.54s` audio (`13,803` pkts, `a_xerr=3199971767`). **Confirmed 2-layer defect:** `-8B` `trun.data_offset` (`+0B` `0/25` -> **`+8B` `24/25`** valid AVCC) PLUS truncated final video sample (`#24` `nal_len=25457 > 4124` remaining).
4. **Scientific Gate, MT1–MT5 & Regression (Objectives E & F — `scientific_gate_audit.md`, `regression_evidence_audit.md`):**
   - **Scientific Gate:** `BLOCKED`, `phase_3_eligible = false` (`0/5` positive events agreed, `0/13` Val negative videos verified, `0.0h / 5.0h` admissible FAR exposure).
   - **MT1:** `BLOCKED` | **MT2:** `PARTIAL` (`yolov8n` 3-seed `0.76670 ± 0.00051` PASS; `yolo11n` 2/3-seed `0.76856`; 10 YOLO runs + B2 missing; B1 measured `F1=0.02314`) | **MT3:** `BLOCKED` (`official_far = null`, OP `PROVISIONAL`) | **MT4:** `FAIL` on pilot `seed=42` (`replay_20%` `+1.58 pp VN / -3.05 pp D-Fire`) + 3-seed/Test `NOT_RUN` | **MT5:** `PARTIAL` (ONNX/OV CPU `PARITY_VERIFIED` `48/48`; TRT/CUDA-EP/OV-GPU `BLOCKED_ENVIRONMENT`; physical RTSP & Telegram phone latency `NOT_VERIFIED`) | **Error Analysis:** `BLOCKED` (`0/50` human-verified) | **Regression:** `PARTIAL` (`110/110` targeted PASS at `ed2acb5f`; `26/26` negative audit pytest PASS live; `11/11` SEC-F1 Windows OS failures in broad `ed2acb5f` suite).

---

## 2. Human-Required Blockers Before Any Phase 3 / Acceptance

1. Resolve AVI-to-MP4 ground-truth timeline mismatches (`POS_07` `+6.40s`, `POS_08` `~15.09s`, `POS_17`, `POS_18`) and obtain 2-annotator blind consensus on `5/5` Val positive events (and `>= 20` positive videos).
2. Remove `VN_NEG_10.mp4`, `VN_NEG_48.mp4`, `VN_POS_28.mp4` from valid decode cohorts (never use container audio duration as video exposure); supply clean, non-train-contaminated negative videos verified by both FFmpeg `-xerror` EOF AND human content sign-off to reach `>= 5.0h` (`>= 18,000s`).
3. Fix `scripts/audit_negative_video_technical_integrity.py` & `docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md` in an integration PR (`-xerror`, video-stream-only duration, fail on `decoder_errors` regardless of `diff <= 0`, configurable/no 15s FFmpeg timeout, reconcile `far_exposure_reconciliation.json`).
4. Complete 10% VN frame cross-review (`>= 312` frames) and resolve duplicate/scene leakage (`VN_POS_50 == VN_POS_51`).
5. Re-run Scientific Gate to unlock `phase_3_eligible = true` before running Week 6 Ablation, MT3 FAR measurement, and locking `OFFICIAL` OP.
6. Human-verify `>= 50/60` Error Analysis candidates; allocate GPU budget for remaining 10 MT2 runs + B2 + 3-seed MT4 retraining on clean VN splits; provision TensorRT/CUDA-EP (or scope exemption); collect physical `>= 4` RTSP + live Telegram `<= 5s` phone receipts; run Linux CI (`ubuntu-latest`) on the unified PR branch.
