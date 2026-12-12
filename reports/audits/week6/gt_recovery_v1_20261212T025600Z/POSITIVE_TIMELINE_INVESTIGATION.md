# Positive Timeline & ID Mismatch Investigation (`gt_recovery_v1_20261212T025600Z`)

## Executive Root Cause Finding

**Root Cause Proven Cryptographically & By Stream Metadata:** The reported `+6.400s` (`POS_07`) and `+15.094s` (`POS_08`) offset anomalies are **NOT** trimmed videos or corrupted GT offsets on their true source files. Rather, prior Week 6 audit scripts/worksheets conflated the **historical AVI benchmark videos** (`POS_07` = `posVideo5.874.avi`, `POS_08` = `posVideo6.875.avi`, `POS_17` = `testpos06.822.avi`, `POS_18` = `testpos07.823.avi`) with **completely different Vietnamese MP4 videos** (`VN_POS_07.mp4`, `VN_POS_08.mp4`, `VN_POS_17.mp4`, `VN_POS_18.mp4`)!

- **Never clamp** timestamps (`min(timestamp, duration)`) and **never link** `POS_XX` with `VN_POS_XX` as the same source video.
- Both sets of 4 videos (8 distinct physical files) have **distinct SHA-256 hashes, resolutions, codecs, FPS, and durations**.

## Forensic Side-by-Side Comparison (All 8 Physical Videos)

| Video ID | True File Path | SHA-256 (prefix) | Codec / Res | FPS (avg) | Decoded Frames | Stream Dur (s) | GT `events.jsonl` Interval(s) | EOF Status | Anomaly Explanation |
|---|---|---|---|---:|---:|---:|---|---|---|
| `POS_07` | `FireSmokeLabeler/videos/posVideo5.874.avi` | `dd0461b4fc58` | mpeg4 480x272 | 29.97 | 2406 | 80.2802 | FIRE [0.1s..80.28s] | `NORMAL_EOF` | GT end 80.28s matches AVI stream duration; conflating with VN_POS_07.mp4 (73.88s) caused +6.400s error. |
| `VN_POS_07` | `datasets/negative_videos/VN_POS_07.mp4` | `60d119f204a1` | h264 1280x720 | 25.0 | 1847 | 73.88 | None in events.jsonl (VN_POS candidate) | `NORMAL_EOF` | Distinct 720p MP4 (73.88s); NOT POS_07. Needs independent VN_POS human review. |
| `POS_08` | `FireSmokeLabeler/videos/posVideo6.875.avi` | `94bd37ea4a95` | mpeg4 352x288 | 10.0 | 258 | 25.8 | FIRE [0.4s..25.8s]; SMOKE [8.8s..25.8s] | `NORMAL_EOF` | GT end 25.80s matches AVI stream duration; conflating with VN_POS_08.mp4 (10.71s) caused +15.094s error. |
| `VN_POS_08` | `datasets/negative_videos/VN_POS_08.mp4` | `ecdccc494555` | h264 1280x720 | 29.9829 | 321 | 10.706089 | None in events.jsonl (VN_POS candidate) | `NORMAL_EOF` | Distinct vertical 720x1280 MP4 (10.71s); NOT POS_08. Needs independent VN_POS human review. |
| `POS_17` | `FireSmokeLabeler/videos/testpos06.822.avi` | `fb28263a6215` | mjpeg 320x240 | 10.0 | 201 | 20.1 | SMOKE [0.4s..20.1s] | `NORMAL_EOF` | GT end matches AVI duration; distinct from long VN_POS MP4. |
| `VN_POS_17` | `datasets/negative_videos/VN_POS_17.mp4` | `12b0557237d1` | h264 1280x720 | 25.0 | 37511 | 1500.44 | None in events.jsonl (VN_POS candidate) | `NORMAL_EOF` | Long distinct 720p MP4; NOT POS_17/POS_18. |
| `POS_18` | `FireSmokeLabeler/videos/testpos07.823.avi` | `f6d26e5c3a95` | mjpeg 320x240 | 10.0 | 701 | 70.1 | SMOKE [11.2s..70.1s] | `NORMAL_EOF` | GT end matches AVI duration; distinct from long VN_POS MP4. |
| `VN_POS_18` | `datasets/negative_videos/VN_POS_18.mp4` | `beb07e78c7e9` | h264 1280x720 | 30.0 | 132750 | 4425.0 | None in events.jsonl (VN_POS candidate) | `NORMAL_EOF` | Long distinct 720p MP4; NOT POS_17/POS_18. |

## Human Decisions Required

1. **Confirm Source Identity Separation:** Coordinator formally confirms `POS_07/08/17/18` map exclusively to `datasets/test_videos/pos/*.avi` (matching `data/video_dataset_list.csv` and `ground_truth_studio/integrity_service.py`) and are disjoint from `VN_POS_07/08/17/18.mp4`.
2. **Blind Human Review:** Reviewers A & B inspect BLIND contact sheets and full source videos in Ground Truth Studio (`http://127.0.0.1:8514`) to submit independent onset/offset annotations for all 5 Validation positive events and separate VN_POS candidates.
