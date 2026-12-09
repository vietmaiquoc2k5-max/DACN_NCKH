# FireWatch Week 6 Forensic & EOF Auditor Closure Report (2026-12-09)

- **Run ID:** `week6_eof_closure_20261209_r1`
- **Working Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Parent Commit SHA:** `a852bcc15b9cb60c10395612632583601d239816`
- **`origin/main` HEAD (at check):** `469992308dae646d37ae2036fb9741ec5338d02e`
- **Merge Base (`main` vs `week6`):** `3f9ee7d8858c18059e56915224c8f3715382bdb3`
- **Technical Verdict:** `TECHNICAL PASS` (Targeted Regression `233 passed`; Auditor Suite `46 passed`; Broad Suite `1050 passed`, `11 failed` solely on pre-existing Windows OS SEC-F1 symlink/open-handle lock constraints).
- **Scientific Acceptance:** `BLOCKED` (`phase_3_eligible = false`, `admissible_far_exposure_hours = 0.0`, `FAR = UNDEFINED`).

## 1. Root Causes Closed (B1–B6)

| Blocker | Root Cause in Prior Auditor | Fix Implemented (`scripts/audit_negative_video_technical_integrity.py`) | Status |
|---|---|---|---|
| **B1** | `diff <= 0` / tail-readability check preempted `decoder_errors` and `rc != 0`, misclassifying streams where OpenCV still returned all frames (`100/100`) despite H.264 concealment errors as `NORMAL_EOF`. | Added multi-signal ordering: timeout (`TIMEOUT`) -> missing/0-byte/no-video -> FFmpeg `rc != 0` / genuine `decoder_errors` -> tail/frame truncation (`TRUNCATED_STREAM` / `DECODE_ERROR`) -> `NORMAL_EOF`. | `VERIFIED` |
| **B2** | Truncated tail / corrupt final AVCC NAL lengths fell through into `UNKNOWN_EOF` instead of `DECODE_ERROR`. | Added explicit `-err_detect +explode -xerror` FFmpeg full decode verification and strict classification of decoder errors / incomplete streams as `DECODE_ERROR` / `TRUNCATED_STREAM`. | `VERIFIED` |
| **B3** | Timeout could silently swallow exceptions or leave orphaned `ffmpeg` child processes. | Added `_run_subprocess_with_cleanup()` (`Popen`, `communicate(timeout=...)`, explicit `proc.kill()` + pipe drain on `TimeoutExpired`), positive `ffmpeg_timeout_sec` validation (`DEFAULT_FFMPEG_TIMEOUT_SEC = 300.0`), and dedicated `EOFStatus.TIMEOUT`. | `VERIFIED` |
| **B4** | Container duration (`format.duration`) could leak into exposure duration when audio/container outlasted truncated video streams (`VN_NEG_10`, `VN_NEG_48`, `VN_POS_28`). | Separated `stream_duration_sec` and `container_duration_sec`; strictly computes `decoded_duration_sec` / FAR exposure from video stream duration only, emitting an explicit mismatch note. | `VERIFIED` |
| **B5** | Relied heavily on `CAP_PROP_POS_MSEC` / naive delta instead of container packet timing. | Added `_inspect_with_ffprobe()` using `-show_entries packet=pts_time,dts_time,duration_time,flags` and stream metadata (`start_time`, `duration`, `nb_frames`), tracking `timestamp_basis`, `stream_start_time_sec`, `pts_monotonic`, `dts_monotonic`, and true `is_vfr`. | `VERIFIED` |
| **B6** | Null muxer non-monotonic DTS stderr on clean VFR/PTS-gap streams caused false decode errors, while stderr provenance was incomplete. | Added `_NULL_MUXER_DTS_WARN_RE` filter into `muxer_warnings` while preserving strict `-err_detect +explode -xerror` failure detection (`_FFMPEG_DECODE_ERROR_RE`) and recording `ffmpeg_command`, `ffmpeg_version`, `ffmpeg_elapsed_sec`, `ffmpeg_timed_out`, and `process_return_code`. Also added dataset-dir output guard and timestamped default `--output-dir` under `runs/audits/week6_runs/<run_id>`. | `VERIFIED` |

## 2. Changed Files & SHA-256

