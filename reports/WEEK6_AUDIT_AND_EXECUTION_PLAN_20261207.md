# FIREWATCH — BÁO CÁO KIỂM TOÁN & KẾ HOẠCH HOÀN THÀNH TUẦN 6 (READ-ONLY)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Thời điểm kiểm toán:** `2026-12-07T23:12+07:00`
- **Chế độ kiểm toán:** CHỈ ĐỌC COMMIT (`READ-ONLY`) — Không chỉnh sửa mã nguồn/dữ liệu nghiên cứu, không chạy thí nghiệm làm thay đổi dữ liệu, không nâng trạng thái `BLOCKED`/`PENDING`/`FAIL` thành `PASS`.
- **Tài liệu đề cương đối chiếu trực tiếp:** `DeCuong_NCKH_PhatHienChay_Camera.docx` (`P120` 3-seed `mean ± std`, `P138` cross-review 10%, `P166–P167` Tuần 6 & Mốc kiểm tra 2).

---

## 1. HEAD mới nhất và các branch đã kiểm tra (Xác minh trực tiếp)

Xác minh trực tiếp bằng `git ls-remote --heads origin` (exit `0`) và `git show` / `git merge-base` / `git rev-list`:

| Nhánh | Vị trí | Full HEAD SHA | Thời gian commit | Commit message | Merge-base vs `origin/main` | Ahead / Behind vs `origin/main` |
|---|---|---|---|---|---|---|
| `origin/main` | Remote | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `2026-12-07T16:54:58+07:00` | `Merge pull request #7 from vietmaiquoc2k5-max/week8/docker-acceptance-20261207` | `3f9ee7d8858c` | `0 / 0` |
| `origin/sync/fix4-all-files-20261207` | Remote + Local `HEAD` | `bf51f2c6215447baa9b3e9416cab735a10d9ec75` | `2026-12-07T23:04:33+07:00` | `docs(audit): add independent read-only Week 6 acceptance audit report (2026-12-07)` | `3f9ee7d8858c` | `+2 / 0` |
| `origin/optimization/firewatch-v2` | Remote | `fbd11dbe00dca1caec70f87b232963637e5321f3` | `2026-12-07T20:39:12+07:00` | `docs: identify canonical and checkout hashes for the V2.2 receipt` | `3f9ee7d8858c` | `+11 / 0` |
| `origin/audit/week6-human-review-20261206` | Remote | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `2026-12-06T21:34:54+07:00` | `audit: add week6 human review and validation gate blocker package` | `a829ced69072` | `+1 / -9` |
| `origin/publish/week6-hardening` | Remote | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `2026-11-30T17:02:53+07:00` | `fix: restore week5 APIs and test dependencies` | `7d6cb0ac3800` | `0 / -42` |
| `origin/release/week6-engineering-selective` | Remote | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | `2026-11-30T16:07:01+07:00` | `fix(week6): harden ablation execution and resume guards` | `dd46fc22fbbc` | `0 / -66` |
| `fix-4` | **Local-only (KHÔNG có trên `origin`)** | `ac2ad282caa8b79a755cd6994070ce93821b2e95` | `2026-12-07T21:30:14+07:00` | `chore(fix-4): commit all 121 pending project files, audits, scripts, and tests` | `0275afeb5456` | `+9 / -67` |
| `main` (local) | Local (lỗi thời) | `2f768050edb8e5bbd062ff20747df1df2673de51` | `2026-11-15T19:13:42+07:00` | `feat: add domain adaptation and replay dataset modules along with test suite` | `2f768050edb8` | `0 / -89` |

