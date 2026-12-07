# ANTI AGENT — KIỂM TOÁN TOÀN BỘ BLOCKER & KẾ HOẠCH HOÀN THIỆN TUẦN 6 FIREWATCH (READ-ONLY)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Thời điểm xác minh live:** `2026-12-07T23:47+07:00`
- **Quy định bắt buộc:** STRICT READ-ONLY — Chỉ đọc commit, tree, blob, diff, manifests, receipts và logs. Không chỉnh sửa mã nguồn/dữ liệu nghiên cứu, không nâng trạng thái `BLOCKED`/`HOLD`/`PENDING`/`FAIL` thành `PASS`.

---

## 1. Executive Summary

- **Verdict tổng thể Tuần 6:** **`BLOCKED`** (**KHÔNG ĐƯỢC PHÉP ghi `COMPLETE`**).
- **Trạng thái `origin/main` (`3f9ee7d8858c18059e56915224c8f3715382bdb3`):** `FINAL_RELEASE_GATE.json` (`blob 3b6f55b57474`) tự xác nhận `scientific_acceptance = BLOCKED`, `phase_3_eligible = false`, `operating_point = PROVISIONAL`, `official_far = null`, `TELEGRAM_RECEIPT.json` (`blob 815c1be3cb0d`) có `acceptance_status = BLOCKED` (toàn bộ timestamp đo thật đều `null`).
- **Hạng mục cốt lõi còn kẹt:** `MT1=BLOCKED`, `Gate=BLOCKED` (kèm 2 lỗi fail-open P0 chưa vá trên `origin/main`), `MT2=PARTIAL` (2/4 kiến trúc), `MT3=BLOCKED` (`FAR=UNDEFINED`), `MT4=FAIL` (pilot seed42 `+1.58/-3.05 pp`), `MT5=PARTIAL`, `Ablation=NOT_RUN`, `Export=PARTIAL` (TensorRT `BLOCKED`), `Error analysis=BLOCKED` (`0/50` verified), `Regression=PARTIAL`.

---

## 2. Git HEAD và Branch Matrix (Phase 0 — Live `git ls-remote --heads origin`, exit `0`)

| Branch | Vị trí | HEAD SHA | Parent SHA | Commit Date | Commit Message | Merge-base vs `origin/main` | Ahead / Behind vs `origin/main` |
|---|---|---|---|---|---|---|---|
| `origin/main` | Remote | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `53e02509b2f5`, `b6b34856c98b` | `2026-12-07T16:54:58+07:00` | `Merge pull request #7 from vietmaiquoc2k5-max/week8/docker-acceptance-20261207` | `3f9ee7d8858c` | `0 / 0` |
| `origin/sync/fix4-all-files-20261207` | Remote + Local `HEAD` | `6666364b7c8ea7970ebe0f49a344054d9aeb64f7` | `0db764364ffb` | `2026-12-07T23:39:40+07:00` | `docs(audit): add comprehensive Week 6 audit and recovery report (2026-12-07)` | `3f9ee7d8858c` | `+5 / 0` |
| `origin/optimization/firewatch-v2` | Remote | `fbd11dbe00dca1caec70f87b232963637e5321f3` | `53ca60f7560a` | `2026-12-07T20:39:12+07:00` | `docs: identify canonical and checkout hashes for the V2.2 receipt` | `3f9ee7d8858c` | `+11 / 0` |
| `origin/audit/week6-human-review-20261206` | Remote | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `a829ced69072` | `2026-12-06T21:34:54+07:00` | `audit: add week6 human review and validation gate blocker package` | `a829ced69072` | `+1 / -9` |
| `origin/publish/week6-hardening` | Remote | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `a74415c3261a` | `2026-11-30T17:02:53+07:00` | `fix: restore week5 APIs and test dependencies` | `7d6cb0ac3800` | `0 / -42` |
| `origin/release/week6-engineering-selective` | Remote | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | `0275afeb5456` | `2026-11-30T16:07:01+07:00` | `fix(week6): harden ablation execution and resume guards` | `dd46fc22fbbc` | `0 / -66` |
| `fix-4` | **Local-only (không có trên `origin`)** | `ac2ad282caa8b79a755cd6994070ce93821b2e95` | `13ae2abc81fb` | `2026-12-07T21:30:14+07:00` | `chore(fix-4): commit all 121 pending project files, audits, scripts, and tests` | `0275afeb5456` | `+9 / -67` |
| `main` (local) | Local (lỗi thời) | `2f768050edb8e5bbd062ff20747df1df2673de51` | `1ec931670ab1` | `2026-11-15T19:13:42+07:00` | `feat: add domain adaptation and replay dataset modules along with test suite` | `2f768050edb8` | `0 / -89` |

- **Working-tree status:** `working_tree_clean=True` (trên `sync/fix4-all-files-20261207` @ `6666364b`).

---

