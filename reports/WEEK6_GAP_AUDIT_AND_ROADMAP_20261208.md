# ANTI AGENT — FIREWATCH WEEK 6 COMPLETION: FULL GAP AUDIT & EXECUTION ROADMAP (READ-ONLY)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Thời điểm xác minh live:** `2026-12-08T00:12+07:00`
- **Chế độ kiểm toán:** `STRICT READ-ONLY` — Chỉ đọc commit đã tồn tại trên GitHub/Git cục bộ. Không chỉnh sửa mã nguồn/dữ liệu nghiên cứu, không nâng trạng thái `BLOCKED`/`HOLD`/`PENDING`/`FAIL` thành `PASS`, không dùng file local chưa commit (`NOT_FOUND_IN_COMMIT`) làm bằng chứng nghiệm thu.

---

## A. Executive Summary

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Remote `origin/main` HEAD (live `git ls-remote`):** `3f9ee7d8858c18059e56915224c8f3715382bdb3` (`2026-12-07T16:54:58+07:00`, `Merge pull request #7 from vietmaiquoc2k5-max/week8/docker-acceptance-20261207`).
- **Phát hiện live mới nhất lúc `00:12+07:00`:** Nhánh remote `optimization/firewatch-v2` vừa có commit mới `5bebec60323445f3970b367fc8889eb4d314c1d0` (mới hơn bản local-tracking `fbd11dbe...`; do chế độ `STRICT READ-ONLY` không chạy `git fetch`, nội dung diff `fbd11dbe..5bebec60` được ghi rõ **`NOT_VERIFIED`**).
- **Tổng trạng thái Tuần 6:** **`BLOCKED`** (**KHÔNG được phép nghiệm thu**).
- **Scientific Gate:** **`BLOCKED`** (`phase_3_eligible = false`, `operating_point = PROVISIONAL`, `official_far = null`, `FAR = UNDEFINED`).
- **Kiểm tra đường dẫn Mục 12 trên `origin/main` (`3f9ee7d8`):**
  - `deliverables/week8/FINAL_RELEASE_GATE.json` → **`NOT_FOUND_IN_COMMIT`** (đường dẫn thực tế đã commit là `deliverables/week8/validation/FINAL_RELEASE_GATE.json`, `3.073` bytes).
  - `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.json` & `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json` → **`NOT_FOUND_IN_COMMIT`** (chỉ tồn tại cục bộ ngoài commit, KHÔNG dùng làm bằng chứng commit).
  - Các file **CÓ trong commit `3f9ee7d8`**: `FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md`, `FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md`, `configs/experiments/week6_protocol.yaml`, `deliverables/week8/validation/ARTIFACT_RECOVERY_REPORT.md`, `deliverables/week8/EVIDENCE_REGISTRY.json`, `deliverables/week8/RELEASE_BLOCKERS.md`, `deliverables/week8/WEEK8_COMPLETION_REPORT.md`, `backend_export_manifest.json`, `backend_parity_report.json`.

---

## B. Git Provenance (Section 4 Table — Live `git ls-remote --heads origin`, exit `0`)

