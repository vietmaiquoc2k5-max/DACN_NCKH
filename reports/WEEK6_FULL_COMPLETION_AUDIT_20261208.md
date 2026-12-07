# ANTI AGENT — KIỂM TOÁN & KẾ HOẠCH HOÀN THIỆN TOÀN BỘ TUẦN 6 FIREWATCH (READ-ONLY)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Thời điểm xác minh live:** `2026-12-08T00:01+07:00`
- **Ràng buộc tuyệt đối:** `READ-ONLY` — Chỉ đọc commit, branch, tree, blob, diff, manifests, receipts và logs. Không chỉnh sửa mã nguồn/dữ liệu nghiên cứu, không nâng trạng thái `BLOCKED`/`HOLD`/`PENDING`/`FAIL` thành `PASS`. Mọi tác vụ cần quyền ghi hoặc cần con người thực hiện đều được đánh dấu **`BLOCKED_BY_READ_ONLY_POLICY`**.

---

## A. Git Snapshot (Phase A — Live `git ls-remote --heads origin`, exit `0`)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Main HEAD (`origin/main`):** `3f9ee7d8858c18059e56915224c8f3715382bdb3` (`2026-12-07T16:54:58+07:00`)
- **Active local `HEAD` (`sync/fix4-all-files-20261207`):** `4e57f04a26c0106ce7f604a556e0dee650533f60` (`2026-12-07T23:51:35+07:00`, khớp 100% `origin/sync/fix4-all-files-20261207`)

| Branch | Vị trí | Full HEAD SHA | Author | Committer Date | Merge-base vs `origin/main` | Ahead / Behind vs `origin/main` | Commit chứa bằng chứng chính |
|---|---|---|---|---|---|---|---|
| `origin/main` | Remote | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `thienle-c` | `2026-12-07T16:54:58+07:00` | `3f9ee7d8858c` | `0 / 0` | `FINAL_RELEASE_GATE.json`, `EVIDENCE_REGISTRY.json`, `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`, `soak_7200.json`, `TELEGRAM_RECEIPT.json`, `50` file MT2 |
| `origin/sync/fix4-all-files-20261207` | Remote + Local `HEAD` | `4e57f04a26c0106ce7f604a556e0dee650533f60` | `minhthien26102005` | `2026-12-07T23:51:35+07:00` | `3f9ee7d8858c` | `+6 / 0` | `e44d85e4` (`validate_week6_gate.py` `1.850` dòng fail-closed + test P0), 5 báo cáo audit (`bf51f2c6`..`4e57f04a`) |
| `origin/optimization/firewatch-v2` | Remote | `fbd11dbe00dca1caec70f87b232963637e5321f3` | `thienle` | `2026-12-07T20:39:12+07:00` | `3f9ee7d8858c` | `+11 / 0` | `PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json`, `v2_3_evidence/{targeted,broad}.log` (`840/845`) |
| `origin/audit/week6-human-review-20261206` | Remote | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `minhthien26102005` | `2026-12-06T21:34:54+07:00` | `a829ced69072` | `+1 / -9` | Gói 13 file blind review M0 & Gate blocker |
| `origin/publish/week6-hardening` | Remote | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `maiquocviet` | `2026-11-30T17:02:53+07:00` | `7d6cb0ac3800` | `0 / -42` | Tiền thân RC đã ghép qua `a00f0eae` |
| `origin/release/week6-engineering-selective` | Remote | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | `minhthien26102005` | `2026-11-30T16:07:01+07:00` | `dd46fc22fbbc` | `0 / -66` | Guard ablation lịch sử |
| `fix-4` | **Chỉ có Local (không tồn tại trên `origin`)** | `ac2ad282caa8b79a755cd6994070ce93821b2e95` | `minhthien26102005` | `2026-12-07T21:30:14+07:00` | `0275afeb5456` | `+9 / -67` | Bị chặn push (`GH001`) vì `49e62b2e` chứa 6 video `154–190 MB` |
| `main` (local) | Local (lỗi thời) | `2f768050edb8e5bbd062ff20747df1df2673de51` | `minhthien26102005` | `2026-11-15T19:13:42+07:00` | `2f768050edb8` | `0 / -89` | Chậm `89` commits so với `origin/main` |