## 3. Commit / Diff Audit & Phase 9 Cross-Branch Integration

- **`origin/main` (`3f9ee7d8`):** PR #6 (`53e02509`) và PR #7 (`3f9ee7d8`) có `diff vs parent1 == 0` vì payload đã cherry-pick trước vào `10968569`, `b9c6a2e0`, `1805836e`, `3be7c07d`.
- **Nằm ngoài `origin/main` (KHÔNG tính là trạng thái của `main`):**
  - `sync/fix4-all-files-20261207` (`6666364b`): `scripts/validate_week6_gate.py` fail-closed `1.850` dòng (`blob fbb40d34`), bộ test P0 (`test_week6_gate_fail_closed.py`, `test_sec_f1_*`, `test_week6_manifest_hash_parity.py`) và 4 báo cáo kiểm toán (`bf51f2c6`..`6666364b`); lưu ý còn 1 file rác `-remote --heads origin`.
  - `optimization/firewatch-v2` (`fbd11dbe`, `+11` commits): CUDA micro-batch scheduler, `FramePacket`, ONNX CPU optimization, benchmark RTSP 1/4/9 cam (`imgsz=640`) và broad pytest `840/845`.
  - `audit/week6-human-review-20261206` (`e1a48f2a`): gói 13 file blind review M0.
  - `fix-4` local (`ac2ad282`): bị chặn push (`GH001`) vì `49e62b2e` chứa 6 video `154–190 MB`, đi sau `main` `67` commits.
- **Phase 9 Kiến trúc chuỗi xử lý trên `origin/main` (`3f9ee7d8`):**
  - `Camera/RTSP/Webcam/File → Acquisition → Detector → ByteTrack → TemporalVerifier → Event → SQLite → Alert Dispatcher → Dashboard/Telegram`: Đã cài đặt (`src/camera_manager.py` `blob d6764cdfe1`, `src/detector.py` `3ac5e245e6`, `src/bytetrack_adapter.py` `27ab800f76`, `src/temporal_verifier.py` `e22558d61d`, `src/database.py` `429fc63cd7`, `src/alert_manager.py` `8dcd530b56`, `src/telegram_alerts.py` `0962100f28`, `web_app.py` `50a909094a`).
  - **Cơ chế an toàn đã xác minh trong code:** `ByteTrackAdapter` & `TemporalVerifier` cô lập theo từng camera (`camera_manager.py` `L492, L501`), reconnect (`L142, L508`), `stop_monitoring` (`L2243`), queue có giới hạn (`L558, L651`); `database.py` tách `event_id` & `acknowledge` (`L63–115`); `telegram_alerts.py` tách `SENT` (`L108, L261`), `FAILED` (`L57–592`), `AMBIGUOUS` (`L29–245`), hỗ trợ `sendPhoto`, GPS/latitude, retry & che token (`L35–75`).

---

## 4. MT1 Blocker Matrix

`BLOCKED | 0.0 h/5.0 h neg verified, 8/24 pos (0/5 Val), VN 10% cross-review NOT_VERIFIED | origin/main 3f9ee7d8 | scientific_provenance_summary.json | Thiếu human review dương/âm/VN, lệch POS_07/08, rò rỉ cảnh | Human | Duyệt 2 người & khóa mapping`