| Branch | HEAD | Ahead (vs `origin/main`) | Behind (vs `origin/main`) | Merge base | Nội dung liên quan | Trạng thái |
|---|---|---:|---:|---|---|---|
| `origin/main` | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `0` | `0` | `3f9ee7d8858c` | Pipeline cốt lõi, `50` file MT2, recovered MT4 CPU & MT5 RTSP/Docker receipts, `FINAL_RELEASE_GATE.json`, `TELEGRAM_RECEIPT.json` (`BLOCKED`), `backend_export_manifest.json` (`BLOCKED`), Gate cũ `921` dòng (còn 2 lỗi fail-open P0) | `VERIFIED` (nhánh chính) |
| `origin/sync/fix4-all-files-20261207` *(local `HEAD`)* | `0e7d53e4f99f5019a24c56219c45d1c7e9bca68f` | `7` | `0` | `3f9ee7d8858c` | `e44d85e4`: `scripts/validate_week6_gate.py` bản cứng fail-closed `1.850` dòng (`blob fbb40d34`), bộ test P0 fail-closed, 6 báo cáo audit (`bf51f2c6`..`0e7d53e4`); có 1 file rác `-remote --heads origin` | Chưa merge vào `main` |
| `origin/optimization/firewatch-v2` *(remote live)* | `5bebec60323445f3970b367fc8889eb4d314c1d0` *(local tracking: `fbd11dbe`)* | `≥11` (`NOT_VERIFIED` phần `fbd11dbe..5bebec60`) | `0` *(tại `fbd11dbe`)* | `3f9ee7d8858c` *(tại `fbd11dbe`)* | Tối ưu V2/V2.1/V2.2/V2.3 (CUDA micro-batch, `FramePacket`, ONNX CPU, benchmark RTSP 1/4/9 cam `640`, broad pytest `840/845`) + commit mới `5bebec60` chưa fetch cục bộ | Chưa merge vào `main` (`fbd11dbe..5bebec60` = `NOT_VERIFIED`) |
| `origin/audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `1` | `9` | `a829ced69072` | 13 file gói blind review M0 & Gate blockers (`WEEK6_HUMAN_REVIEW_EXECUTION_PACK.md`, v.v.) | Diverged, chưa merge `main` |
| `origin/publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `0` | `42` | `7d6cb0ac3800` | Tiền thân RC đã ghép vào `main` qua `a00f0eae` | Đã tích hợp tổ tiên |
| `origin/release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | `0` | `66` | `dd46fc22fbbc` | Guard ablation lịch sử | Đã tích hợp tổ tiên |
| `fix-4` *(chỉ có Local)* | `ac2ad282caa8b79a755cd6994070ce93821b2e95` | `9` | `67` | `0275afeb5456` | Nhánh local cũ; bị chặn push GitHub (`GH001`) vì `49e62b2e` chứa 6 video `154–190 MB` | Diverged, `NOT ON REMOTE` |

---

## C. MT1–MT5 Matrix & Kiểm toán chuyên sâu

### C.1. Ma trận MT1–MT5 (Section 17.C)

| MT | Tiêu chí | Bằng chứng đã commit (`origin/main` `3f9ee7d8`) | Thiếu gì | Severity | Status | Next action |
|---|---|---|---|---|---|---|
| **MT1** | D-Fire gốc; ≥20 video dương; ≥5h âm nhiễu; ≥1.000 frame VN; ≥10% cross-review; split theo video; SHA & near-dup; Gate hợp lệ | `events.jsonl`, `video_dataset_list.csv`, `negative_videos_manifest.json`, `split_manifest.csv`, `scientific_provenance_summary.json`, `FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md`, `73034262:vn_pos_*` | Chỉ `8/24` video dương `cross_verified` (`0/5` Val); **`0.0 h / 5.0 h`** âm verified (`79/79 PENDING`, `3.446 h` nhiễm train, `VN_NEG_10`/`48` truncated); `POS_07` lệch `+6.400 s` & `POS_08` lệch `~15.094 s` (MP4 vs AVI); `10%` VN cross-review `NOT_VERIFIED`; trùng `VN_POS_50=51` & rò rỉ cụm `SCENE_0cb59466783f80a1`; `main` còn 2 lỗi fail-open Gate | **P0** | `BLOCKED` | Con người khóa mapping `.avi`, duyệt 2 người ≥20 dương (`5/5` Val), duyệt ≥5.0 h âm sạch, cross-review ≥10% VN + merge Gate fail-closed |
| **MT2** | ≥4 kiến trúc detector (YOLOv8, YOLO11, RT-DETR + thứ 4) + B1 + B2; D-Fire `mAP50 ≥ 0.75`; 3 seed `mean ± SD`; per-class; FPS | `runs/detect/runs/benchmarks/*` (`50` files: `yolov8n` 3 seed, `yolo11n` 2 seed); `docs/baseline_b1_report.md`, `baseline_b2_report.md` | Thiếu `yolo11n_seed42`, thiếu ≥2 kiến trúc (`YOLOv8s`/`YOLO11s`/`RT-DETR`), thiếu raw per-class `FIRE`/`SMOKE` & FPS; B1/B2 thiếu checkpoint SHA & raw logs (`NOT_VERIFIED`; B2 chỉ classification 200 ảnh) | **P1** | `PARTIAL` | Cấp quyền GPU train `yolo11n_seed42` + ≥2 kiến trúc × 3 seed + chạy B1/B2 xuất raw JSON/logs |
| **MT3** | FAR `-≥50%`, Event Recall `-≤5 pp`, Mean Delay `≤10 s`; OP chọn trên Val, khóa trước Test | `deliverables/week8/validation/FINAL_RELEASE_GATE.json`, `scientific_provenance_summary.json`, `configs/experiments/week6_protocol.yaml` | `phase_3_eligible=false`, `exposure=0.0 h` ⇒ **`FAR = UNDEFINED`** (không phải `0`); OP `0.35 / 3/8 / 0.02 / 5s / 2s` vẫn `PROVISIONAL`/`UNLOCKED`, `official_far = null`; chưa chạy ablation/đánh giá Val đã xác minh | **P0** | `BLOCKED` | Mở Scientific Gate (MT1) → chạy ablation Val → khóa OP `OFFICIAL` + config hash → đánh giá Test |
| **MT4** | 3 chiến lược (Full / Freeze / Freeze+Replay 20% D-Fire); VN `+≥5 pp`; D-Fire giảm `≤2 pp`; cùng M0; nhiều seed; Independent Test | `deliverables/week8/EVIDENCE_REGISTRY.json` (`L105–127`), `deliverables/week8/validation/recovered/mt4/*` (`comparison.json` bản đầy đủ `NOT_FOUND_IN_COMMIT`) | Pilot GPU `seed=42` **cả 3 chiến lược FAIL ngưỡng**: Full `-0.12/-4.02 pp`, Freeze `-0.54/-2.60 pp`, Replay 20% **`+1.58 pp < +5 pp`** VN & quên **`-3.05 pp > 2 pp`** D-Fire; CPU run chưa có Strategy C & `git_sha`; thiếu 3 seed & Independent Test (`0` ảnh test); checkpoint `strategy_c_best.pt` chưa commit | **P1** | `FAIL` | Sau khi làm sạch VN split, tinh chỉnh & chạy đủ 3 chiến lược × 3 seed + Independent Test, commit raw receipts (giữ nguyên kết quả pilot FAIL lịch sử) |
| **MT5** | ≥4 camera RTSP; GPU `≥15 FPS/luồng`; CPU `≥5 FPS` sau ONNX/OV; ảnh điện thoại `≤5 s`; Dashboard; SQLite; Docker; soak `≥2h` | `CLOSURE_BENCHMARK_RESULTS.csv`, `soak_7200.json`, `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`, `DOCKER_ONNX_STAGING_RECEIPT.json`, `TELEGRAM_RECEIPT.json` (`BLOCKED`); `fbd11dbe:V2_3` (ngoài `main`) | Synthetic RTSP `main` (`416`, dirty diff `29ec79eb`): GPU `20.74–20.97`, ONNX CPU `10.66–10.72`, soak 2h `21.04 FPS` (SQLite `ok`); Docker staging `9.73–10.04`; **NHƯNG** camera **RTSP vật lý `NOT_VERIFIED`**, **Telegram live receipt `BLOCKED`** (mọi timestamp=`null`), ONNX 416 nằm ngoài repo (`FIREWATCH_PRIVATE_ARCHIVE`), V2.3 chưa merge `main` | **P1** | `PARTIAL` | Merge V2.3, đo clean SHA (`640`), đo RTSP vật lý (tách bảng synthetic) & thu `TELEGRAM_RECEIPT.json` xác nhận ảnh trên điện thoại `≤5 s` |

### C.2. Điều tra chuyên sâu `POS_07` và `POS_08` (Section 6 — Committed `3f9ee7d8:FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md`)

- **Phiên bản Gate đang dùng:** Worksheet `runs/audits/week6/validation_gt_review_worksheet.csv` ghim **4 tệp MP4** nằm dưới `datasets/negative_videos/` (chứ KHÔNG phải 4 tệp `.avi` gốc trong `data/video_dataset_list.csv`), và **KHÔNG có bất kỳ offset / frame mapping / timeline mapping nào được phê duyệt**:
  - **`POS_07`:** MP4 ghim `VN_POS_07.mp4` (`SHA 60d119f204a1da65...`, `73.880 s` video / `73.956 s` container, `25 FPS`, `1.847` f, last PTS `73.840 s` + edit list `0.040 s`) vs AVI gốc `posVideo5.874.avi` (`80.28 s`, `29.97 FPS`, `2.406` f) vs GT `80.28 s` → **vượt biên `+6.400 s` (`INVALID_TIMESTAMP` trên tệp ghim)**.
  - **`POS_08`:** MP4 ghim `VN_POS_08.mp4` (`SHA ecdccc494555a09a...`, `10.706089 s` video / `10.736800 s` container, `30/29.983 FPS`, `321` f, last PTS `10.672778 s`, no edit list) vs AVI gốc `posVideo6.875.avi` (`25.80 s`, `10.0 FPS`, `258` f) vs 2 GT `25.8 s` → **vượt biên `~15.094 s` (`INVALID_TIMESTAMP`)**.
  - **`POS_17` / `POS_18`:** MP4 ghim `VN_POS_17.mp4` (`12b05572...`, `1500.440 s`) & `VN_POS_18.mp4` (`beb07e78...`, `4425.000 s`) hoàn toàn khác thời lượng AVI gốc (`20.10 s` & `70.10 s`), đều **`PENDING_HUMAN_CONFIRMATION`** (`0/5` đồng thuận).
- **FFmpeg audit:** CLI `-copyts -xerror -map 0:v:0 -vf showinfo=checksum=0 -fps_mode passthrough -f null -` thoát `0` trên 4 MP4; `ffprobe` vắng mặt.

### C.3. Bảng MT2 chi tiết (Section 7 — 12 cột, chỉ tính bằng chứng đã commit `3f9ee7d8`)

| Model | Architecture | Dataset | Seed | Checkpoint SHA | mAP50 | mAP50-95 | Precision | Recall | FPS | Evidence (`3f9ee7d8`) | Status |
|---|---|---|---|---|---:|---:|---:|---:|---|---|---|
| `yolov8n_seed42` | YOLOv8n | D-Fire | `42` | `f3631798de1cbc57...` | `0.76363` | `0.42947` | `0.76440` | `0.69134` | `29.01±1.53` (CUDA model-only) | `runs/detect/runs/benchmarks/yolov8n_seed42/{results.csv,weights/best.pt}` | `PARTIAL` *(thiếu per-class raw CSV)* |
| `yolov8n_seed123` | YOLOv8n | D-Fire | `123` | `620061ff1be61e55...` | `0.76817` | `0.44176` | `0.77462` | `0.70054` | `NOT_VERIFIED` | `runs/detect/runs/benchmarks/yolov8n_seed123/{results.csv,weights/best.pt}` | `PARTIAL` |
| `yolov8n_seed456` | YOLOv8n | D-Fire | `456` | `4b01af752a09f964...` | `0.76362` | `0.43947` | `0.76654` | `0.69436` | `NOT_VERIFIED` | `runs/detect/runs/benchmarks/yolov8n_seed456/{results.csv,weights/best.pt}` | `PARTIAL` |
| `yolo11n_seed42` | YOLO11n | D-Fire | `42` | `NOT_FOUND_IN_COMMIT` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_VERIFIED` | Thiếu (`benchmark_train_summary.json` chỉ `dry_run_success`) | `NOT_RUN` |
| `yolo11n_seed123` | YOLO11n | D-Fire | `123` | `f3381f9b42a550f5...` | `0.76256` | `0.43971` | `0.77298` | `0.68483` | `NOT_VERIFIED` | `runs/detect/runs/benchmarks/yolo11n_seed123/{results.csv,weights/best.pt}` | `PARTIAL` |
| `yolo11n_seed456` | YOLO11n | D-Fire | `456` | `0b96d6fc7aaad682...` | `0.76314` | `0.43995` | `0.75285` | `0.69881` | `NOT_VERIFIED` | `runs/detect/runs/benchmarks/yolo11n_seed456/{results.csv,weights/best.pt}` | `PARTIAL` |
| `YOLOv8s` / `YOLO11s` / `RT-DETR` | ≥2 kiến trúc thiếu | D-Fire | `42,123,456` | `NOT_FOUND_IN_COMMIT` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_VERIFIED` | Không có checkpoint/log | `NOT_RUN` |
| `Baseline B1` | Color+Motion | D-Fire | N/A | N/A | `NOT_VERIFIED` | `NOT_VERIFIED` | `NOT_VERIFIED` | `NOT_VERIFIED` | `NOT_VERIFIED` | Chỉ có Markdown `docs/baseline_b1_report.md` | `NOT_VERIFIED` |
| `Baseline B2` | MobileNetV3 (Cls) | D-Fire (200) | `NOT_VERIFIED` | `NOT_FOUND_IN_COMMIT` | N/A (Cls) | N/A | `NOT_VERIFIED` | `NOT_VERIFIED` | `NOT_VERIFIED` | Chỉ có Markdown `docs/baseline_b2_report.md` | `NOT_VERIFIED` |

---

## D. Week 6 Engineering Matrix (Section 17.D — Chỉ tính bằng chứng đã commit)

| Task | Commit evidence (`3f9ee7d8`) | Verified | Missing | Status |
|---|---|---|---|---|
| **Ablation** | `EVIDENCE_REGISTRY.json` (`L130`), `FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md` (`L39`), `scripts/run_week6_ablation.py` | Guard chặn Phase 3 & `9` dry-run không tạo số giả | Toàn bộ thực nghiệm thật `imgsz`, `conf`, `K/N`, `Day/Night`, `feature` trên Val đã khóa Gate | `NOT_RUN` |
| **Export & Parity** | `backend_export_manifest.json`, `backend_parity_report.json` (`2026-11-20`), `ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json` | Chỉ `pytorch_deterministic_self_parity` (`max_abs_diff=0.0`); **trên commit `3f9ee7d8`, cả `onnx`, `openvino`, `tensorrt` đều `BLOCKED_DEPENDENCY_UNAVAILABLE` / `SKIPPED_BACKEND_UNAVAILABLE`** (`week6_windows_closure` là `NOT_FOUND_IN_COMMIT`) | Commit parity report ONNX & OpenVINO lên `main`; xuất & parity TensorRT FP16; cross-machine verify ONNX 416 | `BLOCKED` *(BLOCKED_ENVIRONMENT trên commit `main`)* |
| **Error analysis** | `EVIDENCE_REGISTRY.json` (`L136–139`), `FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md` (`L51`), `e1a48f2a` | `60` ứng viên được trích xuất từ M0 (`f3631798...`), `60` ảnh tồn tại | **`0 / 50` human-verified**, `14/60` trôi mốc thời gian `ffmpeg -ss`, chỉ `1/60` thuộc Val | `BLOCKED` |
| **Regression** | `FINAL_RC_REGRESSION_RECEIPT.json`, `RC_FULL_REGRESSION_RESULTS.json`, `RC_BUG_FIX_REPORT.md`, `.github/workflows/ci.yml` | Broad pytest `816 passed, 0 failed, 5 skipped, 4 deselected` (exit `0`) tại `1805836e`; 3 lỗi lịch sử (`576/589`) đã truy nguyên (RTSP overwrite, timeout `.venv`, Windows sandbox named pipe) | CI chỉ chạy 7 file pytest; bộ test fail-closed P0 Tuần 6 (`sync`) & V2.3 (`optimization`) chưa merge & chạy full regression trên 1 clean `main` | `PARTIAL` |
| **Reproducibility** | `FINAL_RELEASE_GATE.json`, `CLOSURE_INTEGRATION_RECEIPT.json`, `RELEASE_BLOCKERS.md`, `WEEK8_COMPLETION_REPORT.md` | SHA-256 cho nhiều receipt & `244` hash lịch sử | 5 nhánh phân mảnh; `deliverables/week8/FINAL_RELEASE_GATE.json` `NOT_FOUND_IN_COMMIT`; mâu thuẫn `CLOSURE_INTEGRATION_RECEIPT.json` vs `FINAL_RELEASE_GATE.json`; benchmark `main` dirty diff; ONNX 416 ngoài repo | `PARTIAL` |

---

## E. Human Action List (`HUMAN_REQUIRED` — Tuyệt đối không giao Agent)

1. Xác nhận nguồn `.avi` gốc & timeline cho `POS_07` (`+6.400 s`), `POS_08` (`~15.094 s`), `POS_17`, `POS_18`.
2. Hai người đánh giá độc lập chấm mù & ký đồng thuận **≥ 20 video dương** (bắt buộc đủ **5/5 Val**).
3. Duyệt Cohort 12 (giải quyết HOLD 44/45, loại `VN_NEG_10`/`48` cụt & `3.446 h` nhiễm train) và duyệt bổ sung đủ **≥ 5.0 giờ (`≥ 18.000 s`) âm tính sạch**.
4. Kiểm tra chéo độc lập **≥ 10% khung hình VN** (`≥ 312` ảnh có Reviewer ID) + xử lý trùng byte `VN_POS_50=51` & cụm cảnh `SCENE_0cb59466783f80a1`.
5. Duyệt & ký xác minh **≥ 50 lỗi** Error Analysis.
6. Phê duyệt quyền ghi / PR hợp nhất lên `main`; cung cấp camera **RTSP vật lý** (hoặc xác nhận giới hạn phạm vi với GVHD) và đo thời gian nhận ảnh **Telegram thực tế trên điện thoại (`≤ 5 s`)**.

---

## F. Agent Action List (`AGENT_READ_ONLY` — An toàn trong chế độ chỉ đọc hiện tại)

- Kiểm toán đối chiếu schema & SHA-256 mọi manifest, receipt, diff giữa các nhánh (`main`, `sync`, `audit`, `optimization`).
- Rà soát code fail-closed của `scripts/validate_week6_gate.py`, `scripts/run_week6_ablation.py`, `src/telegram_alerts.py`, `src/camera_manager.py`, `src/database.py`.
- Soạn sẵn checklist review, biểu mẫu adjudication, lệnh thực thi & tiêu chí rollback dưới dạng nội dung báo cáo.

---

## G. Permission Required (Protocol 6 bước — Section 3 — DỪNG CHỜ NGÀI CẤP QUYỀN)

| # | Phân loại | Công việc & Lý do cần quyền ghi | File / Artifact bị ảnh hưởng | Lệnh dự kiến | Rủi ro & Phương pháp Rollback |
|---|---|---|---|---|---|
| 1 | `REQUIRES_WRITE_PERMISSION` | **Hợp nhất bản vá Gate fail-closed + test P0 + CI full pytest** (cần ghi nhánh/commit để vá 2 lỗi fail-open P0 trên `main`) | `scripts/validate_week6_gate.py`, `tests/test_week6_gate_fail_closed.py`, `tests/test_sec_f1_*`, `.github/workflows/ci.yml` | `git checkout -b integration/week6-gate-hardening origin/main` + `git checkout origin/sync/fix4-all-files-20261207 -- ...` | Rủi ro xung đột test cũ; **Rollback:** đóng/xóa nhánh `integration/week6-gate-hardening`, `main` tại `3f9ee7d8` giữ nguyên 100%. |
| 2 | `REQUIRES_WRITE_PERMISSION` + `REQUIRES_EXTERNAL_RESOURCE` (GPU) | **Hoàn tất MT2** (train `yolo11n_seed42` + ≥2 kiến trúc × 3 seed + raw B1/B2 — cần ghi checkpoint/logs mới) | `runs/detect/runs/benchmarks/<model>_seed*`, `runs/benchmarks/mt2_*` | `python scripts/train_benchmarks.py --models yolo11n --seeds 42 ...`; `--models yolov8s yolo11s rtdetr-l --seeds 42 123 456` | Rủi ro đầy đĩa / ghi đè run cũ; **Rollback:** ghi vào `--output-dir` theo `run_id` mới, tuyệt đối không ghi đè 5 run đã commit. |
| 3 | `REQUIRES_WRITE_PERMISSION` + `REQUIRES_EXTERNAL_RESOURCE` (TensorRT/GPU) | **Export & Parity đa backend + commit vào `main`** (cần cài `tensorrt`/`onnxruntime-gpu` và tạo manifest/parity receipts mới) | `runs/benchmarks/week6_export_benchmarks/*`, `backend_export_manifest.json`, `backend_parity_report.json` | `python scripts/export_and_benchmark_models.py --output-dir ... --imgsz 640` | Rủi ro xung đột dependency venv; **Rollback:** chạy trong `.venv-export` tách biệt, `git checkout --` nếu cần hoàn tác manifest. |
| 4 | `REQUIRES_WRITE_PERMISSION` | **Sửa `14/60` ảnh trôi PTS Error Analysis** (cần ghi bộ frame trích xuất chính xác theo PTS cho người duyệt) | `runs/week6_m0_error_catalog_fixed/*`, `data/error_cases_catalog_verified.csv` | `python scripts/build_week6_failure_catalog.py --output-csv data/error_cases_catalog_verified.csv ...` | Rủi ro ghi đè catalog cũ; **Rollback:** xuất sang thư mục `run_id` mới, giữ nguyên catalog cũ. |
| 5 | `REQUIRES_WRITE_PERMISSION` + `REQUIRES_EXTERNAL_RESOURCE` (RTSP thật + Telegram) | **Hợp nhất V2.3 (`5bebec60`), đo MT5 clean SHA + RTSP thật + Telegram + Full Regression** | `src/*` (từ V2.3), `deliverables/week8/validation/{TELEGRAM_RECEIPT,MT5_CLEAN_BENCHMARK,REGRESSION_CLEAN_MAIN}.json` | `git fetch origin`, merge V2.3 trên nhánh PR riêng + `pytest -ra -m "not hardware and not external_service and not stability"` + `collect_telegram_receipt.py` | Rủi ro regression khi merge V2.3; **Rollback:** hủy nhánh PR, không chạm `main` cho tới khi full pytest `0 failed`. |
| 6 | `BLOCKED_BY_GATE` + `REQUIRES_WRITE_PERMISSION` | **Chạy MT3 & Week 6 Ablation (Val) → Khóa OP → Test, và MT4 3 seed** (chỉ được phép sau khi con người mở `phase_3_eligible=true`) | `runs/benchmarks/week6_ablation/*`, `operating_point_official.json`, `runs/domain_adaptation_v2/*` | `python scripts/run_week6_ablation.py --split val ...`; `python src/domain_adaptation/train_da.py ...` | Rủi ro rò rỉ Test nếu chạy khi Gate chưa PASS; **Rollback:** chỉ ghi theo `run_id` mới, giữ nguyên toàn bộ kết quả lịch sử (kể cả pilot MT4 FAIL). |

*Trạng thái toàn bộ 6 hạng mục trên: **DỪNG và chờ ngài cấp quyền rõ ràng.***

---

## H. Critical Path

1. **P0-A (`REQUIRES_WRITE_PERMISSION`):** Hợp nhất bản cứng `validate_week6_gate.py` (`1.850` dòng) + test P0 vào nhánh sạch từ `3f9ee7d8`.
2. **P0-B (`HUMAN_REQUIRED` — Nút cổ chai lớn nhất):** Sửa mapping `POS_07/08/17/18` → chấm mù 2 người ≥20 dương (`5/5` Val) → duyệt ≥5.0 h âm sạch → cross-review ≥10% VN & sạch rò rỉ cảnh → chạy Gate đạt `phase_3_eligible = true`.
3. **P1 (Song song không chờ Gate):** MT2 (`yolo11n_seed42` + ≥2 kiến trúc × 3 seed + raw B1/B2) + Export/Parity (ONNX/OpenVINO/TensorRT commit vào `main`) + Sửa 14 PTS & Human verify ≥50 lỗi + Merge V2.3 & MT5 (RTSP thật + Telegram điện thoại `≤5 s` + Full Regression).
4. **P2 (Chỉ mở sau P0-B `phase_3_eligible=true`):** MT3 & Week 6 Ablation trên Val → Khóa OP `OFFICIAL` → Independent Test + MT4 3 chiến lược × 3 seed trên VN sạch → Báo cáo nghiệm thu cuối trên 1 clean SHA.

---

## I. Acceptance Checklist

- **MT1 (Dataset, GT, Cross-review, Exposure ≥5h):** `BLOCKED`
- **Scientific Gate (`phase_3_eligible`):** `BLOCKED`
- **MT2 (≥4 Detector × 3 seed + B1/B2 + mAP50 ≥ 0.75):** `PARTIAL`
- **MT3 (FAR `-≥50%`, Recall `-≤5 pp`, Delay `≤10 s`, OP Lock):** `BLOCKED`
- **MT4 (3 chiến lược, VN `+≥5 pp`, D-Fire `-≤2 pp`, 3 seed + Test):** `FAIL`
- **MT5 (≥4 RTSP, GPU ≥15, CPU ≥5, Telegram ảnh ≤5 s, Docker, Soak ≥2h):** `PARTIAL`
- **Ablation (Val đã xác minh):** `NOT_RUN`
- **Export & Parity (ONNX / OpenVINO / TensorRT — trên commit `main`):** `BLOCKED`
- **Error analysis (≥50 lỗi human-verified):** `BLOCKED`
- **Regression (Full suite trên clean `main`):** `PARTIAL`
- **Reproducibility (Provenance đầy đủ & thống nhất):** `PARTIAL`

---

## J. Final Verdict & 7 Câu Trả Lời Trọng Tâm (Section 18)

### Final Verdict: **`BLOCKED`**

1. **Tuần 6 còn thiếu những gì?**  
   Thiếu human verification MT1 (`0/5` Val dương, `16` dương pending, `0.0 h / 5.0 h` âm verified, `10%` cross-review VN `NOT_VERIFIED`, lệch `POS_07/08/17/18`, rò rỉ cảnh); thiếu ≥2 kiến trúc MT2 + `yolo11n_seed42` + raw B1/B2; chưa chạy MT3 & Ablation; MT4 `FAIL` ngưỡng & thiếu 3 seed/Test; thiếu commit Export/Parity (ONNX/OpenVINO/TensorRT đang `BLOCKED` trên `3f9ee7d8`); thiếu `50/50` lỗi Error Analysis được xác minh; thiếu RTSP vật lý & Telegram ảnh điện thoại (`BLOCKED`); chưa hợp nhất bản cứng Gate + V2.3 + full regression trên 1 clean `main`.
2. **Thiếu do code, dữ liệu, GT, môi trường hay con người?**  
   - **Con người & GT (Nguyên nhân P0 lớn nhất):** `0/5` Val dương, `0.0 h` âm verified, `0/50` lỗi verified, `10%` cross-review VN, xác nhận mapping `POS_07/08/17/18`, xác nhận RTSP thật & Telegram điện thoại.
   - **Dữ liệu:** `3.446 h` video âm nhiễm train, `2` file cụt stream (`VN_NEG_10`/`48`), Cohort 12 chỉ có `1.4023 h` (thiếu `~3.60 h` nguồn âm sạch), trùng byte `VN_POS_50=51` & cụm `SCENE_0cb59466783f80a1`.
   - **Môi trường / Tài nguyên:** Thiếu TensorRT/`trtexec`/`nvcc`/`onnxruntime-gpu`/`ffprobe` và cần GPU train bổ sung MT2 + MT4 3 seed.
   - **Code / Quản trị Git:** `origin/main` còn 2 lỗ hổng fail-open P0 trong `validate_week6_gate.py`, CI chỉ chạy 7 file pytest, 5 nhánh phân mảnh & 2 receipt mâu thuẫn (`CLOSURE_INTEGRATION_RECEIPT.json` vs `FINAL_RELEASE_GATE.json`).
3. **Việc nào có thể giải quyết bằng agent?**  
   *Trong read-only:* kiểm toán, đối chiếu hash/diff, chuẩn bị lệnh/checklist. *Sau khi cấp quyền ghi & GPU/TensorRT:* hợp nhất Gate fail-closed + V2.3 + CI full pytest, train bổ sung MT2 + chạy B1/B2, export/parity ONNX/OpenVINO/TensorRT, sửa `14/60` lỗi trôi PTS, chạy MT3/Ablation (**sau khi người mở Gate**), chạy MT4 3 seed, chạy benchmark MT5 clean SHA & full regression.
4. **Việc nào bắt buộc ngài (và người gán nhãn) phải thực hiện?**  
   Khóa mapping `.avi` `POS_07/08/17/18`, duyệt đồng thuận 2 người ≥20 dương (`5/5` Val), duyệt ≥5.0 h âm sạch, cross-review ≥10% ảnh VN + xử lý trùng/rò rỉ cảnh, xác minh ≥50 lỗi Error Analysis, phê duyệt quyền ghi/PR lên `main`, cung cấp RTSP vật lý (hoặc chốt giới hạn với GVHD) và đo xác nhận ảnh Telegram trên điện thoại (`≤5 s`).
5. **Cần bằng chứng nào để nghiệm thu?**  
   Tất cả phải **được commit** (không dùng file local untracked) trên 1 clean `main` SHA: `validation_gate_result.json` (`phase_3_eligible=true` từ Gate `1.850` dòng), raw `results.csv` + `best.pt` SHA + per-class/FPS cho ≥4 detector × 3 seed + raw B1/B2, `week6_ablation_results.csv` + `operating_point_official.json` khóa trước Test, raw receipts MT4 3 seed + Test, `backend_export_manifest.json` + `backend_parity_report.json` (ONNX/OpenVINO/TensorRT PASS không fallback), `error_cases_catalog_verified.csv` (≥50 `VERIFIED`), `MT5_CLEAN_BENCHMARK.json` + `TELEGRAM_RECEIPT.json` (`acceptance_status=PASS`, `≤5 s`), và full pytest log `0 failed` (exit `0`).
6. **Critical Path ngắn nhất để hoàn thành Tuần 6 là gì?**  
   **Merge Gate fail-closed (`P0-A`) + Human review MT1 (`P0-B`: `POS_07/08`, `5/5` Val dương, `≥5.0 h` âm sạch, `10%` VN) → `phase_3_eligible=true` → Chạy MT3/Ablation trên Val & Khóa OP `OFFICIAL` → Independent Test & MT4 3 seed** (song song hoàn tất MT2, Export TensorRT/ONNX/OV, ≥50 lỗi verified, Merge V2.3 + RTSP/Telegram + Full Regression).
7. **Điều kiện nào cho phép chuyển sang trạng thái `COMPLETE`?**  
   Khi và chỉ khi **10/10 tiêu chí** ở Mục 14 (MT1, MT2, MT3, MT4, MT5, Ablation, Export, Error analysis, Regression, Reproducibility) đều có raw artifact đã commit & truy xuất SHA-256 trên 1 clean `main` HEAD, `phase_3_eligible = true` dưới Gate fail-closed, không còn mục nào `BLOCKED`/`NOT_RUN`/`NOT_VERIFIED`, và mọi con số trong báo cáo khớp 100% với bằng chứng gốc.
