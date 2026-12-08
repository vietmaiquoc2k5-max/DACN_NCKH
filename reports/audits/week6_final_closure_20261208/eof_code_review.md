# CODE REVIEW & VALIDATION OF EOF TECHNICAL INTEGRITY AUDITOR

- **Target Files Audited:**
  1. `scripts/audit_negative_video_technical_integrity.py` (historical commit `15beff46` AND current `HEAD` `e4cfd5a0`)
  2. `docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md` (`e4cfd5a0`)
  3. `tests/test_negative_video_audit.py` (`e4cfd5a0`)
- **Validation Matrix Source:** `D:\FireWatch_Audit\week6_final_closure_20261208_225642\eof_validation_matrix.csv` (10 independent synthetic FFmpeg H.264/AAC fixtures)
- **Pytest Verification:** `python -B -m pytest -p no:cacheprovider -v tests/test_negative_video_audit.py` -> **26 passed in 17.92s (`exit_code=0`)**

---

## 1. Historical vs. Current Implementation Comparison (`15beff46` vs. `e4cfd5a0`)

| Dimension | Commit `15beff46` (2026-11-17) | Current `HEAD` (`e4cfd5a0`, updated in `36e25c5b`) | Impact / Remaining Risk |
|---|---|---|---|
| **Decode Strategy** | Checkpoint seek (`p50`, `p95`; `p25`/`p75` computed at L284–286 but unused!) + binary search (`while low <= high:` L300–308) | Sequential `cap.read()` loop (L337–349) + single tail seek at `effective_declared_fc - 1` (L356–366) + `ffmpeg -v error` (L380–392) | Fixes monotonicity assumption for simple truncated MP4, but introduces new false-negative paths documented below. |
| **EOF Tolerance Rule** | Lines 339–349: marked `NORMAL_EOF` whenever `diff <= 10` or `diff_pct <= 0.5%` without verifying duration/errors | Lines 411–432: tightens padding check (`len(decoder_errors)==0 and diff <= 2 and last_pts_sec >= target_dur - 2/fps`), sends unverified small deficits to `UNKNOWN_EOF` | Improvement for clean padding, **but `diff <= 0` (L404–410) still forces `NORMAL_EOF` even when `decoder_errors` is non-empty**, and `diff > 0` sends FFmpeg-corrupted streams with small deficit (`case07`) to `UNKNOWN_EOF`/`TRUNCATED_STREAM` instead of `DECODE_ERROR`. |
| **Timestamp Handling** | Line 310: `last_pts = decoded_fc / effective_fps` unconditionally | Uses `CAP_PROP_POS_MSEC` during sequential read (L342–349), falls back to `decoded_fc / effective_fps` if `<= 0` (L351–352); **`audit_all()` L603 still uses `dec_fc / fps` for `decoded_dur`** | `is_vfr` (L369–375) is computed locally and only written to `notes` (never returned); `decoded_dur` in manifest ignores PTS gaps/VFR. |
| **Why Historical Manifests Certified `VN_NEG_10`** | `15beff46` binary search produced `decoded_fc=29804`, `last_pts=443.04`, `status=NORMAL_EOF / PASS` in `runs/audits/week6/negative_video_integrity_manifest.csv:9` & `far_exposure_reconciliation.json:110` | `data/negative_videos_manifest.json` later marked `VN_NEG_10` as `TRUNCATED_STREAM`, yet `far_exposure_reconciliation.json` was not aligned | Demonstrates exact real-world failure mode of seek/binary-search & decoder-error-blind probing. |

---

## 2. Exact Defects Verified in Current Codebase (`e4cfd5a0`)

1. **`diff <= 0` Forces `NORMAL_EOF` Ignoring `decoder_errors` (`scripts/audit_negative_video_technical_integrity.py:404-410`):**
   - Even if FFmpeg detects decode corruption or invalid NAL units, any video where `decoded_fc >= effective_declared_fc` returns `EOFStatus.NORMAL_EOF.value` (errors are only appended to `notes` afterwards at L433–434).
   - Verified empirically by **`case10_corrupt_pframe_concealment.mp4`** (`FALSE_NEGATIVE_AUDITOR`): OpenCV concealed the damaged P-frame and returned `100/100` frames -> auditor returned `NORMAL_EOF`.