| ID | Video / Event | SHA | Nguồn | Duration | FPS | PTS | Split | Reviewer | Trạng thái | Việc cần người thực hiện |
|---|---|---|---|---:|---:|---|---|---|---|---|
| `B-MT1-1` | `POS_07` (`VAL_POS_07_FIRE`) | Pin trong forensic report (`video_dataset_list` thiếu cột SHA) | `posVideo5.874.avi` (ghim nhầm `VN_POS_07.mp4`) | `80.28 s` | `29.97` | **Vượt biên `+6.400 s`** | Val | `annotator_01` / `None` | `BLOCKED` | Xác nhận nguồn `.avi` gốc, chấm mù 2 người |
| `B-MT1-2` | `POS_08` (`VAL_POS_08_FIRE/SMOKE`) | nt | `posVideo6.875.avi` (ghim nhầm `VN_POS_08.mp4`) | `25.80 s` | `10.0` | **Vượt biên `~15.094 s`** | Val | `annotator_01` / `None` | `BLOCKED` | Xác nhận timeline nguồn `.avi`, chấm mù 2 người |
| `B-MT1-3` | `POS_17`, `POS_18` | nt | `testpos06/07.avi` (ghim nhầm `.mp4`) | `20.10 s` / `70.10 s` | `10.0` | Trong biên `.avi` | Val | `annotator_01` / `None` | `BLOCKED` | Xác nhận mapping `.avi` & đồng thuận 2 người |
| `B-MT1-4` | `12` video dương khác (`POS_01,06,09,11,13–16,19–22`) | `NOT_VERIFIED` trong CSV | `datasets/test_videos/pos/*.avi` | `21.47–109.58 s` | `4.69–30.0` | Chưa kiểm từng clip | Chưa tách rõ | `annotator_01` / `None` | `BLOCKED` | Kiểm PTS + xác nhận người thứ 2 để đạt ≥20 dương (`8/24` đã `cross_verified`) |
| `B-MT1-5` | `79` video âm (`negative_videos_manifest.json`) | Có SHA từng file (`VN_NEG_01` `2a149fd6...`) | `datasets/negative_videos` & `test_videos/neg` | `7.1312 h` khai báo / `6.9689 h` decode | `25–60` | `19` `NORMAL_EOF`, `58` `NEEDS_REVIEW`, `2` `TRUNCATED_STREAM` (`VN_NEG_10`/`48`) | `None` (`79/79`); `3.446 h` nhiễm train | `0` (`79/79 PENDING_HUMAN_REVIEW`) | `BLOCKED` | Giải quyết Cohort 12 (`1.4023 h`, HOLD 44/45), loại file cụt/nhiễm train, duyệt thêm `≥3.60 h` đạt `≥5.0 h` sạch |
| `B-MT1-6` | Tập VN (`3.121` f / `143` video) | `split_manifest.csv` | `datasets/vn_dataset/` | N/A | N/A | N/A | `1868/623/630` (`0` multi-split ID) | `1.361/2.521` không Reviewer ID; `10%` `NOT_VERIFIED` | `BLOCKED` | Cross-review độc lập ≥10% (≥312 ảnh), loại trùng byte `VN_POS_50=51` (`fe0ff123...`), xử lý cụm `SCENE_0cb59466783f80a1` xuyên train/val/test |

---

## 5. Gate / Operating Point Audit

`BLOCKED | phase_3_eligible=false, 0/5 Val pos, 0/13 neg, 0/18.000s exposure, FAR=UNDEFINED, OP=PROVISIONAL | origin/main 3f9ee7d8 | FINAL_RELEASE_GATE.json (blob 3b6f55b57474) & validate_week6_gate.py (blob a0ab6f991d80) | main còn 2 lỗi fail-open P0 + thiếu dữ liệu MT1 | Human + Developer | Merge bản Gate fail-closed 1.850 dòng & mở MT1`

- Cấu hình lịch sử `conf=0.35, K=3, N=8, feature=0.02, cooldown=5s, gap=2s`: `operating_point.status = PROVISIONAL`, `lock_status = UNLOCKED` (`configs/experiments/week6_protocol.yaml`, `blob aca606579e0f`).
- Vì `valid_negative_exposure = 0.0 h`: **`FAR = UNDEFINED`** (không ghi `0`, không tính Poisson CI, không tuyên bố giảm FAR).
- Lỗi P0 trên `origin/main`: `3f9ee7d8:scripts/validate_week6_gate.py` (`blob a0ab6f991d80`) cho phép `PROBED_OPENCV_OK_UNVERIFIED_EOF` và `sha_match=True` khi file thiếu trên đĩa; bản cứng `fbb40d34` mới chỉ nằm ở `sync`/`fix-4`.

---

## 6. MT2 Detector Matrix

`PARTIAL | 2/4 kiến trúc (yolov8n 3 seed, yolo11n 2 seed), thiếu >=2 kiến trúc & raw B1/B2 | origin/main 3f9ee7d8 | runs/detect/runs/benchmarks/* (50 files) | Thiếu yolo11n_seed42, YOLOv8s/YOLO11s/RT-DETR, per-class FIRE/SMOKE & raw B1/B2 | Developer | Train đủ >=4 kiến trúc x 3 seed + raw B1/B2`

| Kiến trúc | Seed | Checkpoint SHA-256 | Epochs | P | R | mAP@0.5 | mAP@0.5:0.95 | Mean ± SD (`mAP50`) | Evidence & Thiếu sót |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `YOLOv8n` | `42 / 123 / 456` | `f3631798...` / `620061ff...` / `4b01af75...` | `50` | `0.764–0.775` | `0.691–0.701` | `0.7636 / 0.7682 / 0.7636` | `0.4295 / 0.4418 / 0.4395` | `0.7651 ± 0.0026` | Committed `3f9ee7d8`; thiếu per-class FIRE/SMOKE & FPS raw CSV |
| `YOLO11n` | `123 / 456` | `f3381f9b...` / `0b96d6fc...` | `50` | `0.773 / 0.753` | `0.685 / 0.699` | `0.7626 / 0.7631` | `0.4397 / 0.4400` | `0.7629 ± 0.0004` (2 seeds) | **Thiếu `yolo11n_seed42`** & per-class/FPS |
| `YOLOv8s` / `YOLO11s` / `RT-DETR` | `42, 123, 456` | `NOT_FOUND` | `0` | — | — | — | — | `NOT_RUN` | **Thiếu hoàn toàn ≥2 kiến trúc độc lập** |
| `Baseline B1` (HSV/YCbCr+Motion) | N/A | N/A | — | — | — | — | — | `NOT_VERIFIED` | Chỉ có code + Markdown, thiếu raw log/JSON |
| `Baseline B2` (MobileNetV3) | — | `NOT_FOUND` | — | — | — | — | — | `NOT_VERIFIED` | Báo cáo Markdown ghi classification 200 ảnh (không trộn detection mAP), thiếu raw log & checkpoint SHA |