- **Phạm vi commit đã đọc:** Toàn bộ tree/blob/diff trên `origin/main` (`3f9ee7d8`), `origin/sync/fix4-all-files-20261207` (`4e57f04a`), `origin/optimization/firewatch-v2` (`fbd11dbe`), `origin/audit/week6-human-review-20261206` (`e1a48f2a`), `fix-4` local (`ac2ad282`), cùng đối chiếu tệp cục bộ `runs/` (ghi rõ `LOCAL_ONLY`, không tính là đã commit vào `main`).

---

## B. Week 6 Acceptance Matrix & Bảng MT2 (Objective B)

### B.1. Bảng tổng hợp nghiệm thu Tuần 6

| Hạng mục | Tiêu chí đề cương | Evidence (Commit / File / Run ID / SHA) | Status | Blocker | Owner |
|---|---|---|---|---|---|
| **MT1** | D-Fire; ≥20 video dương; ≥5h video âm có nhiễu; ≥1.000 frame VN; ≥10% cross-review độc lập; split theo video | `3f9ee7d8`: `events.jsonl`, `negative_videos_manifest.json`, `split_manifest.csv`, `scientific_provenance_summary.json`; `73034262`: `vn_pos_exact_duplicates.csv`, `vn_pos_scene_review_required.csv` | `BLOCKED` | Chỉ `8/24` video dương `cross_verified` (`0/5` Val); **`0.0 h / 5.0 h`** âm verified (`79/79 PENDING`, `3.446 h` nhiễm train, `VN_NEG_10`/`48` `TRUNCATED_STREAM`); lệch biên `POS_07` (`+6.400 s`) & `POS_08` (`~15.094 s`) do ghim nhầm `.mp4`; VN 10% cross-review `NOT_VERIFIED`; trùng `VN_POS_50=51` & cụm cảnh `SCENE_0cb59466783f80a1` xuyên split. | Con người (Chủ dự án + 2 Reviewer) |
| **MT2** | ≥4 kiến trúc detector (YOLOv8, YOLO11, RT-DETR + thứ tư) + B1 + B2; D-Fire `mAP50 ≥ 0.75`; 3 seed `mean ± std`; per-class FIRE/SMOKE; FPS | `3f9ee7d8`: `runs/detect/runs/benchmarks/*` (`50` files); `docs/baseline_b1_report.md`, `docs/baseline_b2_report.md` | `PARTIAL` | Mới train **2/4 kiến trúc**: `YOLOv8n` 3 seed (`0.7651 ± 0.0026`), `YOLO11n` **2 seed** (`0.7629 ± 0.0004`, thiếu `seed42`); thiếu hoàn toàn `YOLOv8s`/`YOLO11s`/`RT-DETR`; B1/B2 thiếu raw log/JSON/checkpoint SHA (`NOT_VERIFIED`; B2 đo classification 200 ảnh). | Agent CV + Lê Minh Thiên |
| **MT3** *(+ Gate & Ablation)* | FAR `-≥50%`, Event Recall `-≤5 pp`, Mean Delay `≤10 s`; OP chọn trên Val, khóa trước Test; Ablation thật trên Val | `3f9ee7d8`: `FINAL_RELEASE_GATE.json` (`blob 3b6f55b5`), `configs/experiments/week6_protocol.yaml` (`blob aca60657`); local `week6_ablation_results.csv` (`6/6 NOT_RUN`) | `BLOCKED` | `phase_3_eligible = false`, `exposure = 0.0 h` ⇒ **`FAR = UNDEFINED`** (không ghi `0`); OP `conf=0.35, K=3, N=8, feat=0.02, cooldown=5s, gap=2s` vẫn `PROVISIONAL`/`UNLOCKED`; `official_far = null`; `origin/main` còn 2 lỗ hổng fail-open P0 trong `validate_week6_gate.py` (`blob a0ab6f99`). | Con người (mở Gate) → Agent CV |
| **MT4** | 3 chiến lược (Full / Freeze / Freeze+Replay 20% D-Fire); VN `+≥5 pp`; D-Fire giảm `≤2 pp`; multi-seed + Independent Test | `3f9ee7d8`: `EVIDENCE_REGISTRY.json` (`L105–127`), `recovered/mt4/*`; local `final_gpu_handoff/comparison.json` (`strategy_c_best.pt` `356a288f...`) | `FAIL` | Pilot GPU `seed=42` **cả 3 chiến lược FAIL ngưỡng**: Full `-0.12/-4.02 pp`, Freeze `-0.54/-2.60 pp`, Replay 20% (`20.08%`) chỉ **`+1.58 pp < +5 pp`** VN & quên **`-3.05 pp > 2 pp`** D-Fire; CPU run chưa có Strategy C; chưa có 3 seed & Independent Test (`0` ảnh test). | Agent CV + Lê Minh Thiên |
| **MT5** | ≥4 camera RTSP; GPU `≥15 FPS/luồng`, CPU `≥5 FPS` sau ONNX/OV; ảnh điện thoại `≤5 s`; SQLite; Dashboard; Docker; soak `≥2h` | `3f9ee7d8`: `CLOSURE_BENCHMARK_RESULTS.csv`, `soak_7200.json`, `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`, `TELEGRAM_RECEIPT.json` (`blob 815c1be3`); `fbd11dbe`: `V2_3` receipt | `PARTIAL` | Synthetic MediaMTX RTSP (`main` `416` dirty diff `29ec79eb`: GPU `20.74–20.97`, ONNX CPU `10.66–10.72`, soak 2h `21.04 FPS`, SQLite `ok`; Docker staging `9.73–10.04`; V2.3 `640` GPU `23.91–23.96`, CPU `14.15–14.80`); **NHƯNG** camera **RTSP vật lý `NOT_VERIFIED`**, **Telegram live receipt `BLOCKED`** (toàn bộ timestamp = `null`), local AVI `640` RTX 4050 chỉ `12.70–12.78 FPS < 15`, V2.3 chưa merge `main`. | Agent MLOps + Mai Quốc Việt |
| **Export** | ONNX, OpenVINO, TensorRT; parity preprocessing/NMS/class mapping/numerical; không fallback PyTorch; SHA-256 | Local `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json`; `3f9ee7d8`: `ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json` | `PARTIAL` | Local Windows (chưa commit `main`) đã `Exported + Loaded + Inference + Parity verified` (`48/48` f, `min_iou=0.999997`) cho ONNX FP32 b1/b4 & OpenVINO CPU FP32 b1 từ M0 `f3631798...`; **NHƯNG** TensorRT FP16 / ORT CUDA EP / OpenVINO GPU `BLOCKED_ENVIRONMENT`, `Cross-machine verified = false`, ONNX 416 (`4b8db0e5...`) nằm ngoài repo (`FIREWATCH_PRIVATE_ARCHIVE`). | Agent MLOps |
| **Error analysis** | ≥50 lỗi được con người xác minh (FP/FN, confusion, ánh sáng, phản xạ, sương/hơi nước, chuyển động, che khuất, đêm...) | `3f9ee7d8`: `EVIDENCE_REGISTRY.json` (`L136–139`); `e1a48f2a`; local `runs/week6_m0_error_catalog_20261206_ebf22804/` | `BLOCKED` | `60` candidate / `60` extracted (M0 `f3631798...`, `1 val / 40 train / 19 test`, `14/60` trôi timestamp `ffmpeg -ss`) / **`0` reviewed / `0 / 50` human verified**. | Con người (Reviewer) + Agent QA |
| **Regression** | Full test suite PASS trên clean SHA; giải trình mọi skip/fail; không lấy targeted thay full | `3f9ee7d8`: `FINAL_RC_REGRESSION_RECEIPT.json` (`816/821`), `RC_FULL_REGRESSION_RESULTS.json` (`1 failed`), `RC_BUG_FIX_REPORT.md`, `.github/workflows/ci.yml`; `fbd11dbe`: `broad.log` (`840/845`) | `PARTIAL` | 3 lỗi lịch sử (`576/589`) đã truy nguyên & sửa ở broad suite (`816/821` trên `1805836e`, `840/845` trên `fbd11dbe`, exclude hardware/external/stability); **NHƯNG** CI chỉ chạy 7 file pytest, local `fix-4` (`ebf22804`) còn `11 failed / 474`, bộ test fail-closed P0 Tuần 6 chưa merge & chạy full regression trên clean `main`. | Agent QA |
| **Reproducibility** | Commit SHA, Run ID, Checkpoint/Dataset/Config SHA, env, command, exit code, raw log khớp 100% | `3f9ee7d8`: `FINAL_RELEASE_GATE.json`, `CLOSURE_INTEGRATION_RECEIPT.json`, `bench_gpu_final.json` | `PARTIAL` | 5 nhánh phân mảnh; mâu thuẫn giữa `CLOSURE_INTEGRATION_RECEIPT.json` (`telegram=USER_CONFIRMED`, `docker=BLOCKED`) và `FINAL_RELEASE_GATE.json` (`telegram=DEFERRED_BY_USER`, `docker=PASS_STAGING`); benchmark `main` chạy trên dirty tree (`working_diff_sha256` != null); MT4 CPU thiếu `git_sha`; ONNX 416 ngoài repo (`0` Git LFS). | Agent MLOps + Agent QA |