2. **FFmpeg Invocation Lacks `-xerror`, Silently Swallows Errors & 15s Timeouts (`scripts/audit_negative_video_technical_integrity.py:380-392`):**
   - Command runs `["ffmpeg", "-v", "error", "-i", str(video_path), "-f", "null", "-"]` with **`timeout=15`** and `except Exception: pass` (L391–392).
   - Without `-xerror` (and `-err_detect +explode`), FFmpeg exits `0` on `VN_NEG_10.mp4`, `VN_NEG_48.mp4`, `VN_POS_28.mp4`, `case02`, `case03`, `case07`, and `case10` (`case10` emits zero stderr without `-xerror`!).
   - With a hardcoded 15-second timeout and silent `except Exception: pass`, long 1080p60/1h+ videos (e.g., `VN_NEG_01`, `VN_NEG_04`, `VN_NEG_10`) exceed 15s and silently skip FFmpeg error checking completely!
3. **FFmpeg Null-Muxer Warning False-Positive Pattern (`scripts/audit_negative_video_technical_integrity.py:381,389`):**
   - Running `-f null -` on valid VFR / PTS-gap streams (`case05_vfr_timestamps`, `case09_midstream_pts_gap`) emits `[null @ ...] Application provided invalid, non monotonically increasing dts to muxer in stream 0`. Substring filter `"invalid"` at L389 captures this harmless null-muxer diagnostic into `decoder_errors` while `-xerror` exits `0`.
4. **`can_read_tail` Single-Frame Tail Seek Blind Spot (`scripts/audit_negative_video_technical_integrity.py:356-366`):**
   - Only checks a single frame `effective_declared_fc - 1`. It misses mid-stream corruption if `decoded_fc == effective_declared_fc` (concealment), OR if `declared - 1` is non-keyframe/padded (leading to `TRUNCATED_STREAM` instead of `DECODE_ERROR`). Also relies on OpenCV `CAP_PROP_FRAME_COUNT` / seek, not demuxer packet inspection.
5. **Truncated Final Video Packet Classified as `UNKNOWN_EOF` Instead of `DECODE_ERROR` (`scripts/audit_negative_video_technical_integrity.py:425-428`):**
   - Verified in **`case07_truncated_last_packet_avcc.mp4`** (100 packets, final AVCC NAL length > payload, mimicking `VN_NEG_10`): OpenCV decodes `99/100` frames; FFmpeg logs `Invalid NAL unit size` and `Decoding error`; yet L425–428 assigns `UNKNOWN_EOF` ("Unsafe tolerance rejected") instead of checking `decoder_errors` first to assign `DECODE_ERROR`.
6. **Container-vs-Video Duration/Frame Mismatch Trap (`scripts/audit_negative_video_technical_integrity.py:308,602-603`):**
   - Verified in **`case08_audio_longer_than_video.mp4`**: When container duration (`8.0s` from AAC audio) is mistakenly used to compute `expected_frames = 200` while the video stream is an intact `3.0s` (`75` frames), `effective_declared_fc = max(75, 200) = 200` (L308) causes an intact video stream to be classified `TRUNCATED_STREAM`. Conversely, if container duration is trusted for exposure (`video_dataset_list.csv`), `54s–286s` of audio-only dead air is falsely counted as visual FAR exposure.
7. **`is_vfr` Dropped & `decoded_dur` Computed via CFR Division (`scripts/audit_negative_video_technical_integrity.py:369-375,603`):**
   - `probe_video_stream` never returns `is_vfr` (so `VideoIntegrityRecord.is_vfr` defaults to `False`), and `audit_all()` L603 computes `decoded_dur = (dec_fc / fps)` rather than actual decoded PTS span (`4.0s` vs `6.96s` in PTS-gap / VFR scenarios when nominal CFR FPS is in manifest).
8. **Silent Break in `_load_trusted_receipts()` (`scripts/audit_negative_video_technical_integrity.py:270-273`):**
   - Stops iterating candidate JSON files as soon as any single receipt yields >=1 PASS record (`if receipts: break`), silently ignoring PASS receipts in other receipt files.