---

## 7. MT3 Temporal Matrix & Ablation

`BLOCKED | phase_3_eligible=false, FAR=UNDEFINED, 6/6 ablation NOT_RUN | origin/main 3f9ee7d8 | FINAL_RELEASE_GATE.json & local week6_ablation_results.csv | Gate BLOCKED | Human -> Developer | Mở Gate (MT1) rồi chạy ablation Val & khóa OP`

- `week6_ablation_results.csv`: 6/6 biến thể `NOT_RUN` (`VALIDATION_GATE_BLOCKED_AND_PHASE3_NOT_APPROVED`). `9` dry-run và `p4_synthetic_event_ablation.json` (`SYNTHETIC_ONLY`) không tính.

---

## 8. MT4 Adaptation Matrix

`FAIL | Pilot seed42 Replay 20% VN +1.58 pp (<+5 pp), D-Fire -3.05 pp (>2 pp); thiếu 3 seed & Test | origin/main 3f9ee7d8 (EVIDENCE_REGISTRY L105-127) & local comparison.json | M0 f3631798..., strategy_c 356a288f... | Cả 3 chiến lược FAIL ngưỡng; chưa có 3 seed & Test | Developer | Tinh chỉnh & chạy 3 chiến lược x 3 seed trên VN sạch`

- **Historical GPU pilot `seed=42` (`585/201` VN, `12.409/2.547` D-Fire, Replay `147` ảnh = `20.08%`, `0` Test — GIỮ NGUYÊN KHÔNG XÓA):** Baseline `0.4772` VN / `0.8388` D-Fire; Full `-0.12/-4.02 pp` (`FAIL`); Freeze `-0.54/-2.60 pp` (`FAIL`); Replay 20% `+1.58/-3.05 pp` (`FAIL`).
- **Recovered CPU run (`3f9ee7d8:recovered/mt4/*`):** chỉ xong Freeze (`30` ep, `VN=0.4728`), Full dừng `10/30` ep, không có Replay 20%, `runtime_git_revision = NOT_BOUND_IN_RECEIPTS`.

---

## 9. MT5 Deployment Matrix

`PARTIAL | Synthetic RTSP & 2h soak PASS; local AVI 640 <15 FPS; Physical RTSP & Telegram <=5s BLOCKED/NOT_VERIFIED | origin/main 3f9ee7d8 & optimization/firewatch-v2 fbd11dbe | CLOSURE_BENCHMARK_RESULTS.csv, soak_7200.json, TELEGRAM_RECEIPT.json (blob 815c1be3) | Thiếu RTSP vật lý, Telegram live receipt null, main benchmark dirty diff 416, V2.3 chưa merge | Developer + Human | Merge V2.3, đo clean SHA 640, RTSP thật & Telegram điện thoại`

- **Local AVI PyTorch (`cbb0ad36`):** 4-cam slowest GPU **`5.05 ± 0.48`**, CPU **`1.39 ± 0.02`**; **Local AVI Windows RTX 4050 (`640`):** GPU slowest **`12.70–12.78 FPS`** (`<15`).
- **Synthetic MediaMTX RTSP (`3f9ee7d8`, `b8309c89`+dirty diff `29ec79eb`, `416`, RTX 3060):** 4-cam GPU slowest `20.74–20.97`, ONNX CPU `10.66–10.72`; 2h soak (`7200.38 s`, exit `0`) slowest `21.04 FPS`, `0` lỗi H.264, SQLite `ok`.
- **Docker ONNX CPU staging (`1805836e`, synthetic `320x240@12FPS`, `416`):** slowest `9.73–10.04 FPS` (chỉ là staging).
- **V2.3 synthetic 30 FPS RTSP (`fbd11dbe`, CHƯA merge `main`, `640`):** 4-cam GPU `23.91–23.96`, 4-cam ONNX CPU `14.15–14.80`, 9-cam GPU `24.00`, 9-cam ONNX CPU `5.77`.
- **Telegram (`3f9ee7d8:TELEGRAM_RECEIPT.json`):** `run_id = pre-live-test-baseline`, toàn bộ timestamp & latency = `null`, `reviewer_confirmation = false`, **`acceptance_status = BLOCKED`**. (Phát hiện mâu thuẫn: `CLOSURE_INTEGRATION_RECEIPT.json` từng ghi `"USER_CONFIRMED"` nhưng đã bị phủ quyết bởi `FINAL_RELEASE_GATE.json` = `"DEFERRED_BY_USER"`).