### B.2. Bảng tổng hợp MT2 (Objective B — 10 cột)

| Model | Architecture | Seed | Checkpoint SHA | mAP50 | mAP50-95 | Precision | Recall | FPS | Evidence |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `yolov8n_seed42` (M0) | YOLOv8n | `42` | `f3631798de1cbc57...` | `0.76363` | `0.42947` | `0.76440` | `0.69134` | `29.01±1.53` (model-only CUDA, `cbb0ad36`) | `3f9ee7d8:runs/detect/runs/benchmarks/yolov8n_seed42/{results.csv,weights/best.pt}` |
| `yolov8n_seed123` | YOLOv8n | `123` | `620061ff1be61e55...` | `0.76817` | `0.44176` | `0.77462` | `0.70054` | `NOT_VERIFIED` | `3f9ee7d8:runs/detect/runs/benchmarks/yolov8n_seed123/{results.csv,weights/best.pt}` |
| `yolov8n_seed456` | YOLOv8n | `456` | `4b01af752a09f964...` | `0.76362` | `0.43947` | `0.76654` | `0.69436` | `NOT_VERIFIED` | `3f9ee7d8:runs/detect/runs/benchmarks/yolov8n_seed456/{results.csv,weights/best.pt}` |
| `yolo11n_seed42` | YOLO11n | `42` | `NOT_VERIFIED` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_VERIFIED` | Thiếu trong `3f9ee7d8` (`benchmark_train_summary.json` chỉ là `dry_run_success`) |
| `yolo11n_seed123` | YOLO11n | `123` | `f3381f9b42a550f5...` | `0.76256` | `0.43971` | `0.77298` | `0.68483` | `NOT_VERIFIED` | `3f9ee7d8:runs/detect/runs/benchmarks/yolo11n_seed123/{results.csv,weights/best.pt}` |
| `yolo11n_seed456` | YOLO11n | `456` | `0b96d6fc7aaad682...` | `0.76314` | `0.43995` | `0.75285` | `0.69881` | `NOT_VERIFIED` | `3f9ee7d8:runs/detect/runs/benchmarks/yolo11n_seed456/{results.csv,weights/best.pt}` |
| `YOLOv8s` / `YOLO11s` / `RT-DETR` | ≥2 kiến trúc còn thiếu | `42,123,456` | `NOT_VERIFIED` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_VERIFIED` | Không tồn tại checkpoint hay raw log trong repo |
| `Baseline B1` | HSV/YCbCr + Motion | N/A | N/A | `NOT_VERIFIED` | `NOT_VERIFIED` | `NOT_VERIFIED` | `NOT_VERIFIED` | `NOT_VERIFIED` | Chỉ có code + `docs/baseline_b1_report.md`, thiếu raw JSON/log |
| `Baseline B2` | MobileNetV3-Small (Classification) | `NOT_VERIFIED` | `NOT_VERIFIED` | N/A (classification ≠ detection mAP) | N/A | `NOT_VERIFIED` | `NOT_VERIFIED` | `NOT_VERIFIED` | Chỉ có `docs/baseline_b2_report.md` (200 ảnh), thiếu checkpoint SHA & raw log |