### Kiểm tra tính toàn vẹn của các commit Merge trên `origin/main`
- **`3f9ee7d8` (PR #7, parents: `53e02509` & `b6b34856`)** và **`53e02509` (PR #6, parents: `3be7c07d` & `3aacd2ed`):** `git diff 3f9ee7d8^1 3f9ee7d8` và `git diff 53e02509^1 53e02509` đều **trống (0 file thay đổi)** — vì các payload (`aff9439b`, `3aacd2ed`, `b6b34856`) đã được cherry-pick trước vào `10968569`, `b9c6a2e0`, `1805836e`, `3be7c07d`.
- **Git LFS pointers trên `origin/main` (`3f9ee7d8`):** **0 pointer** (`NONE`). File ONNX triển khai (`firewatch-best-416.onnx`, SHA `4b8db0e5...`) nằm ngoài Git tại `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\...`.
- **Tình trạng `fix-4`:** Bị GitHub từ chối push (`GH001`) vì commit lịch sử `49e62b2e` chứa 6 video `154–190 MB` vượt giới hạn `100 MB`.

---

## 2. Phạm vi commit đã đọc & Kiểm tra lại 14 Historical Blockers

| # | Blocker lịch sử cần kiểm tra lại | Trạng thái hiện tại (truy trực tiếp từ commit) | Bằng chứng commit/file |
|---|---|---|---|
| 1 | Scientific Gate `BLOCKED` | **CÒN TỒN TẠI (`BLOCKED`)** + `origin/main` vẫn chạy bản Gate `921` dòng bị 2 lỗi fail-open P0 | `3f9ee7d8:FINAL_RELEASE_GATE.json`; `3f9ee7d8:scripts/validate_week6_gate.py` (`a0ab6f99`) vs `e44d85e4` (`fbb40d34`) |
| 2 | `phase_3_eligible=false` | **CÒN TỒN TẠI (`false`)** | `3f9ee7d8:FINAL_RELEASE_GATE.json`, `scientific_provenance_summary.json` |
| 3 | GT dương `0/5` consensus (Val) | **CÒN TỒN TẠI (`0/5` Val; tổng chỉ `8/24` video `cross_verified`)** | `3f9ee7d8:data/ground_truth/events.jsonl`, `scientific_provenance_summary.json` |
| 4 | GT âm `0/13` video xác nhận | **CÒN TỒN TẠI (`0/13` target; `79/79 PENDING_HUMAN_REVIEW`)** | `3f9ee7d8:data/negative_videos_manifest.json`, `scientific_provenance_summary.json` |
| 5 | FAR exposure hợp lệ `0 / 18.000 s` | **CÒN TỒN TẠI (`0.0 h` / `0 s`; `3.446 h` nhiễm train; `2` video cụt stream)** | `3f9ee7d8:scientific_provenance_summary.json` (`FAR = UNDEFINED`) |
| 6 | MT2 mới chứng minh 2 kiến trúc | **CÒN TỒN TẠI**: trên `3f9ee7d8` chỉ có `yolov8n` (3 seed) và `yolo11n` (**2 seed**: `123`, `456`, thiếu `42`); **0** `YOLOv8s`/`YOLO11s`/`RT-DETR` | `3f9ee7d8:runs/detect/runs/benchmarks/*` (`50` files tracked) |
| 7 | MT3 ablation chưa được phép chạy | **CÒN TỒN TẠI (`NOT_RUN`)** | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L130`); local `week6_ablation_results.csv` |
| 8 | MT4 replay seed 42 `+1,58 pp` VN / `-3,05 pp` D-Fire | **CÒN TỒN TẠI (`FAIL` ngưỡng)**; CPU run `execution_20261116` thậm chí chưa có Strategy C | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L121–127`); local `final_gpu_handoff/comparison.json` |
| 9 | MT5 PyTorch 4-stream `GPU 5,05` / `CPU 1,39 FPS` | **ĐÃ ĐƯỢC THAY THẾ BỞI SYNTHETIC RTSP** (`imgsz=416` trên `main`: GPU `20.74–20.97`, ONNX CPU `10.66–10.72`; V2.3 `imgsz=640` trên `fbd11dbe`: GPU `23.91–23.96`, ONNX CPU `14.15–14.80`), **NHƯNG local AVI 4-cam `640` RTX 4050 vẫn chỉ `12.70–12.78 FPS` (<15) và camera RTSP vật lý vẫn `NOT VERIFIED`** | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L132–135`), `CLOSURE_BENCHMARK_RESULTS.csv`; `fbd11dbe:PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json` |
| 10 | ONNX / OpenVINO / TensorRT `BLOCKED_ENVIRONMENT` | **PARTIAL (local-only)** cho ONNX CPU & OpenVINO CPU (`48/48` parity chưa commit vào `main`); **CÒN `BLOCKED_ENVIRONMENT`** cho TensorRT FP16, ORT CUDA EP, OpenVINO GPU | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L131`); local `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json` |
| 11 | Error analysis `60` ứng viên / `0` verified | **CÒN TỒN TẠI (`60` candidate / `60` extracted / `0` reviewed / `0` verified; `14/60` trôi timestamp)** | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L136–139`); `e1a48f2a` |
| 12 | Regression wide suite từng `3 failed` | **ĐÃ SỬA Ở BROAD SUITE `main`/`v2.3`** (`816/821` trên `1805836e`, `840/845` trên `fbd11dbe`, đều exclude `hardware/external_service/stability`), **NHƯNG `fix-4` (`ebf22804`) còn `11 failed/474` và bộ test fail-closed Tuần 6 chưa chạy full regression trên `main`** | `3f9ee7d8:FINAL_RC_REGRESSION_RECEIPT.json`, `RC_FULL_REGRESSION_RESULTS.json` (`1 failed`); `fbd11dbe:broad.log` |
| 13 | Timestamp `POS_07`/`POS_08` vượt thời lượng video ghim | **CÒN TỒN TẠI**: `events.jsonl` ghi `POS_07: 0.1–80.28s`, `POS_08: 0.4–25.8s`, `POS_17: 0.4–20.1s`, `POS_18: 11.2–70.1s` khớp `.avi` trong `video_dataset_list.csv`, nhưng worksheet ghim nhầm sang `VN_POS_{07,08,17,18}.mp4` | `3f9ee7d8:data/ground_truth/events.jsonl` vs `3f9ee7d8:data/video_dataset_list.csv` (`L8–9, L18–19`) |
| 14 | Week 8 Docker ONNX CPU & synthetic RTSP | **XÁC NHẬN CHỈ LÀ STAGING (`PASS_DOCKER_CPU_TARGET_5FPS_STAGING`, `320x240@12FPS`, `imgsz=416`)** — không hợp lệ để tự động nghiệm thu Week 6 hay camera vật lý | `3f9ee7d8:DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`, `FINAL_RELEASE_GATE.json` |

---

## 3. Commit và file bằng chứng quan trọng

- **`origin/main` (`3f9ee7d8`):**
  - Gate & tổng hợp: `deliverables/week8/validation/FINAL_RELEASE_GATE.json`, `deliverables/week8/EVIDENCE_REGISTRY.json`, `deliverables/week8/validation/recovered/scientific_provenance_summary.json`
  - MT1 manifests: `data/ground_truth/events.jsonl`, `data/video_dataset_list.csv`, `data/negative_videos_manifest.json`, `datasets/vn_dataset/split_manifest.csv`
  - MT2 tracked weights & curves: `runs/detect/runs/benchmarks/{yolov8n_seed42,yolov8n_seed123,yolov8n_seed456,yolo11n_seed123,yolo11n_seed456}/{results.csv,weights/best.pt}` (`50` files)
  - MT4 CPU recovered receipts: `deliverables/week8/validation/recovered/mt4/{run_freeze_backbone_seed42,run_full_finetune_seed42}/{training_receipt.json,validation_epochs.csv}`
  - MT5 synthetic RTSP & Docker: `deliverables/week8/validation/CLOSURE_BENCHMARK_RESULTS.csv`, `deliverables/week8/validation/recovered/mt5/soak_7200.json`, `deliverables/week8/validation/DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`, `deliverables/week8/validation/FINAL_RC_REGRESSION_RECEIPT.json`
- **`origin/sync/fix4-all-files-20261207` (`e44d85e4` → `bf51f2c6`):** `scripts/validate_week6_gate.py` (`1.850` dòng, `blob fbb40d34d81e`, fail-closed), `tests/test_week6_gate_fail_closed.py`, `tests/test_sec_f1_windows_reparse_and_invariants.py`, `reports/WEEK6_FULL_AUDIT_REPORT_20261207.md`.
- **`origin/optimization/firewatch-v2` (`fbd11dbe`):** `deliverables/week8/validation/PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json`, `deliverables/week8/validation/v2_3_evidence/{targeted,broad,benchmark-console,docker}.log`.
- **`origin/audit/week6-human-review-20261206` (`e1a48f2a`):** 13 file gói blind review M0 & Gate blockers.
- **Local-only (KHÔNG có trong commit `origin/main`):** `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.json`, `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json`, `runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_ablation_results.csv`.

---

## 4. Bảng trạng thái MT1–MT5 & Chi tiết định lượng bắt buộc

### Bảng tóm tắt MT1–MT5 (Acceptance Criteria — phần 1/2)

| Hạng mục | Tiêu chí | Bằng chứng (Commit / Artifact / SHA) | Trạng thái | Blocker | Việc cần làm |
|---|---|---|---|---|---|
| **MT1** | Dataset & GT (D-Fire gốc, ≥20 video dương, ≥5h video âm có nhiễu, ≥1.000 frame VN, ≥10% cross-review, split theo video, SHA-256 & near-dup) | `3f9ee7d8`: `events.jsonl`, `negative_videos_manifest.json`, `split_manifest.csv`, `scientific_provenance_summary.json`; `73034262`: `vn_pos_exact_duplicates.csv`, `vn_pos_scene_review_required.csv` | `BLOCKED` | `0.0 h / 5.0 h` âm tính verified (`79/79 PENDING`, `VN_NEG_10`/`48` truncated, `3.446 h` nhiễm train); chỉ `8/24` video dương `cross_verified` (`0/5` Val); `POS_07/08/17/18` lệch mapping `.mp4`/`.avi`; `cross_review_10_percent = NOT VERIFIED`; trùng byte `VN_POS_50=VN_POS_51` & cụm `SCENE_0cb59466783f80a1` xuyên train/val/test. | Hoàn tất human review ≥5.0h âm sạch, consensus ≥20 dương (đủ 5/5 Val), sửa mapping `POS_07/08/17/18`, cross-review ≥10% VN và loại rò rỉ cảnh. |
| **MT2** | Detector benchmark (≥4 kiến trúc: YOLOv8, YOLO11, RT-DETR + B1 màu/chuyển động + B2 MobileNetV3; D-Fire `mAP@0.5 ≥ 0.75`; 3 seed `mean ± std`; FIRE/SMOKE; FPS) | `3f9ee7d8`: `runs/detect/runs/benchmarks/*` (`50` files tracked), `docs/baseline_b1_report.md`, `docs/baseline_b2_report.md`; Local `benchmark_train_summary.json` (`dry_run_success`) | `PARTIAL` | Mới có **2/4 kiến trúc** được train thực (`yolov8n` 3 seed: `0.7651 ± 0.0026`; `yolo11n` **2 seed**: `0.7629 ± 0.0004`, thiếu `seed42`); **0** `YOLOv8s`/`YOLO11s`/`RT-DETR-R18`; B1/B2 thiếu raw logs/metrics/checkpoint SHA (B2 chỉ classification 200 ảnh). | Train `yolo11n_seed42` + ít nhất 2 kiến trúc nữa (`YOLOv8s`/`YOLO11s`/`RT-DETR-R18`) đủ 3 seed; lưu raw metrics per-class FIRE/SMOKE & FPS cho tất cả + B1/B2. |
| **MT3** | FAR giảm ≥50%, Event Recall giảm ≤5 pp, Mean Delay ≤10 s; chọn & khóa OP trên Val trước Test | `3f9ee7d8`: `scientific_provenance_summary.json`, `FINAL_RELEASE_GATE.json`; `src/temporal_verifier.py`, `src/bytetrack_adapter.py`, `src/event_eval.py` | `BLOCKED` | `phase_3_eligible=false`, `exposure=0.0 h` ⇒ **`FAR = UNDEFINED`** (không phải 0); OP `conf=0.35, K=3, N=8, feat=0.02, cooldown=5s, gap=2s` vẫn là `PROVISIONAL` (`official_far=null`). | Mở Scientific Gate (MT1) → chạy eval/ablation trên Val xác minh → khóa OP + config hash → chạy Independent Test. |
| **MT4** | Domain adaptation 3 chiến lược (Full / Freeze backbone / Freeze+Replay 20% D-Fire); VN `mAP@0.5` ≥ +5 pp; D-Fire giảm ≤ 2 pp | `3f9ee7d8`: `EVIDENCE_REGISTRY.json` (`L105–127`), `recovered/mt4/*`; Local `final_gpu_handoff/comparison.json` (`strategy_c_best.pt` SHA `356a288f...`) | `FAIL` | **Cả 3 chiến lược pilot `seed=42` đều FAIL ngưỡng:** Full (`-0.12 pp` VN / `-4.02 pp` D-Fire), Freeze (`-0.54 pp` / `-2.60 pp`), Replay 20% (`+1.58 pp` < `+5 pp` / **`-3.05 pp` > `2 pp`**). CPU run chỉ xong `freeze_backbone`. Chưa có 3 seed và chưa chạy Test (`eligible_test=0`). | Điều chỉnh LR/schedule/tỷ lệ replay trên Val (sau khi làm sạch VN split), train đủ 3 seed với cùng M0 (`f3631798...`), đánh giá Val + Test độc lập và commit raw receipts. |
| **MT5** | Multi-camera ≥4 luồng RTSP; GPU ≥15 FPS/luồng, CPU ≥5 FPS/luồng (ONNX/OpenVINO); slowest stream, p50/p95, drop/queue, RAM/VRAM; SQLite; Telegram ảnh ≤5 s; soak ≥2h | `3f9ee7d8`: `CLOSURE_BENCHMARK_RESULTS.csv`, `soak_7200.json`, `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`; `fbd11dbe`: `PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json` | `PARTIAL` | RTSP giả lập MediaMTX (`imgsz=416` trên `main` từ dirty diff `29ec79eb`, và `imgsz=640` trên `fbd11dbe` chưa merge) đạt FPS & 2h soak (`21.04 FPS`, SQLite `ok`); **NHƯNG** RTSP vật lý `NOT VERIFIED`, TensorRT `BLOCKED_ENVIRONMENT`, local 4-cam AVI `640` RTX 4050 chỉ `12.70–12.78 FPS`, Telegram ảnh điện thoại ≤5 s `NOT VERIFIED` (`DEFERRED_BY_USER`). | Merge V2.3 + chạy benchmark trên clean SHA (`imgsz=640`); thực nghiệm camera RTSP vật lý (hoặc ghi rõ giới hạn); thu thập Telegram live phone receipt (`≤5 s`). |

### Chi tiết số liệu xác minh trực tiếp (MT1 & MT2)

- **MT1 Định lượng:**
  - Video dương hợp lệ (human `cross_verified`): **`8 / 24`** (`POS_02, 03, 04, 05, 10, 12, 23, 24` — `11/35` sự kiện); **`16 / 24`** `pending_verification` (gồm **`0/5`** sự kiện Validation: `POS_07` `0.1–80.28s`, `POS_08` `0.4–25.8s`, `POS_17` `0.4–20.1s`, `POS_18` `11.2–70.1s`).
  - Video âm hợp lệ: **`0 / 79`** (`79/79 PENDING_HUMAN_REVIEW`; tổng thời lượng khai báo `7.1312 h`, decode `6.9689 h`, kỹ thuật đạt `3.5923 h`, nhiễm tập train `3.4460 h`, `2` file truncated: `VN_NEG_10` thiếu `3.248` frame & `VN_NEG_48` thiếu `5.912` frame; Cohort 12 = `1.4023 h`, `0/12` verified). **Tổng thời lượng âm tính hợp lệ cho FAR = `0.0 h` (`0 / 18.000 s`) ⇒ `FAR = UNDEFINED`.**
  - Khung hình Việt Nam: `3.121` frame trong `split_manifest.csv` (`train=1.868, val=623, test=630`; `143` video, `0` multi-split ID), `review_status.csv` có `1.361/2.521` `is_reviewed=True` (không có Reviewer ID/timestamp), **`cross_review_10_percent = NOT VERIFIED`**, Cohort MT4 chỉ nhận `585 train / 201 val / 0 test`.
- **MT2 Bảng theo kiến trúc & seed (chỉ tính run có raw `results.csv` + `best.pt` đã commit trên `3f9ee7d8`):**

| Kiến trúc | Seed | Checkpoint SHA-256 (`best.pt`) | Epochs | P | R | mAP@0.5 | mAP@0.5:0.95 | Mean ± SD (`mAP@0.5`) | Per-class FIRE/SMOKE & FPS |
|---|---|---|---|---|---|---|---|---|---|
| `YOLOv8n` | `42` | `f3631798de1cbc57...` | 50 | `0.7644` | `0.6913` | `0.76363` | `0.42947` | `0.7651 ± 0.0026` (3 seeds) | Raw per-class CSV không có trong `results.csv`; cần re-eval xuất per-class & FPS |
| `YOLOv8n` | `123` | `620061ff1be61e55...` | 50 | `0.7746` | `0.7005` | `0.76817` | `0.44176` | — | nt |
| `YOLOv8n` | `456` | `4b01af752a09f964...` | 50 | `0.7665` | `0.6944` | `0.76362` | `0.43947` | — | nt |
| `YOLO11n` | `42` | **`NOT FOUND`** | — | — | — | — | — | Thiếu seed 42 (`2` seeds: `0.7629 ± 0.0004`) | — |
| `YOLO11n` | `123` | `f3381f9b42a550f5...` | 50 | `0.7730` | `0.6848` | `0.76256` | `0.43971` | — | nt |
| `YOLO11n` | `456` | `0b96d6fc7aaad682...` | 50 | `0.7529` | `0.6988` | `0.76314` | `0.43995` | — | nt |
| `YOLOv8s` / `YOLO11s` / `RT-DETR-R18` | `42,123,456` | **`NOT FOUND`** | 0 | — | — | — | — | **`NOT_RUN`** | Thiếu hoàn toàn |
| `Baseline B1` (HSV/YCbCr+Motion) | N/A | N/A | — | — | — | — | — | **`NOT VERIFIED`** | Chỉ có code + báo cáo Markdown, không có raw log/JSON |
| `Baseline B2` (MobileNetV3) | — | **`NOT FOUND`** | — | — | — | — | — | **`NOT VERIFIED`** | Báo cáo Markdown ghi classification 200 ảnh (không phải detection mAP), thiếu raw log & checkpoint SHA |

---

## 5. Bảng trạng thái Ablation / Export / Error Analysis / Regression / Reproducibility (Acceptance Criteria — phần 2/2)

| Hạng mục | Tiêu chí | Bằng chứng (Commit / Artifact) | Trạng thái | Blocker | Việc cần làm |
|---|---|---|---|---|---|
| **Ablation** | `imgsz`, `conf`, `K`, `N`, `Day/Night`, tham số `TemporalVerifier` trên Val xác minh; không tính dry-run/synthetic | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L130`); local `week6_ablation_results.csv` (`6/6 NOT_RUN`), `p4_synthetic_event_ablation.json` (`SYNTHETIC_ONLY`) | `NOT_RUN` | Bị chặn tuyệt đối bởi `phase_3_eligible=false` (Scientific Gate `BLOCKED`). | Sau khi mở Gate, chạy đủ 6 nhóm ablation bằng `scripts/run_week6_ablation.py` trên Val, lưu raw metrics + config hash. |
| **Export** | ONNX, OpenVINO, TensorRT; tách rõ Export / Load / Inference / Parity / Benchmark; không fallback âm thầm | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L131`), `ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json`; local `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json` | `PARTIAL` | Local Windows (chưa commit `main`) đã đạt Export+Load+Inference+Parity `48/48` frame (`min_iou=0.999997`) cho ONNX FP32 b1/b4 & OpenVINO CPU FP32 b1 từ M0 `f3631798...`; **NHƯNG** TensorRT FP16, ORT CUDA EP & OpenVINO GPU `BLOCKED_ENVIRONMENT`; ONNX 416 nằm ngoài repo (`private archive`). | Cài TensorRT trên máy GPU để export + parity + benchmark; commit manifest & parity report lên `main`; lưu trữ/đồng bộ file ONNX phân phối kèm SHA-256. |
| **Error analysis** | ≥50 lỗi được con người xác minh (FP/FN/ambiguous, nguyên nhân, event ID, timestamp, checkpoint, reviewer) | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L136–139`); `e1a48f2a`; local `runs/week6_m0_error_catalog_20261206_ebf22804/provenance_summary.json` | `BLOCKED` | `60` candidate / `60` extracted (M0 `f3631798...`) / **`0` reviewed / `0` verified**; `14/60` trôi timestamp `ffmpeg -ss`; chỉ `1/60` thuộc tập Val. | Sửa trích xuất frame chính xác theo PTS cho `14/60` ca, bổ sung mẫu từ Val, thực hiện human review ≥50 lỗi có Reviewer ID & quyết định xác minh. |
| **Regression** | Full test suite trên clean commit, đủ log, exit code, env, không bỏ test | `3f9ee7d8:FINAL_RC_REGRESSION_RECEIPT.json` (`816 passed, 5 skipped, 4 deselected`, exit 0), `RC_FULL_REGRESSION_RESULTS.json` (`1 failed`, exit 1); `fbd11dbe:broad.log` (`840 passed`, exit 0); local `fix-4` (`11 failed / 474`) | `PARTIAL` | Các test fail-closed P0 Tuần 6 (`test_week6_gate_fail_closed.py`, `test_sec_f1_*`, `test_week6_manifest_hash_parity.py`) chưa merge vào `main`; lần chạy full trên `fix-4` (`ebf22804`) còn `11 failed`. | Hợp nhất bản vá Gate & V2.3 lên 1 clean SHA trên `main`, sửa triệt để mọi test fail và chạy full regression (kèm log + SHA-256). |
| **Reproducibility** | Chuỗi `Commit → Code → Config → Dataset → Checkpoint → Run ID → Raw Log → Metric → Report` đầy đủ SHA-256 | `3f9ee7d8:FINAL_RELEASE_GATE.json` (`reproducibility_readiness: PARTIAL`); `bench_gpu_final.json` (`working_diff_sha256` bẩn); `MT4 runtime_git_revision: NOT_BOUND_IN_RECEIPTS` | `PARTIAL` | Mã nguồn & artifacts phân tán trên 5 nhánh; benchmark MT5 `main` chạy trên dirty tree; MT4 CPU không gắn git SHA; ONNX 416 nằm ngoài repo; B1/B2 thiếu raw artifacts. | Hợp nhất nhánh, chạy lại benchmark & huấn luyện trên clean SHA, gắn đủ `git_sha`, `dataset_sha256`, `checkpoint_sha256`, `config_sha256`, `exit_code`. |

---

## 6. Các kết quả đã `VERIFIED`

1. **Chuỗi kiến trúc phần mềm cốt lõi (`IMPLEMENTED` + `TESTED`):** `CameraManager → Detector → ByteTrackAdapter → TemporalVerifier → Database → AlertManager → TelegramAlerts → Dashboard/API` đều hiện diện trên `origin/main` (`3f9ee7d8`).
2. **MT2 (một phần — `yolov8n` 3 seed & `yolo11n` 2 seed trên D-Fire):** `5` bộ trọng số `best.pt` và `results.csv` đã commit trên `3f9ee7d8`, tất cả đều vượt `mAP@0.5 ≥ 0.75` (`0.7626–0.7682`).
3. **MT5 Synthetic MediaMTX RTSP & 2h Soak (`VERIFIED` trong phạm vi staging giả lập, KHÔNG phải camera vật lý):**
   - `3f9ee7d8` (`imgsz=416`, RTX 3060, dirty diff `29ec79eb`): 4-cam GPU slowest `20.74–20.97 FPS`, 4-cam ONNX CPU slowest `10.66–10.72 FPS`, 2h soak (`7200.38 s`, exit `0`) slowest `21.04 FPS`, `0` lỗi H.264, SQLite `ok`.
   - `3f9ee7d8` Docker ONNX CPU (`1805836e`, synthetic `320x240@12FPS`, `imgsz=416`): slowest `9.73–10.04 FPS`.
   - `fbd11dbe` V2.3 (`optimization/firewatch-v2`, synthetic 30 FPS RTSP): 4-cam GPU `imgsz=640` slowest `23.91–23.96 FPS`, 4-cam ONNX CPU `14.15–14.80 FPS`, 9-cam GPU `24.00 FPS`, 9-cam ONNX CPU `5.77 FPS`.
4. **Export & Parity cục bộ (chỉ local Windows, chưa commit `main`):** ONNX FP32 b1/b4 & OpenVINO CPU FP32 b1 từ M0 `f3631798...` đạt `48/48` frame (`42/42` detections, `min_iou = 0.999997`, `CPUExecutionProvider` / `OpenVINO CPU` xác nhận không fallback sang PyTorch).
5. **Broad pytest (có loại trừ marker `hardware/external_service/stability`):** `816 passed, 0 failed` trên `1805836e` (`main`) và `840 passed, 0 failed` trên `fbd11dbe` (`optimization/firewatch-v2`).

---

## 7. Các kết quả chỉ là báo cáo lịch sử hoặc chưa `VERIFIED`

- **Tuần 4 "FAR giảm 57.39%, khóa OP OFFICIAL trên 7.20h":** `PROVISIONAL` / không hợp lệ cho nghiệm thu vì `0.0 h` âm tính được người xác minh và `3.446 h` bị nhiễm tập train (`official_far = null`, `FAR = UNDEFINED`).
- **Baseline B1 & B2 (`docs/baseline_b1_report.md`, `docs/baseline_b2_report.md`):** `NOT VERIFIED` (chỉ có Markdown, không có raw log/JSON/checkpoint SHA; B2 đánh giá classification 200 ảnh).
- **MT2 `runs/benchmarks/benchmark_train_summary.json`:** chỉ là `dry_run_success`.
- **Week 6 Ablation (`p4_synthetic_event_ablation.json` & 9 dry-run):** `SYNTHETIC_ONLY` / dry-run, không có giá trị khoa học.
- **MT4 GPU pilot (`comparison.json`, `seed=42`):** kết quả hợp lệ về mặt đo đạc cục bộ nhưng **`FAIL` cả 2 ngưỡng đề cương** (`+1.58 pp < +5 pp`, quên `3.05 pp > 2 pp`), chưa commit raw receipt vào `main` và mới có 1 seed.
- **Camera RTSP vật lý & Cảnh báo Telegram kèm ảnh tới điện thoại ≤ 5 s:** `NOT VERIFIED` (`DEFERRED_BY_USER`).

---

## 8. Danh sách Blocker theo mức ưu tiên P0 / P1 / P2

- **P0 (Chặn tuyệt đối Scientific Gate & Nghiệm thu):**
  1. `MT1 / Gate`: `phase_3_eligible=false` — `0.0 h / 5.0 h` âm tính verified, `0/5` Val dương đồng thuận (`8/24` tổng dương), `POS_07/08/17/18` lệch ánh xạ `.mp4`/`.avi`, `cross_review_10_percent = NOT VERIFIED`, trùng byte `VN_POS_50=VN_POS_51` & rò rỉ cảnh `SCENE_0cb59466783f80a1`.
  2. `Gate Security`: `origin/main` (`3f9ee7d8`) vẫn chạy `scripts/validate_week6_gate.py` bản fail-open `921` dòng (chưa tích hợp bản fail-closed `1.850` dòng từ `sync`/`fix-4`).
  3. `MT3 & Ablation`: bị chặn (`BLOCKED` / `NOT_RUN`) bởi Gate; `FAR = UNDEFINED`.
  4. `Error Analysis`: `0 / 50` lỗi được con người xác minh (`60` ứng viên, `14/60` trôi mốc thời gian).
- **P1 (Thiếu thực nghiệm / Fail ngưỡng / Môi trường / Tích hợp):**
  5. `MT2`: thiếu `yolo11n_seed42`, thiếu ≥2 kiến trúc (`YOLOv8s`, `YOLO11s`, `RT-DETR-R18`) đủ 3 seed, thiếu raw evidence B1/B2 và bảng per-class FIRE/SMOKE + FPS.
  6. `MT4`: cả 3 chiến lược pilot `seed=42` đều `FAIL` ngưỡng (`+1.58 pp` / `-3.05 pp`), chưa chạy 3 seed và Independent Test.
  7. `Export & MT5`: TensorRT FP16 `BLOCKED_ENVIRONMENT`, ONNX/OpenVINO parity chưa commit vào `main`, ONNX 416 nằm ngoài repo, chưa đo camera RTSP vật lý & Telegram phone receipt ≤ 5 s.
  8. `Git & Regression`: 5 nhánh phân mảnh (`main`, `sync`, `audit`, `optimization/firewatch-v2`, `fix-4`); `fix-4` còn `11` test fail và chưa có full regression thống nhất trên clean `main`.
- **P2 (Báo cáo & Tái lập):**
  9. Đồng bộ bảng metrics, phân tích lỗi, ablation, báo cáo tái lập (gắn clean `git_sha` & SHA-256), mục Limitations và bảng đối chiếu đề cương sau khi P0+P1 hoàn tất.

---

## 9. Việc chủ dự án (Con người) PHẢI trực tiếp thực hiện

> **AI/Agent tuyệt đối không được làm thay các hạng mục dưới đây:**

1. **Duyệt Ground Truth dương (MT1):** Phê duyệt ánh xạ timeline chính xác cho `POS_07`, `POS_08`, `POS_17`, `POS_18` (trỏ đúng `.avi` hay cung cấp timeline mapping hợp lệ) và thực hiện xác nhận đồng thuận **2 người (`annotator_01` + `annotator_02`)** cho ít nhất **5/5 sự kiện Validation dương** và **≥ 20 video dương**.
2. **Duyệt Ground Truth âm tính (MT1):** Con người trực tiếp xem và xác nhận đủ **≥ 5.0 giờ (`≥ 18.000 giây`)** video âm tính có nhiễu sạch (không nhiễm tập train, không bị cụt stream; Cohort 12 chỉ mới có `1.4023 h`, cần bổ sung và duyệt thêm `≥ 3.60 h`).
3. **Kiểm tra chéo ≥ 10% khung hình VN & rà soát cụm cảnh (MT1):** Người gán nhãn thứ 2 kiểm tra độc lập ≥ 10% khung hình `datasets/vn_dataset/` (≥ `312` ảnh) có ghi Reviewer ID + timestamp + IoU/agreement; quyết định loại/gộp `VN_POS_50/51` và xử lý cụm `SCENE_0cb59466783f80a1` đang cắt ngang train/val/test.
4. **Xác minh ≥ 50 lỗi (Error Analysis):** Con người trực tiếp duyệt, phân loại FP/FN/ambiguous, ghi nguyên nhân gốc và ký Reviewer ID cho **≥ 50 ca lỗi** trên bộ bằng chứng đã sửa mốc thời gian.
5. **Xác nhận thực địa MT5:** Cung cấp camera RTSP vật lý (hoặc xác nhận bằng văn bản của GVHD nếu cho phép giới hạn ở RTSP giả lập) và tự xác nhận thời gian nhận ảnh cảnh báo thực tế trên điện thoại qua Telegram (`≤ 5 s`).
6. **Quyết định quản trị Git:** Phê duyệt hợp nhất nhánh có chọn lọc vào `main` và bỏ file rác `-remote --heads origin` / nhánh `fix-4` bị nghẽn video >100 MB.

---

## 10. Kế hoạch hoàn thành từng bước (P0 → P1 → P2)

### Giai đoạn P0 — Mở Scientific Gate & Khóa tính toàn vẹn dữ liệu

#### Task P0.1 — Hợp nhất có chọn lọc bản vá Gate fail-closed + dọn nhánh `main`
- **Người/Agent phụ trách:** Mai Quốc Việt (duyệt PR) + Engineering Agent.
- **Input cần có:** `origin/main` (`3f9ee7d8`), `origin/sync/fix4-all-files-20261207` (`bf51f2c6`), `origin/audit/week6-human-review-20261206` (`e1a48f2a`).
- **File/artifact cần đọc:** `scripts/validate_week6_gate.py`, `tests/test_week6_gate_fail_closed.py`, `tests/test_sec_f1_windows_reparse_and_invariants.py`, `tests/test_week6_manifest_hash_parity.py`.
- **Hành động ngoài phạm vi read-only:** Tạo nhánh tích hợp sạch từ `origin/main` (`3f9ee7d8`), đưa bản `validate_week6_gate.py` `1.850` dòng + các test P0 + gói blind review vào (loại bỏ file rác `-remote --heads origin`), sửa mọi test fail nếu phát sinh, tạo PR vào `main`.
- **Lệnh thực hiện đề xuất:**
  ```powershell
  git checkout -b integration/week6-gate-hardening origin/main
  git checkout origin/sync/fix4-all-files-20261207 -- scripts/validate_week6_gate.py scripts/build_week6_failure_catalog.py tests/test_week6_gate_fail_closed.py tests/test_sec_f1_windows_reparse_and_invariants.py tests/test_week6_manifest_hash_parity.py
  ```
- **Test cần chạy:** `pytest -v -rs tests/test_week6_gate_fail_closed.py tests/test_sec_f1_windows_reparse_and_invariants.py tests/test_week6_manifest_hash_parity.py tests/test_validation_gate.py`
- **Bằng chứng đầu ra:** Clean commit SHA trên `main`, pytest log + exit code `0`, SHA-256 của `scripts/validate_week6_gate.py`.
- **Điều kiện nghiệm thu:** `allow_unverified_eof=False`, `trust_root_blocker=True`, `sec_f1_checks=True`, toàn bộ test Gate PASS `100%`.
- **Phụ thuộc:** Không.
- **Rủi ro nếu chưa hoàn thành:** `main` vẫn dễ cho PASS giả do 2 lỗi fail-open P0.

#### Task P0.2 — Hoàn tất Human Verification MT1 (Dương, Âm ≥5h, VN Cross-Review 10%, Rò rỉ cảnh)
- **Người/Agent phụ trách:** Mai Quốc Việt & Lê Minh Thiên (2 reviewer độc lập — **con người trực tiếp thực hiện**).
- **Input cần có:** Video dương/âm gốc (kèm Cohort bổ sung để đủ ≥ 5.0 h sạch), bảng kiểm `runs/audits/week6/validation_gt_review_worksheet.csv`, `validation_negative_review_manifest.csv`, `datasets/vn_dataset/split_manifest.csv`.
- **File/artifact cần đọc:** `data/ground_truth/events.jsonl`, `data/video_dataset_list.csv`, `data/negative_videos_manifest.json`, `data/vn_pos_exact_duplicates.csv`, `data/vn_pos_scene_review_required.csv`.
- **Hành động ngoài phạm vi read-only:** (1) Đối chiếu & khóa mapping `POS_07/08/17/18` đúng file `.avi`; (2) Hai reviewer độc lập ký `annotator_01`/`annotator_02` cho ≥20 video dương (đủ `5/5` Val); (3) Xem & xác nhận ≥ 5.0 h video âm sạch đã kiểm tra EOF bằng `ffprobe`/`ffmpeg` decode toàn luồng; (4) Kiểm tra chéo ≥ 10% khung VN (`≥312` ảnh) có Reviewer ID + log agreement; (5) Xử lý trùng `VN_POS_50/51` và tái phân cụm `SCENE_0cb59466783f80a1` không cắt split; (6) Chạy lại `validate_week6_gate.py`.
- **Lệnh thực hiện đề xuất:**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/validate_week6_gate.py --gt-worksheet runs/audits/week6/validation_gt_review_worksheet.csv --events-jsonl data/ground_truth/events.jsonl --neg-manifest runs/audits/week6/validation_negative_review_manifest.csv --split-manifest datasets/vn_dataset/split_manifest.csv --far-recon runs/audits/week6/far_exposure_reconciliation.json --output-dir runs/audits/week6
  ```
- **Test cần chạy:** `pytest -v tests/test_validation_gate.py tests/test_week6_gate_fail_closed.py tests/test_week6_cohort.py`
- **Bằng chứng đầu ra:** `validation_gate_result.json` với `phase_3_eligible: true`, `admissible_far_exposure_hours >= 5.0`, `positive_events_agreed >= 5`, `cross_review_10_percent == VERIFIED`, SHA-256 mọi manifest.
- **Điều kiện nghiệm thu:** Gate trả về `PASS` / `phase_3_eligible = true` mà không sửa/nới bất kỳ rule fail-closed nào.
- **Phụ thuộc:** P0.1.
- **Rủi ro nếu chưa hoàn thành:** Toàn bộ MT3 và Week 6 Ablation tiếp tục bị khóa vĩnh viễn (`BLOCKED`).

---

### Giai đoạn P1 — Thực nghiệm & Kỹ thuật (Chạy song song P1.1, P1.3, P1.4, P1.5; P1.2 chạy ngay sau P0.2)

#### Task P1.1 — Hoàn tất MT2 (Đủ ≥4 kiến trúc × 3 seed + B1/B2 raw evidence)
- **Người/Agent phụ trách:** Lê Minh Thiên (chủ nhiệm mô hình) + ML Training Agent (trên máy GPU).
- **Input cần có:** Tập D-Fire chuẩn hóa (giữ nguyên split gốc, kèm SHA-256 `data_dfire.yaml`).
- **File/artifact cần đọc:** `scripts/train_benchmarks.py`, `baselines/evaluate_b1.py`, `baselines/train_b2.py`, `baselines/evaluate_b2.py`, `runs/detect/runs/benchmarks/*`.
- **Hành động ngoài phạm vi read-only:** Huấn luyện bổ sung `yolo11n` (`seed=42`), và ≥2 kiến trúc mới (`yolov8s`, `yolo11s`, `rtdetr-l` / `rtdetr-r18`) với 3 seed `[42, 123, 456]`, `imgsz=640`, `epochs=50`; chạy đánh giá chuẩn hóa xuất per-class `FIRE`/`SMOKE` mAP50, mAP50-95, P, R, FPS và checkpoint SHA-256; chạy lại B1 & B2 lưu raw JSON/CSV + log + checkpoint SHA.
- **Lệnh thực hiện đề xuất:**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/train_benchmarks.py --models yolo11n --seeds 42 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/train_benchmarks.py --models yolov8s yolo11s rtdetr-l --seeds 42 123 456 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
  D:\DACN_NCKH\.venv\Scripts\python.exe baselines/evaluate_b1.py
  D:\DACN_NCKH\.venv\Scripts\python.exe baselines/evaluate_b2.py
  ```
- **Test cần chạy:** Script kiểm tra parity/schema bảng MT2 + `pytest -v tests/test_detector_accounting.py`
- **Bằng chứng đầu ra:** `results.csv`, `args.yaml`, `best.pt` (kèm SHA-256), bảng tổng hợp `mean ± std` + per-class FIRE/SMOKE + FPS, raw JSON/log B1 & B2 (exit code `0`).
- **Điều kiện nghiệm thu:** ≥4 kiến trúc detector khác nhau × 3 seed có raw metrics truy xuất, `mAP@0.5 ≥ 0.75` trên D-Fire, tách rõ classification (B2) vs detection (YOLO/RT-DETR).
- **Phụ thuộc:** Độc lập với P0.2 (chạy ngay được).
- **Rủi ro nếu chưa hoàn thành:** Không đạt tiêu chí MT2 đề cương (`≥4` bộ phát hiện + 2 baseline).

#### Task P1.2 — Chạy MT3 + Week 6 Ablation trên Validation đã xác minh & Khóa OP OFFICIAL
- **Người/Agent phụ trách:** Mai Quốc Việt + Research Agent (**CHỈ CHẠY SAU KHI P0.2 ĐẠT `phase_3_eligible=true`**).
- **Input cần có:** `validation_gate_result.json` (`phase_3_eligible=true`), M0 checkpoint (`f3631798...`), `configs/research/week6_experiment_plan.json`, `configs/experiments/week6_protocol.yaml`.
- **File/artifact cần đọc:** `scripts/run_week6_ablation.py`, `src/temporal_verifier.py`, `src/event_eval.py`.
- **Hành động ngoài phạm vi read-only:** Chạy đầy đủ lưới ablation (`imgsz`, `conf`, `K/N`, `Day/Night`, `feature_threshold`, `ROI/cooldown`) **duy nhất trên split `val`**; chọn & đóng băng `operating_point.json` + `config_sha256` trước khi mở đánh giá Independent Test.
- **Lệnh thực hiện đề xuất:**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/run_week6_ablation.py --plan configs/research/week6_experiment_plan.json --protocol configs/experiments/week6_protocol.yaml --split val --output-dir runs/benchmarks/week6_ablation
  ```
- **Test cần chạy:** `pytest -v tests/test_week6_ablation_execution_guard.py tests/test_week6_event_metrics.py tests/test_temporal_verifier.py`
- **Bằng chứng đầu ra:** `week6_ablation_results.csv` (mọi biến thể có số liệu thực, không dry-run), raw JSONL logs, `operating_point_official.json` + SHA-256 khóa trước timestamp chạy Test.
- **Điều kiện nghiệm thu:** FAR giảm ≥ 50% (tính trên `exposure ≥ 5.0 h`), Event Recall giảm ≤ 5 pp, Mean Delay ≤ 10 s.
- **Phụ thuộc:** **Bắt buộc P0.2 PASS**.
- **Rủi ro nếu chưa hoàn thành:** Chạy trước P0.2 làm vô hiệu hóa tính khoa học toàn bộ thí nghiệm MT3/Ablation.

#### Task P1.3 — Khắc phục & chạy MT4 đủ 3 chiến lược × 3 seed
- **Người/Agent phụ trách:** Lê Minh Thiên + ML Training Agent (trên GPU).
- **Input cần có:** M0 baseline `yolov8n_seed42/weights/best.pt` (`f3631798...`), tập VN đã sạch trùng/rò rỉ cảnh (từ P0.2), tập D-Fire gốc.
- **File/artifact cần đọc:** `src/domain_adaptation/prepare_replay_data.py`, `src/domain_adaptation/train_da.py`, `src/domain_adaptation/eval_da.py`, `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.json`.
- **Hành động ngoài phạm vi read-only:** Tinh chỉnh siêu tham số huấn luyện trên Validation (LR thấp hơn / cosine decay / warmup / kiểm tra tỷ lệ replay 20% thực tế từng epoch, khóa BN buffers khi freeze backbone), chạy đủ 3 chiến lược × 3 seed (`42, 123, 456`) trên GPU, sau đó đánh giá 1 lần duy nhất trên Independent Test; **báo cáo trung thực cả nếu không đạt ngưỡng**.
- **Lệnh thực hiện đề xuất:**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe src/domain_adaptation/train_da.py --weights runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt --epochs 30 --batch 8 --imgsz 640 --output-dir runs/domain_adaptation_v2
  D:\DACN_NCKH\.venv\Scripts\python.exe src/domain_adaptation/eval_da.py --baseline runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt --da-full runs/domain_adaptation_v2/da_full.pt --da-freeze runs/domain_adaptation_v2/da_freeze.pt --da-replay runs/domain_adaptation_v2/da_replay.pt --vn-yaml data_vn.yaml --dfire-yaml data_dfire.yaml
  ```
- **Test cần chạy:** `pytest -v tests/test_domain_adaptation.py`
- **Bằng chứng đầu ra:** `training_receipt.json` (gắn `git_sha`, `seed`, `freeze_hash_before/after`, `replay_ratio_actual`), `comparison.json` `mean ± std` (Val & Test), SHA-256 checkpoints.
- **Điều kiện nghiệm thu:** Chiến lược tốt nhất đạt VN `mAP@0.5` ≥ `+5 pp` và D-Fire giảm ≤ `2 pp` (hoặc báo cáo trung thực `FAIL` ngưỡng kèm phân tích nguyên nhân nếu dữ liệu giới hạn).
- **Phụ thuộc:** P0.2 (làm sạch VN split).
- **Rủi ro nếu chưa hoàn thành:** Kết quả MT4 hiện đang ở trạng thái `FAIL` (`+1.58 pp` / `-3.05 pp`, 1 seed).

#### Task P1.4 — Hoàn tất Model Export (ONNX, OpenVINO, TensorRT FP16) & Parity trên Clean SHA
- **Người/Agent phụ trách:** Mai Quốc Việt + MLOps Agent (máy GPU có TensorRT).
- **Input cần có:** M0 `best.pt` (`f3631798...`), môi trường cài `onnx`, `onnxruntime`, `openvino`, `tensorrt` (+ `trtexec`).
- **File/artifact cần đọc:** `scripts/export_and_benchmark_models.py`, `scripts/export_verified_onnx.py`, `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json`.
- **Hành động ngoài phạm vi read-only:** Xuất & kiểm tra tách biệt 5 bước (Export → Load → Inference → Parity → Benchmark) cho ONNX CPU/GPU, OpenVINO CPU, TensorRT FP16; chứng minh không fallback âm thầm sang PyTorch; lưu `export_manifest.json` + `parity_results.csv` + SHA-256 vào commit.
- **Lệnh thực hiện đề xuất:**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/export_and_benchmark_models.py --output-dir runs/benchmarks/week6_export_benchmarks --warmup 50 --frames 200 --imgsz 640
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/export_verified_onnx.py --export --weights runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt
  ```
- **Test cần chạy:** `pytest -v tests/test_onnx_cpu_backend.py tests/test_week6_model_inputs.py`
- **Bằng chứng đầu ra:** `week6_export_manifest.json`, `week6_model_parity_results.csv`, log provider thực tế (`CPUExecutionProvider` / `CUDAExecutionProvider` / `OpenVINO CPU` / `TensorRT`), SHA-256 từng model.
- **Điều kiện nghiệm thu:** Đủ ONNX, OpenVINO, TensorRT FP16; parity IoU ≥ 0.99 (FP32) / đạt chuẩn FP16; không fallback âm thầm.
- **Phụ thuộc:** Môi trường có TensorRT.
- **Rủi ro nếu chưa hoàn thành:** Thiếu TensorRT FP16 theo yêu cầu Tuần 6 / bước 6 đề cương.

#### Task P1.5 — Hoàn tất Error Analysis (≥50 lỗi con người xác minh)
- **Người/Agent phụ trách:** Mai Quốc Việt & Lê Minh Thiên (review) + Engineering Agent (sửa trích xuất frame PTS).
- **Input cần có:** `runs/week6_m0_error_catalog_20261206_ebf22804/error_cases_catalog_m0.csv`, video gốc.
- **File/artifact cần đọc:** `scripts/build_week6_failure_catalog.py`, `runs/week6_m0_error_catalog_20261206_ebf22804/human_review_instructions.md`.
- **Hành động ngoài phạm vi read-only:** (1) Tái trích xuất `14/60` ảnh bị trôi timestamp bằng decode chính xác theo PTS (tránh `-ss` keyframe seek trước `-i`); (2) Bổ sung ứng viên lỗi từ tập Validation để tránh lệch 40/60 tập Train; (3) Con người duyệt & ký xác minh ≥ 50 ca (FP/FN/ambiguous, smoke/fire confusion, low-light, reflection, fog/dust, camera movement).
- **Lệnh thực hiện đề xuất:**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/build_week6_failure_catalog.py --source-queue runs/week6_provenance_reconciliation_20261206_ebf22804/human_review_queue.csv --dataset-manifest data/video_dataset_list.csv --output-csv data/error_cases_catalog_verified.csv
  ```
- **Test cần chạy:** `pytest -v tests/test_week6_infrastructure.py`
- **Bằng chứng đầu ra:** `data/error_cases_catalog_verified.csv` với ≥ 50 dòng `status == VERIFIED`, đủ `reviewer_id`, `timestamp_pts`, `checkpoint_sha256`, `evidence_image_sha256`.
- **Điều kiện nghiệm thu:** `verified_count >= 50` do con người xác minh, `0` lỗi trôi mốc thời gian.
- **Phụ thuộc:** Độc lập (làm song song P0.2).
- **Rủi ro nếu chưa hoàn thành:** Không đạt Mốc kiểm tra 2 của Tuần 6 (`≥ 50 lỗi`).

#### Task P1.6 — Hợp nhất V2.3, Benchmark MT5 trên Clean SHA (kèm RTSP vật lý & Telegram) & Full Regression
- **Người/Agent phụ trách:** Mai Quốc Việt + Engineering Agent.
- **Input cần có:** `origin/optimization/firewatch-v2` (`fbd11dbe`), ONNX/OpenVINO/TensorRT artifacts từ P1.4, camera RTSP vật lý (nếu có) & Telegram Bot token (local `.env`, không commit secret).
- **File/artifact cần đọc:** `deliverables/week8/validation/PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json`, `scripts/collect_telegram_receipt.py`, `scripts/verify_telegram_receipt.py`.
- **Hành động ngoài phạm vi read-only:** Hợp nhất V2.3 lên `main` sau P0.1; chạy benchmark 1/2/4 camera (GPU `imgsz=640` + ONNX/OpenVINO CPU) trên clean SHA (không dirty diff); chạy kiểm thử camera RTSP vật lý (tách rõ bảng với synthetic RTSP); chạy thu thập `TELEGRAM_RECEIPT.json` đo độ trễ thực tế đến điện thoại `≤ 5 s`; chạy **full pytest regression** trên clean HEAD.
- **Lệnh thực hiện đề xuất:**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe -m pytest -ra --durations=20 -m "not hardware and not external_service and not stability"
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/collect_telegram_receipt.py
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/verify_telegram_receipt.py
  ```
- **Test cần chạy:** Full pytest suite + targeted hardware/RTSP suite trên clean SHA.
- **Bằng chứng đầu ra:** `REGRESSION_CLEAN_MAIN.json` (`0 failed`, exit `0`, raw log SHA-256), `MT5_CLEAN_BENCHMARK.json`, `TELEGRAM_RECEIPT.json` (`phone_received_latency_s <= 5.0`).
- **Điều kiện nghiệm thu:** Slowest stream GPU ≥ 15 FPS & CPU ≥ 5 FPS trên clean SHA; 2h soak PASS; full regression `0 failed`; Telegram ảnh điện thoại ≤ 5 s.
- **Phụ thuộc:** P0.1, P1.4.
- **Rủi ro nếu chưa hoàn thành:** MT5 & Regression tiếp tục bị giữ ở `PARTIAL`.

---

### Giai đoạn P2 — Báo cáo nghiệm thu & Tái lập

#### Task P2.1 — Đóng gói Báo cáo Tuần 6, Bảng đối chiếu Đề cương & Limitations
- **Người/Agent phụ trách:** Lê Minh Thiên & Mai Quốc Việt.
- **Input cần có:** Toàn bộ raw JSON/CSV/logs đã commit từ P0 & P1.
- **File/artifact cần đọc:** `DeCuong_NCKH_PhatHienChay_Camera.docx`, `deliverables/week8/EVIDENCE_REGISTRY.json`, `deliverables/week8/validation/FINAL_RELEASE_GATE.json`.
- **Hành động ngoài phạm vi read-only:** Sinh lại bảng metrics MT1–MT5, báo cáo phân tích ≥50 lỗi, báo cáo ablation (chỉ từ Val đã xác minh), manifest tái lập (`git_sha`, `dataset_sha256`, `checkpoint_sha256`, `config_sha256`, `command`, `exit_code`), và mục Limitations trung thực (ghi rõ mọi hạn chế còn lại).
- **Lệnh thực hiện đề xuất:**
  ```powershell
  D:\DACN_NCKH\.venv\Scripts\python.exe scripts/validate_week6_gate.py --output-dir runs/audits/week6
  ```
- **Test cần chạy:** Full regression cuối trước khi gắn tag nghiệm thu (`pytest -ra -m "not hardware and not external_service and not stability"`).
- **Bằng chứng đầu ra:** Báo cáo nghiệm thu Tuần 6 gắn 100% mã SHA-256 & clean commit SHA, đối khớp 1-1 với raw artifacts.
- **Điều kiện nghiệm thu:** Mọi con số trong báo cáo trùng khớp tuyệt đối với raw artifact đã commit; 0 xung đột giữa Markdown và JSON/CSV.
- **Phụ thuộc:** P0.2, P1.1–P1.6.
- **Rủi ro nếu chưa hoàn thành:** Mâu thuẫn báo cáo — bằng chứng khiến hội đồng bác bỏ nghiệm thu.

---

## 11. Lệnh chạy/test đề xuất (Tóm tắt lệnh xác minh chính)

```powershell
# 1. Xác minh Scientific Gate (sau khi hoàn tất human review MT1)
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/validate_week6_gate.py --output-dir runs/audits/week6

# 2. Regression Gate & Fail-closed P0 (trên nhánh đã tích hợp bản cứng)
D:\DACN_NCKH\.venv\Scripts\python.exe -m pytest -v -rs tests/test_week6_gate_fail_closed.py tests/test_sec_f1_windows_reparse_and_invariants.py tests/test_week6_manifest_hash_parity.py tests/test_validation_gate.py

# 3. Full regression (trên clean commit SHA)
D:\DACN_NCKH\.venv\Scripts\python.exe -m pytest -ra --durations=20 -m "not hardware and not external_service and not stability"

# 4. Bổ sung MT2 còn thiếu (máy GPU)
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/train_benchmarks.py --models yolo11n --seeds 42 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/train_benchmarks.py --models yolov8s yolo11s rtdetr-l --seeds 42 123 456 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16

# 5. Ablation Tuần 6 (CHỈ CHẠY KHI phase_3_eligible == true)
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/run_week6_ablation.py --plan configs/research/week6_experiment_plan.json --protocol configs/experiments/week6_protocol.yaml --split val --output-dir runs/benchmarks/week6_ablation

# 6. Export & Parity đa backend (ONNX / OpenVINO / TensorRT)
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/export_and_benchmark_models.py --output-dir runs/benchmarks/week6_export_benchmarks --warmup 50 --frames 200 --imgsz 640
```

---

## 12. Điều kiện để được nghiệm thu Tuần 6

Dự án chỉ được công nhận **PASS nghiệm thu Tuần 6** khi thỏa mãn **đồng thời** tất cả điều kiện sau trên một **clean commit SHA** thống nhất của `main`:
1. `scripts/validate_week6_gate.py` bản fail-closed trên `main` trả về `phase_3_eligible = true` (`≥ 20` video dương xác minh gồm `5/5` Val, `≥ 5.0 h` âm tính sạch đã xác minh, `≥ 10%` cross-review VN, `0` rò rỉ split).
2. **MT2:** ≥ 4 kiến trúc detector khác nhau × 3 seed (`mean ± std`, `mAP@0.5 ≥ 0.75`) + raw evidence cho B1 & B2.
3. **MT3 & Ablation:** Chạy thật trên tập Validation đã khóa Gate, đạt FAR giảm ≥ 50%, Event Recall giảm ≤ 5 pp, Mean Delay ≤ 10 s, có bằng chứng khóa OP `OFFICIAL` trước Test.
4. **MT4:** Đủ 3 chiến lược × 3 seed có raw receipt, đạt `+≥ 5 pp` VN & quên `≤ 2 pp` D-Fire (hoặc ghi nhận trung thực giới hạn nếu không đạt sau tối ưu hợp lệ).
5. **Export & MT5:** Đủ ONNX, OpenVINO, TensorRT FP16 có parity + benchmark; slowest stream GPU ≥ 15 FPS, CPU ≥ 5 FPS; soak ≥ 2h; phân rõ phạm vi RTSP vật lý vs giả lập; Telegram ảnh ≤ 5 s (hoặc văn bản đồng ý giới hạn của GVHD).
6. **Error Analysis:** `≥ 50` lỗi có xác minh con người (Reviewer ID + PTS chính xác + checkpoint SHA).
7. **Regression & Provenance:** Full regression `0 failed` trên clean `main`, mọi báo cáo khớp 100% raw artifacts.

---

## 13. Kết luận cuối cùng

### Trạng thái tổng thể Tuần 6: **`BLOCKED`**

- **Tuần 6 đã hoàn thành chưa?**  
  **CHƯA (`BLOCKED` / `NOT COMPLETE`).** Trong 10 hạng mục nghiệm thu, có **0/10** đạt `VERIFIED`/`PASS`, **4/10** `PARTIAL` (`MT2`, `MT5`, `Export`, `Regression`), **1/10** `FAIL` (`MT4`), và **5/10** `BLOCKED`/`NOT_RUN` (`MT1`, `MT3`, `Ablation`, `Error Analysis`, `Scientific Gate`).

- **Những tiêu chí nào đã đạt bằng chứng?**  
  - Kiến trúc pipeline đa luồng end-to-end (`IMPLEMENTED` + `TESTED`).
  - `YOLOv8n` 3 seed (`0.7651 ± 0.0026`) và `YOLO11n` 2 seed (`0.7629 ± 0.0004`) vượt `mAP@0.5 ≥ 0.75` trên D-Fire (đã commit trên `3f9ee7d8`).
  - Benchmark RTSP giả lập MediaMTX 4-cam GPU/ONNX CPU, Docker ONNX CPU staging, 2h soak (`21.04 FPS`, SQLite `ok`) và tối ưu V2.3 trên nhánh `optimization/firewatch-v2` (`fbd11dbe`).
  - Parity cục bộ `48/48` frame cho ONNX FP32 & OpenVINO CPU FP32 từ M0 `f3631798...` (nhưng chưa commit vào `main`).
  - Broad pytest (exclude `hardware`/`external_service`/`stability`) PASS trên `1805836e` (`816 passed`) và `fbd11dbe` (`840 passed`).

- **Những tiêu chí nào chưa đạt?**  
  - **MT1:** thiếu `5.0 h` âm tính verified (`0.0 h` hiện tại), thiếu `16` video dương & `5/5` Val dương consensus, sai mapping `POS_07/08/17/18`, thiếu cross-review 10% VN và rà soát trùng/rò rỉ cảnh.
  - **MT2:** thiếu `yolo11n_seed42`, thiếu ≥2 kiến trúc (`YOLOv8s`/`YOLO11s`/`RT-DETR`), thiếu raw evidence B1/B2.
  - **MT3 & Ablation:** `BLOCKED` / `NOT_RUN`, `FAR = UNDEFINED`, OP vẫn `PROVISIONAL`.
  - **MT4:** `FAIL` ngưỡng trên GPU pilot 1 seed (`+1.58 pp < +5 pp`, quên `3.05 pp > 2 pp`), chưa có 3 seed & Test độc lập.
  - **Export & MT5:** thiếu TensorRT FP16, chưa commit parity lên `main`, ONNX 416 ngoài repo, thiếu RTSP vật lý & Telegram phone receipt ≤ 5 s.
  - **Error Analysis:** `0 / 50` lỗi được con người xác minh (`14/60` ảnh trôi timestamp).
  - **Regression & Reproducibility:** phân mảnh 5 nhánh, `origin/main` chưa tích hợp bản Gate fail-closed & bộ test P0.

- **Điều gì đang chặn nghiệm thu?**  
  Blocker cốt lõi là **Scientific Gate = `BLOCKED` (`phase_3_eligible = false`)** do chưa hoàn tất xác minh dữ liệu con người (MT1), kết hợp với **Error Analysis `0/50` verified**, **MT2 thiếu kiến trúc/seed**, **MT4 `FAIL` ngưỡng**, **TensorRT `BLOCKED_ENVIRONMENT`**, và **lỗi fail-open P0 trên `origin/main`** chưa được hợp nhất bản vá.

- **Cần ai thực hiện việc gì tiếp theo?**  
  - **Mai Quốc Việt & Lê Minh Thiên (con người — ưu tiên cao nhất P0):** trực tiếp duyệt & ký đồng thuận MT1 (sửa mapping `POS_07/08/17/18`, duyệt ≥20 video dương gồm `5/5` Val, duyệt ≥5.0 h video âm sạch, kiểm tra chéo ≥10% VN & loại rò rỉ cảnh) và xác minh ≥50 ca lỗi Error Analysis.
  - **Lê Minh Thiên (+ máy GPU — P1):** huấn luyện bổ sung `yolo11n_seed42` + ≥2 kiến trúc MT2 đủ 3 seed, xuất raw metrics B1/B2, tinh chỉnh và chạy MT4 đủ 3 seed.
  - **Mai Quốc Việt (+ Engineering/MLOps — P0/P1):** hợp nhất bản cứng `validate_week6_gate.py` + test P0 + V2.3 lên `main`, cài TensorRT xuất & kiểm chứng parity/FPS, chạy MT3 + Week 6 Ablation **sau khi Gate mở**, đo RTSP vật lý + Telegram phone receipt và chạy full regression sạch trên clean `main`.