---

## 10. Export / Parity Matrix

`PARTIAL | Local ONNX/OpenVINO CPU 48/48 parity (chưa commit main); TensorRT/ORT-CUDA/OV-GPU BLOCKED | local week6_windows_closure & 3f9ee7d8 ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json | m0_fp32_b1_fresh.onnx ba08172a..., m0_fp32_b1.xml 3c6da38c..., ONNX 416 4b8db0e5... | TensorRT thiếu môi trường, parity chưa commit main, ONNX 416 ở private archive | Developer | Cài TensorRT, verify parity/benchmark & commit manifest`

- **Đã đạt cục bộ (không fallback PyTorch):** ONNX FP32 b1/b4 (`opset 17`, `[1,3,640,640]`, `CPUExecutionProvider`) & OpenVINO CPU FP32 b1 (`CPU`): `Exported` + `Loaded` + `Inference-tested` + `Parity-verified` (`48/48` f, `42/42` det, `min_iou=0.999997`), **`Cross-machine verified = false`**.
- **Bị chặn (`BLOCKED`):** TensorRT FP16 (`No module named 'tensorrt'`, thiếu `trtexec`/`nvcc`), ORT CUDA EP (`onnxruntime 1.20.1` thiếu CUDA EP), OpenVINO GPU (`available_devices=['CPU']`).

---

## 11. Error Analysis Matrix

`BLOCKED | 60 ứng viên M0 (60 ảnh tồn tại), 0 reviewed, 0/50 human verified, 14/60 trôi PTS | origin/main 3f9ee7d8 (EVIDENCE_REGISTRY L136-139) & audit e1a48f2a | M0 f3631798..., local runs/week6_m0_error_catalog_20261206_ebf22804/ | 0/50 verified, 14/60 trôi timestamp, 1/60 thuộc Val | Human + Developer | Sửa 14 ca trôi PTS, tăng mẫu Val & duyệt người >=50 lỗi`

---

## 12. Regression Matrix

`PARTIAL | Broad pytest main 816/821 & v2.3 840/845 PASS (exclude hardware/external/stability); CI chỉ chạy 7 file; fix-4 còn 11 failed; Gate fail-closed tests chưa chạy trên main | origin/main 3f9ee7d8 & fbd11dbe | FINAL_RC_REGRESSION_RECEIPT.json, RC_BUG_FIX_REPORT.md, pytest.ini (blob 3d0c3c53) | Thiếu full regression thống nhất trên clean main sau merge Gate + V2.3 | Developer | Merge Gate + V2.3, mở rộng CI & chạy full regression`

- **Truy nguyên 3 lỗi lịch sử (`576 passed, 3 failed, 10 skipped, 1 deselected`, exit `1`):** (1) RTSP test ghi đè `docs/multicamera_rtsp_benchmark_report.md` → đã sửa sang `tmp_path` (`RC_BUG_FIX_REPORT.md`); (2) `TestV2Gates::test_timeout` (`WinError 32` launcher `.venv`) → đã đổi sang CPython gốc (`44/44 PASS`); (3) **Windows named pipe (`WinError 5`)** ở test 2 tiến trình Studio (`multiprocessing.Queue`) → **lỗi quyền môi trường sandbox Windows (không phải lỗi code production)**, tái hiện khi chạy dưới sandbox chặn IPC, đã PASS trong broad pytest môi trường Windows thường (`816/821` trên `1805836e`, `840/845` trên `fbd11dbe`); *10 skip* do thiếu `ffprobe`.

---

## 13. Evidence Provenance Registry

| Nhóm | Branch / Commit | File Path | Blob / Artifact SHA-256 | Trạng thái lưu trữ |
|---|---|---|---|---|
| Gate Verdict | `origin/main` `3f9ee7d8` | `deliverables/week8/validation/FINAL_RELEASE_GATE.json` | blob `3b6f55b57474` | Tracked |
| Gate Validator (cũ/lỗi) | `origin/main` `3f9ee7d8` | `scripts/validate_week6_gate.py` | blob `a0ab6f991d80` | Tracked (fail-open P0) |
| Gate Validator (cứng) | `sync` `6666364b` | `scripts/validate_week6_gate.py` | blob `fbb40d34d81e` | Tracked ngoài `main` |
| Protocol W6 | `origin/main` `3f9ee7d8` | `configs/experiments/week6_protocol.yaml` | blob `aca606579e0f` | Tracked |
| M0 Checkpoint | `origin/main` `3f9ee7d8` | `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` | SHA `f3631798de1cbc57...` | Tracked |
| Strategy C Checkpoint | Local only | `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/checkpoints/strategy_c_best.pt` | SHA `356a288f045dcc3d...` | Untracked local |
| ONNX 416 Runtime | External archive | `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\...\firewatch-best-416.onnx` | SHA `4b8db0e59711ae64...` | Ngoài repo (`0` LFS) |
| Telegram Receipt | `origin/main` `3f9ee7d8` | `deliverables/week8/validation/TELEGRAM_RECEIPT.json` | blob `815c1be3cb0d` | Tracked (`BLOCKED`) |
| V2.3 Benchmark | `optimization` `fbd11dbe` | `deliverables/week8/validation/PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json` | commit `fbd11dbe` | Tracked ngoài `main` |