*(Tổng hợp `mean ± std` D-Fire `mAP@0.5`: `YOLOv8n` = `0.7651 ± 0.0026` [3 seeds]; `YOLO11n` = `0.7629 ± 0.0004` [chỉ 2 seeds]. Thiếu per-class `FIRE`/`SMOKE` raw CSV cho cả 5 run).*

---

## C. P0 Blockers (Ưu tiên tuyệt đối — Khóa Scientific Gate)

1. **`P0-1` — Gate Fail-Open trên `origin/main`:** `3f9ee7d8:scripts/validate_week6_gate.py` (`blob a0ab6f99`, `921` dòng) còn 2 lỗi fail-open (`allow_unverified_eof=True`, `sha_match=True` khi file thiếu). **Hành động:** Hợp nhất bản fail-closed `1.850` dòng (`blob fbb40d34` từ `sync/fix4-all-files-20261207`, bỏ file rác `-remote --heads origin`) vào `main` (`BLOCKED_BY_READ_ONLY_POLICY`). **Chịu trách nhiệm:** Chủ dự án + Agent QA.
2. **`P0-2` — Sai lệch nguồn & vượt biên `POS_07/08/17/18`:** `3f9ee7d8:FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md` (`L31`) & `events.jsonl` vs `video_dataset_list.csv` (`L8–9, L18–19`): `VAL_POS_07_FIRE` vượt biên `+6.400 s`, `VAL_POS_08_FIRE/SMOKE` vượt biên `~15.094 s` do ghim nhầm `.mp4` thay cho `.avi` gốc. **Hành động:** Con người xác nhận nguồn `.avi` gốc & timeline mapping (`BLOCKED_BY_READ_ONLY_POLICY`). **Chịu trách nhiệm:** Chủ dự án + Human reviewer.
3. **`P0-3` — Thiếu đồng thuận dương tính (`0/5` Val, `8/24` tổng):** `3f9ee7d8:data/ground_truth/events.jsonl` (`16` video chỉ có `annotator_01`, `annotator_02 = null`). **Hành động:** Người thứ 2 chấm mù & phân xử đạt ≥20 video dương gồm `5/5` Val. **Chịu trách nhiệm:** 2 Human reviewer.
4. **`P0-4` — `0.0 h / 5.0 h` âm tính được xác nhận (`0/13` Gate, `79/79 PENDING`):** `3f9ee7d8:data/negative_videos_manifest.json` (`19` `NORMAL_EOF`, `58` `NEEDS_REVIEW`, `2` `TRUNCATED_STREAM` `VN_NEG_10`/`48`, `3.446 h` nhiễm train; Cohort 12 = `1.4023 h`, HOLD `44`/`45`). **Hành động:** Giải quyết Cohort 12, loại file cụt/nhiễm train, duyệt thêm `≥3.60 h` sạch đạt `≥5.0 h` (`≥18.000 s`). **Chịu trách nhiệm:** Chủ dự án + Human reviewer.
5. **`P0-5` — Cross-review 10% VN `NOT_VERIFIED` & rò rỉ cảnh:** `3f9ee7d8:datasets/vn_dataset/split_manifest.csv` + `73034262:data/vn_pos_{exact_duplicates,scene_review_required}.csv` (`VN_POS_50=51` trùng byte, cụm `SCENE_0cb59466783f80a1` cắt ngang `train`/`val`/`test`). **Hành động:** Kiểm tra chéo ≥312 ảnh VN có Reviewer ID + làm sạch split. **Chịu trách nhiệm:** Human reviewer + Chủ dự án.