- `scripts/audit_negative_video_technical_integrity.py` — SHA-256: `A4A1D2CB8496A5EB1A9A315093FC060F2C87170AE85A722B1A47FE4FC58D7047`
- `tests/test_negative_video_audit.py` (+446 lines; added 20 tests `TestHardenedForensicEOFRequirements`) — SHA-256: `CBFCA8EB742DED271BE215C0DFEE6943EF6DB02A7C3827666E110DEE319B7CF4`
- `docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md` — SHA-256: `46D4545F5717A5989ECAB32B7028AD8B663A6CC5E4A95A9BC8CDF4B5415F7A31`
- `deliverables/week6/week6_eof_auditor_closure_receipt_20261209.json` (new receipt)
- `reports/WEEK6_EOF_AUDITOR_CLOSURE_REPORT_20261209.md` (this report)

## 3. Three-Video Forensic Revalidation (Read-Only)

Artifact: `D:\FireWatch_Audit\eof_closure_20261209_run1\three_video_hardened_probe.json` (`SHA-256: 15551DE8B66CA5120F89A787B2CF0C2046723773EF9938C512271C21F5ED197D`).

| Video | Size (bytes) | SHA-256 (Before == After) | Decoded / Declared | Stream vs Container Dur | Status | Return Code | FAR Eligible |
|---|---:|---|---:|---|---|---|---|
| `VN_NEG_10.mp4` | 291,944,941 | `3ED5B015393CE74D1DA992DECE66CE4A4B7ABCD4B77CE5D3D23264794C4EACBE` | `26556 / 29804` | `443.076s` vs `497.2256s` | `DECODE_ERROR` | `3199971767` (`-1094995529`) | `false` |
| `VN_NEG_48.mp4` | 48,545,679 | `D1D098B094D507ACF1247A25AF855D8EE2CD518CB27363F282B774DE31354942` | `2533 / 8445` | `84.4s` vs `281.5056s` | `DECODE_ERROR` | `3199971767` (`-1094995529`) | `false` |
| `VN_POS_28.mp4` | 17,181,663 | `6A5ECA4C5A59DF3A142725F74EF4F316BBAF985AC95471C8F828431359EAE21B` | `990 / 9616` | `32.9667s` vs `320.5384s` | `DECODE_ERROR` | `3199971767` (`-1094995529`) | `false` |

> Note: Prior `trun.data_offset` `+8` byte shift remains recorded strictly as an unapplied **HYPOTHESIS**; zero bytes were altered, remuxed, or re-encoded in any original file.

## 4. Test & Regression Matrix

1. **Auditor Standalone (`tests/test_negative_video_audit.py`):** `46 passed` in `45.58s`, exit code `0` (`auditor_tests.log`, SHA-256 `4843FB1BAE55F087575F27163CBC3AE8C3EFDDB7207061D0C0AADA75BB82D1A0`).
2. **Dependent Ingestion & Consistency Suites (`test_negative_video_ingestion_pipeline.py` + `test_video_audit_and_consistency.py`):** `77 passed` in `49.15s`, exit code `0`.
3. **Week 6 & Core Targeted Regression (13 files):** `233 passed` in `180.67s`, exit code `0` (`targeted_regression.log`, SHA-256 `403B7ABDB34849E60182F199F69F3D077A224C2474291283870928D1AF6804CF`).
4. **Broad Full Suite (`-m "not hardware and not external_service and not stability"`):** `1050 passed, 11 failed, 5 skipped, 4 deselected, 83 subtests passed` in `319.74s`, exit code `1` (`broad_regression.log`, SHA-256 `EAFB1D92CD6A9A036EECD3657E15B73511EDB01980DC4C9A621C6074FFBB1D83`).
   - All `11` failures belong to `tests/test_validation_gate.py::TestValidationGateAuditor` on Windows due to OS symlink privilege (`WinError 1314`) and Windows open-handle file/directory locking (`WinError 5`), identical to historical baseline (`1030 passed -> 1050 passed`, reflecting the `+20` new auditor tests).
   - `5` skipped: `4` missing optional `fastapi` (`test_telegram_reconnect.py`, `test_week7_api.py`, `test_week7_security.py`, `test_week7_telegram_management.py`) and `1` Windows symlink privilege (`test_week6_cohort.py`).

## 5. Scientific Gate & Limitations

- **Scientific Gate:** Remains `BLOCKED` (`phase_3_eligible = false`, `positive_events_agreed = 0/5`, `negative_videos_verified = 0/13`, `admissible_far_exposure_hours = 0.0 / 5.0`, `FAR = UNDEFINED`).
- **Known Limitations:** SEC-F1 filesystem TOCTOU tests require Linux CI / Windows elevated symlink & POSIX unlink semantics; `VN_NEG_10.mp4`, `VN_NEG_48.mp4`, and `VN_POS_28.mp4` remain undecodable after their failure offsets and cannot contribute to FAR exposure without human re-acquisition / adjudication.