---

## 14. Human Action List (6 Blocker Bắt Buộc Con Người)

1. Khóa mapping nguồn `.avi` gốc cho `POS_07`, `POS_08`, `POS_17`, `POS_18` (`B-MT1-1..3`).
2. Chấm mù & ký đồng thuận 2 người cho **≥ 20 video dương** (đủ `5/5` Val).
3. Hoàn tất duyệt Cohort 12 (giải quyết HOLD 44/45, loại `VN_NEG_10`/`48` cụt & `3.446 h` nhiễm train) và duyệt bổ sung đạt **≥ 5.0 h (`≥ 18.000 s`) âm tính sạch**.
4. Thực hiện cross-review độc lập **≥ 10% khung hình VN** (`≥ 312` ảnh có Reviewer ID) và xử lý trùng byte `VN_POS_50=51` + cụm `SCENE_0cb59466783f80a1`.
5. Duyệt & ký xác minh **≥ 50 lỗi** Error Analysis.
6. Cấp quyền PR hợp nhất nhánh vào `main`, xác nhận nguồn RTSP vật lý (hoặc biên bản giới hạn phạm vi với GVHD) và đo xác nhận ảnh Telegram trên điện thoại (`≤ 5 s`).

---

## 15. Agent Technical Action List (7 Blocker Kỹ Thuật Sau Khi Cấp Quyền)

1. **P0-Tech-1 (`Developer`):** Hợp nhất `scripts/validate_week6_gate.py` (`1.850` dòng) + test P0 + gói review lên clean `main` (bỏ file rác `-remote --heads origin`), sửa `.github/workflows/ci.yml` chạy full pytest, đồng nhất mâu thuẫn `CLOSURE_INTEGRATION_RECEIPT.json` vs `FINAL_RELEASE_GATE.json`. *Stop condition:* không tự sửa dữ liệu GT hay bỏ test.
2. **P1-Tech-2 (`Developer`):** Huấn luyện `yolo11n_seed42` + ≥2 kiến trúc (`YOLOv8s`, `YOLO11s`, `RT-DETR`) × 3 seed + chạy lại B1/B2 xuất raw JSON/logs & per-class FIRE/SMOKE + FPS. *Input:* `data_dfire.yaml` (split gốc).
3. **P1-Tech-3 (`Developer`):** Cài `tensorrt` / `onnxruntime-gpu` (được duyệt), xuất & kiểm chứng đủ 5 tầng (Export/Load/Inference/Parity/Benchmark) cho ONNX, OpenVINO, TensorRT FP16, commit manifest lên `main`.
4. **P1-Tech-4 (`Developer`):** Sửa `14/60` lỗi trôi PTS Error Analysis bằng decode PTS chính xác & bổ sung mẫu Val (không tự gán nhãn thay người).
5. **P1-Tech-5 (`Developer`):** Hợp nhất `optimization/firewatch-v2` (`fbd11dbe`) lên `main`, chạy benchmark 1/2/4-cam (`640`) trên clean SHA + RTSP thật + `collect_telegram_receipt.py` / `verify_telegram_receipt.py` + **full pytest regression** (`0 failed`, exit `0`).
6. **P2-Tech-6 (`Developer` — CHỈ CHẠY SAU KHI HUMAN MỞ GATE):** Chạy `scripts/run_week6_ablation.py --split val` (imgsz/conf/K/N/day-night/feature), khóa OP `OFFICIAL` + config hash trước Independent Test.
7. **P2-Tech-7 (`Developer` — SAU KHI VN SPLIT SẠCH):** Tinh chỉnh & chạy MT4 đủ 3 chiến lược × 3 seed + Independent Test, báo cáo trung thực kèm raw receipts.

---

## 16. Dependency Graph & 17. Critical Path

```mermaid
flowchart LR
    H1["P0: Human Review MT1 (Pos 20 / Val 5 / Neg 5h / VN 10%)"] --> G["Gate PASS (phase_3_eligible=true)"]
    T1["P0-Tech: Merge Fail-Closed Gate + CI"] --> G
    G --> E1["P2: MT3 & Week 6 Ablation (Val) -> Lock OP -> Test"]
    G --> E2["P2: MT4 3 Strategies x 3 Seeds (Clean VN)"]
    T1 --> T2["P1: MT2 (>=4 Detectors x 3 Seeds + B1/B2)"]
    T1 --> T3["P1: Export ONNX/OV/TRT Parity"] --> T4["P1: Merge V2.3 + MT5 Clean SHA + RTSP/Telegram + Full Regression"]
    T1 --> T5["P1: Fix 14 PTS + Human Verify >=50 Errors"]
    E1 --> F["Final Week 6 Acceptance Report"]
    E2 --> F
    T2 --> F
    T4 --> F
    T5 --> F
```