---

## D. P1 / P2 Blockers (Theo thứ tự ưu tiên)

- **P1 (Kỹ thuật & Thực nghiệm độc lập Gate — đều `BLOCKED_BY_READ_ONLY_POLICY` trong phiên này):**
  1. `P1-1 (MT2)`: Train `yolo11n_seed42` + ≥2 kiến trúc (`YOLOv8s`, `YOLO11s`, `RT-DETR`) × 3 seed + raw logs/metrics B1/B2 & per-class FIRE/SMOKE + FPS.
  2. `P1-2 (Export)`: Cài TensorRT / `onnxruntime-gpu`, hoàn tất Export/Load/Inference/Parity/Benchmark cho TensorRT FP16, commit parity ONNX & OpenVINO lên `main`, đồng bộ phân phối ONNX 416.
  3. `P1-3 (Error Analysis)`: Sửa `14/60` ca trôi timestamp PTS + tăng độ phủ Val → Con người duyệt & ký ≥50 lỗi.
  4. `P1-4 (MT5 & Regression)`: Hợp nhất V2.3 (`fbd11dbe`) lên `main`, benchmark clean SHA (`640`), đo RTSP vật lý (tách bảng synthetic) & thu `TELEGRAM_RECEIPT.json` đo thật tới điện thoại (`≤5 s`), mở rộng CI & chạy full pytest (`0 failed`).