9. **Stale Guide Documentation Drift (`docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md:19,33`):**
   - Line 33 still documents the deprecated `15beff46` rule (`Frame 0, 25%, 50%, 75%, 95%` + `<= 10 frames or <= 0.5%` = `NORMAL_EOF`).
   - Line 19 still asserts `VN_NEG_10` suffered an error at frame 26,556 yet continued decoding through frame 29,804 — directly falsified by packet forensics (`#26557` is the final video packet at `443.06s`; `443.08s..497.23s` is AAC audio only).
10. **Test Suite Blind Spots (`tests/test_negative_video_audit.py`):**
    - Uses synthetic OpenCV `mp4v` (`create_synthetic_mp4`) and Python mock captures (`MockCorruptedCapture`, `MockVFRCapture`) rather than real H.264/AAC fMP4 bitstreams with `trun`/`avcc`/B-frame/concealment defects; `26/26` tests pass without exercising bugs #1–#5 above.

---

## 3. Summary of 10-Case Validation Matrix (`eof_validation_matrix.csv`)

| Case ID | Expected Behavior (Oracle) | `probe_video_stream` Status | Verdict | Root Cause Revealed |
|---|---|---|---|---|
| `case01_valid_cfr_normal` | `NORMAL_EOF` (75/75, xerr=0) | `NORMAL_EOF` (75/75) | `AGREE_CLEAN` | Clean baseline |
| `case02_tail_truncated_fmp4` | Corrupt/Truncated (xerr!=0, AVCC bad #62) | `TRUNCATED_STREAM` (62/75, FFmpeg stderr recorded) | `AGREE_CORRUPT_STATUS_TRUNCATED` | Detects cut, though classifies `TRUNCATED_STREAM` even with FFmpeg error |
| `case03_midstream_corrupt_tail_ok` | `DECODE_ERROR` (stopped 35/100, tail 99 ok) | `DECODE_ERROR` (35/100) | `AGREE_CORRUPT` | Tail seek catches this specific non-concealed mid-stream abort |
| `case04_h264_bframes` | `NORMAL_EOF` (75/75, 24 non-mono packet PTS) | `NORMAL_EOF` (75/75) | `AGREE_CLEAN` | Handles valid B-frame reordering without false positive |
| `case05_vfr_timestamps` | `NORMAL_EOF` VFR (120/120, xerr=0) | `NORMAL_EOF` (120/120, *spurious null-muxer stderr in notes*) | `DIVERGENT_NOTES` | Spurious `[null]` DTS line matched `"invalid"` in L389 |
| `case06_nonmonotonic_pts_mono_dts` | `NORMAL_EOF` (75/75, 28 non-mono packet PTS, 0 DTS viol) | `NORMAL_EOF` (75/75) | `AGREE_CLEAN` | Monotonic DTS + B-frame PTS safe |
| `case07_truncated_last_packet_avcc` | `DECODE_ERROR` (xerr!=0, AVCC bad pkt #99) | `UNKNOWN_EOF` (99/100 + FFmpeg errors) | `DIVERGENT_CLASSIFICATION` | L425–428 returns `UNKNOWN_EOF` despite explicit FFmpeg NAL/decode error |
| `case08_audio_longer_than_video` | Video clean (75/75, 3.0s video vs 8.0s audio) | `NORMAL_EOF` (raw `expected=0`); **`TRUNCATED_STREAM` when `expected=200`** | `EXPOSED_METADATA_TRAP` | Using container duration for expected video frames causes false fail |
| `case09_midstream_pts_gap` | `NORMAL_EOF` with PTS gap (100f, span 6.96s) | `NORMAL_EOF` (`last_pts=6.96`, spurious `[null]` error, `fps=14.2857`) | `DIVERGENT_NOTES` | Spurious `[null]` warning + `audit_all` L603 CFR division risk |
| `case10_corrupt_pframe_concealment` | `DECODE_ERROR` (xerr=`3199971767`, `corrupt decoded frame`) | **`NORMAL_EOF` (100/100, 0 stderr errors)** | **`FALSE_NEGATIVE_AUDITOR`** | OpenCV conceals + FFmpeg lacks `-xerror` + L408 forces `NORMAL_EOF` |