- **Critical Path (Đường găng quyết định thời gian hoàn thành):** **`P0-Tech-1` (Merge Gate fail-closed) → `P0-Human` (Duyệt MT1: `POS_07/08`, `5/5` Val dương, `≥5.0 h` âm sạch, `10%` VN) → `Gate PASS` (`phase_3_eligible=true`) → `P2` (MT3 & Ablation trên Val → Khóa OP → Test độc lập + MT4 3 seed) → Báo cáo nghiệm thu cuối.**

---

## 18. Acceptance Checklist

- [ ] `origin/main` có `validate_week6_gate.py` fail-closed (`1.850` dòng) & CI chạy full pytest.
- [ ] `Gate = PASS` (`phase_3_eligible = true`: `5/5` Val dương, `≥20` dương, `≥5.0 h` âm sạch, `≥10%` VN cross-review, `0` rò rỉ split).
- [ ] `MT2`: ≥4 kiến trúc × 3 seed (`mAP@0.5 ≥ 0.75`, `mean ± std`, per-class FIRE/SMOKE, FPS) + raw B1/B2.
- [ ] `MT3 & Ablation`: chạy thật trên Val, FAR `-≥50%`, Recall `-≤5 pp`, Delay `≤10 s`, OP khóa trước Test.
- [ ] `MT4`: 3 chiến lược × 3 seed + Independent Test (`VN +≥5 pp`, `D-Fire -≤2 pp`, hoặc báo cáo trung thực giới hạn).
- [ ] `Export & MT5`: ONNX + OpenVINO + TensorRT FP16 có parity (không fallback); 4-cam clean SHA GPU `≥15 FPS`, CPU `≥5 FPS`, soak `≥2h`, RTSP vật lý (hoặc văn bản giới hạn) & Telegram ảnh `≤5 s`.
- [ ] `Error analysis`: `≥50` lỗi human-verified (`0` trôi PTS); `Regression`: full suite `0 failed` trên clean `main`.

---

## 19. Risk Register

| Rủi ro | Mức độ | Nguyên nhân | Tác động | Giảm thiểu |
|---|---|---|---|---|
| Đóng Gate giả trên `main` | **P0 Cao** | `3f9ee7d8:validate_week6_gate.py` còn 2 lỗi fail-open | Nghiệm thu sai dữ liệu chưa xác minh | Merge ngay `fbb40d34` + chạy `test_week6_gate_fail_closed.py` |
| Thiếu hụt `≥3.60 h` video âm | **P0 Cao** | Cohort 12 chỉ có `1.4023 h`, `3.446 h` cũ nhiễm train | Không mở được Phase 3/MT3 | Thu thập & kiểm decode FFmpeg toàn luồng nguồn âm mới sạch |
| MT4 vẫn dưới ngưỡng `+5 pp / ≤2 pp` | **P1 Cao** | Tập VN nhỏ (`585/201` ảnh), chênh lệch miền lớn | Không đạt chỉ tiêu MT4 | Làm sạch nhãn VN, tăng mẫu VN sạch, điều chỉnh LR/replay & báo cáo trung thực |
| Thiếu GPU/TensorRT trên máy local | **P1 Trung bình** | Thiếu `tensorrt`/`trtexec`/`nvcc` & thời gian train 12+ runs MT2 | Kéo dài P1 | Dùng máy GPU có CUDA/TensorRT chuẩn, cố định seed & manifest |
| Trùng lặp/mâu thuẫn giữa 5 nhánh | **P1 Trung bình** | `fix-4` dính video >100 MB, V2.3/sync/audit chưa merge | Lệch bằng chứng khi hội đồng kiểm tra | Tạo 1 nhánh tích hợp sạch từ `3f9ee7d8`, hủy `fix-4` cũ |

---

## 20. Final Verdict & Trả lời 10 câu hỏi bắt buộc (Section 19)

### Verdict duy nhất: **`BLOCKED`**

1. **HEAD `main` mới nhất là gì?**  
   `origin/main` = `3f9ee7d8858c18059e56915224c8f3715382bdb3` (`2026-12-07T16:54:58+07:00`, `Merge pull request #7 from vietmaiquoc2k5-max/week8/docker-acceptance-20261207`). *(Local `main` đang bị chậm 89 commits ở `2f768050`; active local `HEAD` đang ở `sync/fix4-all-files-20261207` @ `6666364b`).*
2. **Tuần 6 đã hoàn thành chưa?**  
   **CHƯA (`BLOCKED`).**