- **P2 (Bị chặn bởi Gate / Phụ thuộc P0+P1):**
  5. `P2-1 (MT3 & Ablation)`: **CHỈ CHẠY KHI `phase_3_eligible=true`** — chạy ablation thật (`imgsz`, `conf`, `K/N`, `Day/Night`, `feature`) trên Val, khóa OP `OFFICIAL`, sau đó chạy Independent Test.
  6. `P2-2 (MT4)`: Tinh chỉnh & chạy 3 chiến lược × 3 seed trên VN sạch + Independent Test (giữ nguyên kết quả pilot `FAIL` lịch sử).
  7. `P2-3 (Reproducibility & Report)`: Đồng nhất mâu thuẫn receipts, phát hành báo cáo Tuần 6 trên 1 clean commit SHA duy nhất.

---

## E. Human Action Checklist (Bắt buộc con người — KHÔNG giao Agent)

- [ ] Xác nhận nguồn `.avi` gốc & timeline cho `POS_07`, `POS_08`, `POS_17`, `POS_18`.
- [ ] Chấm mù & đồng thuận 2 người cho ≥20 video dương (đủ `5/5` Val).
- [ ] Duyệt Cohort 12 (giải quyết HOLD 44/45) + bổ sung và duyệt đạt ≥5.0 giờ (`≥18.000 s`) video âm sạch.
- [ ] Kiểm tra chéo độc lập ≥10% tập khung hình VN (`≥312` ảnh, ghi Reviewer ID) & xử lý trùng `VN_POS_50=51`, cụm cảnh `SCENE_0cb59466783f80a1`.
- [ ] Duyệt & ký xác minh ≥50 lỗi Error Analysis.
- [ ] Cấp quyền ghi / duyệt PR hợp nhất vào `main`; cung cấp camera RTSP vật lý (hoặc xác nhận bằng văn bản giới hạn với GVHD) và đo thời gian nhận ảnh Telegram thực tế trên điện thoại (`≤5 s`).

---

## F. Agent Execution Checklist (`BLOCKED_BY_READ_ONLY_POLICY` hiện tại)

*(Chỉ thực thi sau khi được cấp quyền ghi & môi trường GPU/TensorRT):*
- [ ] `BLOCKED_BY_READ_ONLY_POLICY`: Hợp nhất bản cứng `scripts/validate_week6_gate.py` (`1.850` dòng) + test P0 + V2.3 (`fbd11dbe`) lên clean `main` (bỏ file rác `-remote --heads origin`), mở rộng `.github/workflows/ci.yml` chạy full pytest.
- [ ] `BLOCKED_BY_READ_ONLY_POLICY`: Train `yolo11n_seed42` + ≥2 kiến trúc MT2 × 3 seed + xuất raw per-class FIRE/SMOKE, FPS & raw B1/B2.
- [ ] `BLOCKED_BY_READ_ONLY_POLICY`: Export & verify parity ONNX, OpenVINO, TensorRT FP16 (không fallback PyTorch) và commit manifest vào `main`.
- [ ] `BLOCKED_BY_READ_ONLY_POLICY`: Sửa trích xuất PTS cho `14/60` ca lỗi Error Analysis & bổ sung mẫu Val (không tự duyệt thay người).
- [ ] `BLOCKED_BY_READ_ONLY_POLICY` + **Bị Gate chặn**: Sau khi con người mở `phase_3_eligible=true`, chạy `scripts/run_week6_ablation.py --split val`, khóa OP `OFFICIAL`, chạy Independent Test & chạy MT4 3 chiến lược × 3 seed trên VN sạch.
- [ ] `BLOCKED_BY_READ_ONLY_POLICY`: Chạy benchmark MT5 clean SHA (`640`), xác minh `TELEGRAM_RECEIPT.json`, chạy full regression (`0 failed`, exit `0`) và cập nhật báo cáo tái lập.

---

## G. Critical Path

1. **`P0-1` (Merge Gate fail-closed + test P0)** *(Bắt đầu ngay khi cấp quyền ghi → Hoàn thành khi `main` chạy `validate_week6_gate.py` `1.850` dòng & pass 100% test Gate).*
2. **`P0-2..5` (Human review MT1: `POS_07/08`, `5/5` Val dương, `≥5.0 h` âm sạch, `10%` VN)** *(Bắt đầu ngay song song P0-1 → Hoàn thành khi `validation_gate_result.json` trả `phase_3_eligible = true`).*
3. **`P2-1` (MT3 & Week 6 Ablation trên Val → Khóa OP `OFFICIAL` → Independent Test)** + **`P2-2` (MT4 3 seed trên VN sạch)** *(Điều kiện bắt đầu bắt buộc: `phase_3_eligible = true` → Hoàn thành khi có raw metrics & OP lock hash).*
4. *(Nhánh song song không phụ thuộc Gate)*: **`P1-1` (MT2)** + **`P1-2` (Export/TensorRT)** + **`P1-3` (Sửa PTS + Human verify ≥50 lỗi)** + **`P1-4` (Merge V2.3 + MT5 clean SHA + RTSP/Telegram + Full Regression)**.
5. **`P2-3` (Báo cáo nghiệm thu Tuần 6 & Audit đối chiếu cuối)** *(Điều kiện bắt đầu: toàn bộ nhánh trên hoàn tất → Hoàn thành khi 100% số liệu khớp raw artifacts trên 1 clean commit SHA).*

---

## H. Acceptance Criteria (Điều kiện để từng MT đạt `PASS`)

- **MT1:** ≥20 video dương (`5/5` Val) đồng thuận 2 người; ≥5.0 h âm sạch `NORMAL_EOF` được con người xác nhận; ≥1.000 frame VN có cross-review độc lập ≥10%; 0 rò rỉ split; `phase_3_eligible = true` trên Gate fail-closed.
- **MT2:** ≥4 kiến trúc detector độc lập × 3 seed (`mean ± std`, `mAP@0.5 ≥ 0.75`) + per-class FIRE/SMOKE + FPS + raw B1/B2 có checkpoint SHA & raw logs.
- **MT3 & Ablation:** Chạy thật trên Val đã duyệt Gate; FAR `-≥50%` (với `exposure ≥ 5.0 h`), Event Recall `-≤5 pp`, Mean Delay `≤10 s`; OP khóa `OFFICIAL` trước Test.
- **MT4:** Đủ 3 chiến lược × 3 seed trên cùng M0 & VN split sạch + Independent Test; VN `+≥5 pp`, D-Fire quên `≤2 pp` (hoặc báo cáo trung thực giới hạn nếu không đạt).
- **MT5 & Export:** Đủ ONNX, OpenVINO, TensorRT FP16 xác minh parity không fallback; 4-cam clean SHA GPU `≥15 FPS`, CPU `≥5 FPS`, soak `≥2h`, phân tách synthetic vs RTSP vật lý, `TELEGRAM_RECEIPT.json` xác nhận ảnh tới điện thoại `≤5 s`.
- **Error analysis, Regression & Reproducibility:** ≥50 lỗi human-verified (`0` trôi PTS); full pytest `0 failed` (exit `0`) trên clean `main`; mọi con số gắn `git_sha`, `run_id`, `SHA-256`, `command`, `exit_code`.

---

## I. Final Verdict & 7 Câu Trả Lời Trung Thực (Section 18)

### Final Verdict: **`BLOCKED`**