3. **MT1–MT5 từng mục đạt/chưa đạt gì?**
   - **MT1 (`BLOCKED`):** Đạt D-Fire mirror, `3.121` frame VN tách video ID, `8/24` video dương `cross_verified`; **chưa đạt** `0.0 h / 5.0 h` âm verified, `0/5` Val dương, lệch `POS_07/08/17/18`, `10%` VN cross-review `NOT_VERIFIED`, rò rỉ cảnh `SCENE_0cb59466783f80a1`.
   - **MT2 (`PARTIAL`):** Đạt `yolov8n` 3 seed (`0.7651 ± 0.0026`) & `yolo11n` 2 seed (`0.7629 ± 0.0004`) > `0.75`; **chưa đạt** thiếu `yolo11n_seed42`, thiếu ≥2 kiến trúc (`YOLOv8s`/`YOLO11s`/`RT-DETR`), thiếu raw B1/B2 & per-class FIRE/SMOKE.
   - **MT3 (`BLOCKED`):** Đã cài code `TemporalVerifier` + `ByteTrackAdapter` + `event_eval.py`; **chưa đạt** `phase_3_eligible=false`, `FAR=UNDEFINED`, OP `PROVISIONAL`, Ablation `NOT_RUN`.
   - **MT4 (`FAIL`):** Đã chạy GPU pilot 1 seed (`seed=42`) đủ 3 chiến lược; **không đạt ngưỡng** ở cả 3 chiến lược (tốt nhất Replay 20% chỉ `+1.58 pp < +5 pp` VN & quên `-3.05 pp > 2 pp` D-Fire), thiếu 3 seed & Independent Test.
   - **MT5 (`PARTIAL`):** Đạt synthetic MediaMTX RTSP 4-cam GPU/ONNX CPU, Docker CPU staging (`9.73–10.04 FPS`), 2h soak (`21.04 FPS`, SQLite `ok`) & V2.3 (`fbd11dbe`); **chưa đạt** RTSP vật lý (`NOT_VERIFIED`), Telegram ảnh ≤5 s (`BLOCKED`), TensorRT (`BLOCKED`), local AVI `640` RTX 4050 (`12.70–12.78 FPS < 15`), V2.3 chưa merge `main`.
4. **Gate hiện tại `PASS` hay `BLOCKED`?**  
   **`BLOCKED`** (và `origin/main` còn 2 lỗ hổng fail-open P0 trong `scripts/validate_week6_gate.py`).
5. **Có đủ điều kiện chạy Phase 3 không?**  
   **KHÔNG (`phase_3_eligible = false`).**
6. **Có bao nhiêu blocker cần người dùng xử lý?**  
   **6 nhóm blocker bắt buộc con người** (Mục 14: mapping `POS_07/08/17/18`, đồng thuận ≥20 dương/`5/5` Val, duyệt ≥5.0 h âm sạch, cross-review 10% VN + rò rỉ cảnh, xác minh ≥50 lỗi Error Analysis, phê duyệt PR/RTSP thật/Telegram điện thoại).
7. **Có bao nhiêu blocker kỹ thuật có thể xử lý sau khi cấp quyền?**  
   **7 nhóm blocker kỹ thuật** (Mục 15: merge Gate fail-closed & CI, train bổ sung MT2 + raw B1/B2, cài TensorRT & commit parity Export, sửa 14 ca trôi PTS Error Analysis, merge V2.3 + MT5 clean SHA + full regression, chạy MT3/Ablation sau Gate, chạy MT4 3 seed trên VN sạch).
8. **Việc nào là Critical Path?**  
   **Merge Gate fail-closed (`P0-Tech-1`) → Human review MT1 (`P0-Human`) → Mở `phase_3_eligible=true` → Chạy MT3/Ablation trên Val & Khóa OP `OFFICIAL` → Independent Test & MT4 3 seed → Báo cáo nghiệm thu.**
9. **Cần bằng chứng nào để nghiệm thu?**  
   `validation_gate_result.json` (`phase_3_eligible=true`) chạy bởi Gate fail-closed trên clean `main`; raw `results.csv` + `best.pt` SHA + per-class FIRE/SMOKE cho ≥4 detector × 3 seed + raw B1/B2; `week6_ablation_results.csv` & `operating_point_official.json` khóa trước Test; raw receipts MT4 3 seed; `export_manifest.json` + parity ONNX/OpenVINO/TensorRT; `error_cases_catalog_verified.csv` ≥50 ca human-verified; `MT5_CLEAN_BENCHMARK.json` + `TELEGRAM_RECEIPT.json` (`≤5 s`, `reviewer_confirmation=true`); và full pytest log `0 failed` (exit `0`) trên clean HEAD cuối.
10. **Có được phép ghi Tuần 6 là `COMPLETE` không?**  
    **KHÔNG.** Trạng thái hợp lệ duy nhất hiện tại là **`BLOCKED`**.