1. **Hiện tại còn thiếu những gì?**  
   Thiếu human verification MT1 (`5.0 h` âm, `16` dương gồm `5/5` Val, sửa mapping `POS_07/08/17/18`, `10%` cross-review VN, làm sạch cụm cảnh); thiếu ≥2 kiến trúc detector MT2 + `yolo11n_seed42` + raw B1/B2; chưa chạy MT3 & Ablation; MT4 `FAIL` ngưỡng & thiếu 3 seed/Test; thiếu TensorRT FP16, RTSP vật lý, Telegram ảnh điện thoại `≤5 s`; thiếu `50/50` lỗi Error Analysis được xác minh; chưa hợp nhất bản cứng Gate + V2.3 để chạy full regression trên clean `main`.
2. **Thiếu bằng chứng nào?**  
   Thiếu `validation_gate_result.json` (`phase_3_eligible=true`), bảng raw per-class/FPS & checkpoint cho ≥2 kiến trúc MT2 + `yolo11n_seed42` + B1/B2, `week6_ablation_results.csv` có số liệu thực & OP lock receipt, raw receipts MT4 3 seed + Test, TensorRT export/parity receipt + commit parity ONNX/OpenVINO lên `main`, `error_cases_catalog_verified.csv` (≥50 `VERIFIED`), benchmark MT5 clean SHA + RTSP vật lý + `TELEGRAM_RECEIPT.json` có timestamp thật (`acceptance_status=PASS`), và full regression log `0 failed` trên clean `main`.
3. **Việc nào Agent có thể thực hiện (sau khi được cấp quyền ghi & môi trường)?**  
   Hợp nhất Gate fail-closed + test P0 + V2.3 + CI full pytest; train MT2 còn thiếu + chạy lại B1/B2; export & verify parity ONNX/OpenVINO/TensorRT; sửa `14/60` lỗi trôi PTS Error Analysis; chạy MT3/Ablation (**chỉ sau khi người mở Gate**); tinh chỉnh & chạy MT4 3 seed; chạy benchmark MT5 clean SHA & full regression.
4. **Việc nào bắt buộc người dùng / người chấm thực hiện?**  
   Khóa timeline `.avi` cho `POS_07/08/17/18`; chấm mù & ký đồng thuận ≥20 video dương (`5/5` Val); duyệt ≥5.0 h âm sạch; cross-review ≥10% ảnh VN & chốt xử lý trùng/rò rỉ cảnh; duyệt & ký ≥50 lỗi Error Analysis; phê duyệt PR lên `main`, cung cấp/xác nhận RTSP vật lý & xác nhận ảnh Telegram trên điện thoại (`≤5 s`).
5. **Việc nào bị Gate chặn?**  
   Toàn bộ **Phase 3**, **MT3** (đánh giá FAR chính thức & nâng OP từ `PROVISIONAL` lên `OFFICIAL`), **Week 6 Ablation** (`imgsz`, `conf`, `K/N`, `Day/Night`, `feature`), và **Independent Test** đều bị chặn tuyệt đối do `phase_3_eligible = false`.
6. **Thứ tự xử lý tối ưu?**  
   **`P0-1` (Merge Gate fail-closed)** → song song **`P0-2..5` (Human review MT1)** + **`P1-1` (MT2)** + **`P1-2` (Export/TensorRT)** + **`P1-3` (Sửa PTS + review ≥50 lỗi)** → ngay khi `phase_3_eligible=true` chạy **`P2-1` (MT3 + Ablation → Khóa OP → Test)** + **`P2-2` (MT4 3 seed)** + **`P1-4` (V2.3 + MT5 clean SHA + Telegram + Full Regression)** → **`P2-3` (Báo cáo nghiệm thu & Audit cuối)**.
7. **Điều kiện cụ thể để Tuần 6 được nghiệm thu?**  
   Toàn bộ 6 điều kiện ở Mục **H** phải đồng thời đạt trên **1 clean commit SHA duy nhất của `main`**, `phase_3_eligible = true` dưới Gate fail-closed `1.850` dòng, không còn hạng mục `BLOCKED`/`NOT_RUN`/`NOT_VERIFIED`, và mọi con số trong báo cáo khớp 1-1 với raw artifacts đã commit.
