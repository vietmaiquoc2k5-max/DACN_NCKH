# FIREWATCH — FULL AUDIT NGHIỆM THU TUẦN 6 (READ-ONLY)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Thời điểm kiểm toán:** `2026-12-07T22:53+07:00`
- **Chế độ kiểm toán:** STRICT READ-ONLY AUDIT (không chỉnh sửa mã nguồn, không chạy thí nghiệm làm thay đổi dữ liệu nghiên cứu, không nâng trạng thái `BLOCKED`/`PENDING` thành `PASS`, không dùng báo cáo Markdown thay cho raw evidence).
- **Tài liệu đề cương đối chiếu trực tiếp:** `DeCuong_NCKH_PhatHienChay_Camera.docx` (`254` đoạn văn; MT1–MT5, Tuần 6 tại `P166–P167`, 3-seed `mean ± std` tại `P120`, kiểm tra chéo 10% tại `P138`).

---

## 1. Repository và HEAD mới nhất (Git Preflight)

- **Active local HEAD lúc kiểm toán:** nhánh `sync/fix4-all-files-20261207` @ `e44d85e46a36de2374e3b872f5c54e8142ded856` (`git status --short` sạch `""`, 1 worktree duy nhất `D:\DACN_NCKH`).
- **Remote HEADs xác minh trực tiếp qua `git ls-remote --heads origin` (exit code `0`):**

| Nhánh | Remote / Local | HEAD SHA | Ghi chú / Quan hệ với `origin/main` |
|---|---|---|---|
| `origin/main` | Remote | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `2026-12-07T16:54:58+07:00` — Merge PR #7 (`week8/docker-acceptance-20261207`). Khác hoàn toàn snapshot cũ `59ad331b...`. |
| `origin/optimization/firewatch-v2` | Remote | `fbd11dbe00dca1caec70f87b232963637e5321f3` | `2026-12-07T20:39:12+07:00` — Đi trước `origin/main` **+11 commits** (V2 / V2.1 / V2.2 / V2.3 runtime & RTSP benchmark). |
| `origin/sync/fix4-all-files-20261207` | Remote + Local | `e44d85e46a36de2374e3b872f5c54e8142ded856` | Đi trước `origin/main` **+1 commit** (`114` file non-conflicting từ `fix-4`, gồm `scripts/validate_week6_gate.py` bản cứng `1.850` dòng). |
| `origin/audit/week6-human-review-20261206` | Remote | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `+1` / `-9` so với `origin/main` (tách từ `a829ced6`, chứa 13 file gói blind review M0 & Gate blockers). |
| `origin/publish/week6-hardening` | Remote | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | Nhánh RC/hardening đã được ghép tiền thân vào `main` qua `a00f0eae`. |
| `origin/release/week6-engineering-selective` | Remote | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | Nhánh engineering selective cũ. |
| `fix-4` | **Chỉ có Local (KHÔNG tồn tại trên `origin`)** | `ac2ad282caa8b79a755cd6994070ce93821b2e95` | Merge-base với `origin/main` = `0275afeb5456428fe88ea9ca71021404f7ad8a67`. `origin/main` có **67 commits** chưa có trên `fix-4`; `fix-4` có **9 commits** riêng chưa có trên `origin/main`. Bị GitHub chặn push (`GH001`) vì commit `49e62b2e` chứa 6 file video `154–190 MB` vượt ngưỡng `100 MB`. |

---

## 2. Branch và Commit đã kiểm tra

- Đã đọc trực tiếp đối tượng Git (`git show`, `git ls-tree`, `git diff --name-status`, `git log`) trên 5 đầu nhánh:
  - `origin/main` (`3f9ee7d8`)
  - `sync/fix4-all-files-20261207` (`e44d85e4`)
  - `fix-4` local (`ac2ad282`)
  - `origin/optimization/firewatch-v2` (`fbd11dbe`)
  - `origin/audit/week6-human-review-20261206` (`e1a48f2a`)
- Đã đối chiếu thêm các artifact cục bộ chưa track trong `runs/` (ghi rõ `LOCAL_ONLY`, không gộp với `TRACKED_IN_GIT`).

---

## 3. Commit chứa Implementation và Artifact nghiệm thu Tuần 6

Implementation Tuần 6 **bị phân mảnh qua 4 nhánh không đồng nhất**, chưa có nhánh nào hội tụ đầy đủ:

1. **Chuỗi commit trên `fix-4` (local-only, cơ sở Tuần 6):**
   - `5ba7f4b5`: `scripts/validate_week6_gate.py` bản đầu (`921` dòng — **còn 2 lỗi fail-open P0**) và pipeline nạp video âm tính.
   - `e26ae167`, `49e62b2e`, `93cecfe6`, `73c60ce6`, `cbb0ad36`, `1589253b`: Cohort 12 decode audit, FFmpeg audit, tài liệu review.
   - `0275afeb`: `feat(firewatch): publish safe week 6 engineering checkpoint` (merge-base chung giữa `main` và `fix-4`).
   - `ebf22804`: `feat(week6): add cohort preflight, event metrics, and model input checks` (chưa có trên `main`).
   - `13ae2abc`: gói human-review & blocker package (trùng nội dung với `e1a48f2a` trên nhánh `audit`).
   - `ac2ad282`: 121 file audits, scripts, tests, và `scripts/validate_week6_gate.py` bản fail-closed `1.850` dòng (`blob fbb40d34d81e`).
2. **Trên `sync/fix4-all-files-20261207` (`e44d85e4`):** đưa `114` file non-conflicting từ `ac2ad282` lên nền `3f9ee7d8` (bao gồm `validate_week6_gate.py` `1.850` dòng, `test_week6_gate_fail_closed.py`, `test_sec_f1_windows_reparse_and_invariants.py`, `test_week6_manifest_hash_parity.py`). **Chưa merge vào `main`**.
3. **Trên `origin/main` (`3f9ee7d8`):** chứa `deliverables/week8/validation/*` (`10968569`, `b9c6a2e0`, `1805836e`, `3be7c07d`, PR #6/#7) gồm recovered MT4/MT5 receipts, Docker ONNX CPU staging/benchmark receipts, và `FINAL_RELEASE_GATE.json`, nhưng **vẫn giữ bản `validate_week6_gate.py` cũ (`921` dòng, `blob a0ab6f991d80`)**.
4. **Trên `origin/optimization/firewatch-v2` (`fbd11dbe`):** chứa tối ưu hóa runtime V2/V2.1/V2.2/V2.3 (`a7a4d83a` → `fbd11dbe`) và bộ benchmark RTSP 1/4/9 camera (`PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json`). **Chưa merge vào `main`**.

---

## 4. Danh sách file code liên quan (Kiểm tra tích hợp chuỗi xử lý)

Chuỗi tích hợp cốt lõi `Camera → Detector → Tracker → TemporalVerifier → Event → Database → Alert → Dashboard` đều **tồn tại (`IMPLEMENTED`)** trên `origin/main` (`3f9ee7d8`):

- Core pipeline: `src/camera_manager.py` (`main` blob `d6764cdfe1`), `src/detector.py` (`3ac5e245e6`), `src/bytetrack_adapter.py` (`27ab800f76`), `src/temporal_verifier.py` (`e22558d61d`), `src/database.py` (`429fc63cd7`), `src/alert_manager.py` (`8dcd530b56`), `src/telegram_alerts.py` (`0962100f28`), `web_app.py` (`50a909094a`), `src/week7_api.py` (`43b952412e`).
- Baselines & Domain Adaptation: `baselines/baseline_b1.py`, `baselines/baseline_b2_mobilenet.py`, `scripts/train_benchmarks.py`, `src/domain_adaptation/train_da.py`, `src/domain_adaptation/eval_da.py`, `src/domain_adaptation/prepare_replay_data.py`.
- Week 6 Gate, Ablation, Export & Benchmark scripts: `scripts/validate_week6_gate.py` (khác biệt nghiêm trọng giữa `main` `921` dòng vs `sync`/`fix-4` `1.850` dòng), `scripts/run_week6_ablation.py`, `scripts/export_and_benchmark_models.py`, `scripts/export_verified_onnx.py` (có trên `main`, thiếu trên `fix-4`), `scripts/benchmark_week6_runtime.py`, `scripts/build_week6_failure_catalog.py` (có trên `fix-4`/`sync`, chưa có trên `main`).

---

## 5. Danh sách Artifact thực tế & Provenance (Phân loại nguồn gốc)

| Phân loại | Đường dẫn & Commit / Vị trí | Nội dung xác minh & SHA-256 |
|---|---|---|
| **TRACKED (`origin/main` `3f9ee7d8`)** | `deliverables/week8/validation/FINAL_RELEASE_GATE.json` | `scientific_acceptance: BLOCKED`, `phase_3_eligible: false`, `operating_point: PROVISIONAL`, `official_far: null`, `MT1=PARTIAL`, `MT2=PARTIAL`, `MT3=BLOCKED`, `MT4=PARTIAL_PILOT_BELOW_THRESHOLD`, `MT5=PARTIAL`. |
| **TRACKED (`origin/main` `3f9ee7d8`)** | `deliverables/week8/validation/recovered/scientific_provenance_summary.json` | Tổng hợp MT1/MT3/MT4 từ các receipt local (MT1 `0.0 h` negative verified; MT3 `BLOCKED`; MT4 CPU `freeze_backbone` `seed=42` hoàn tất 30 ep, `full_finetune` chỉ `10/30` ep, không có `replay_20`). |
| **TRACKED (`origin/main` `3f9ee7d8`)** | `deliverables/week8/validation/recovered/mt5/{bench_gpu_final.json,bench_onnx_cpu_final.json,soak_7200.json}`, `deliverables/week8/validation/DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json` | Benchmark RTSP giả lập MediaMTX (`b8309c89` + dirty diff `29ec79eb...`; checkpoint `best.pt` SHA `b91633799ceb052c...`; ONNX 416 SHA `4b8db0e59711ae64...`). |
| **TRACKED (`origin/main` `3f9ee7d8`)** | `deliverables/week8/validation/FINAL_RC_REGRESSION_RECEIPT.json`, `deliverables/week8/validation/RC_FULL_REGRESSION_RESULTS.json` | Targeted `59 passed / 1 skipped` (exit 0); Broad `816 passed / 5 skipped / 4 deselected` (exit 0) tại `1805836e`; RC full tại `7d6cb0ac` bị `1 failed / 740 passed` (exit 1). |
| **TRACKED (`optimization/firewatch-v2` `fbd11dbe`)** | `deliverables/week8/validation/PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json`, `v2_3_evidence/{targeted,broad,benchmark-console}.log` | RTSP 30 FPS giả lập 1/4/9 cam; Targeted `27 passed`; Broad `840 passed, 5 skipped, 4 deselected`. **Chưa merge vào `main`**. |
| **TRACKED (`audit` `e1a48f2a` & `fix-4` `13ae2abc`)** | Gói 13 file blind review (`WEEK6_HUMAN_REVIEW_EXECUTION_PACK.md`, `WEEK6_M0_ERROR_CATALOG_REBUILD.md`, v.v.) | Xác nhận `60` ứng viên lỗi M0 (`f3631798...`), `0/60` reviewed, `0/60` verified. **Chưa merge vào `main`**. |
| **LOCAL_ONLY (Không track trong Git)** | `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.json` | Kết quả MT4 GPU pilot `seed=42` cho cả 3 chiến lược (`strategy_c_best.pt` SHA `356a288f045dcc3d...`). **Tất cả 3 chiến lược không đạt chỉ tiêu MT4**. |
| **LOCAL_ONLY (Không track trong Git)** | `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json`, `runs/week6_windows_closure_20261206_ebf22804/benchmark/windows_benchmark_summary.json` | Export & parity ONNX FP32 (`m0_fp32_b1_fresh.onnx` SHA `ba08172a...`) và OpenVINO CPU FP32 (`m0_fp32_b1.xml` SHA `3c6da38c...`) từ `yolov8n_seed42/weights/best.pt` (`f3631798...`); TensorRT/ORT-CUDA/OpenVINO-GPU `BLOCKED_ENVIRONMENT`. |
| **LOCAL_ONLY (Không track trong Git)** | `runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_ablation_results.csv`, `runs/week6_m0_error_catalog_20261206_ebf22804/provenance_summary.json` | 6 biến thể ablation đều `NOT_RUN`; 60 ứng viên lỗi M0 trích xuất nhưng `0` verified. |
| **EXTERNAL / PRIVATE ARCHIVE (Ngoài repo)** | `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1\firewatch-best-416.onnx` | SHA `4b8db0e59711ae64...`; `onnx_drive_uploaded: false`, `onnx_cross_machine_verified: false` (`FINAL_RELEASE_GATE.json`). |

---

## 6. Acceptance Matrix (MT1–MT5 & Các hạng mục Tuần 6)

> Chỉ sử dụng đúng tập trạng thái được phép: `IMPLEMENTED`, `TESTED`, `VERIFIED`, `ACCEPTED`, `PASS`, `PARTIAL`, `FAIL`, `BLOCKED`, `NOT_RUN`, `NOT_VERIFIED`, `PROVISIONAL`.

| Hạng mục | Tiêu chí đề cương | Bằng chứng (Raw artifacts / Commits) | Kết quả thực tế | Trạng thái | Blocker |
|---|---|---|---|---|---|
| **MT1** | D-Fire; ≥20 video dương xác nhận; ≥5h video âm có nhiễu hợp lệ; ≥1.000 frame VN gán nhãn + kiểm tra chéo ≥10%; split theo video; SHA-256 & near-duplicate. | `3f9ee7d8`: `data/ground_truth/events.jsonl`, `data/negative_videos_manifest.json`, `datasets/vn_dataset/split_manifest.csv`, `scientific_provenance_summary.json`; `73034262`: `vn_pos_exact_duplicates.csv`, `vn_pos_scene_review_required.csv`. | D-Fire mirror (`14.122/3.099/4.306`, chưa verify digest OneDrive gốc); VN có `3.121` frame (`143` video, `0` multi-split ID) nhưng `1.160/2.521` chưa review, **`cross_review_10_percent = NOT_VERIFIED`**, trùng byte `VN_POS_50=VN_POS_51` (intra-train), cụm cảnh `SCENE_0cb59466783f80a1` (`80/80 PENDING`) cắt ngang train/val/test; chỉ **`8/24`** video dương `cross_verified` (**`0/5`** Val dương); **`0.0 h / 5.0 h`** video âm được người xác nhận (`79/79 PENDING_HUMAN_REVIEW`; `VN_NEG_10`/`VN_NEG_48` bị cụt stream; Cohort 12 chỉ `1,4023 h`, `0/12` verified). | `BLOCKED` | Thiếu `5.0 h` âm tính đã xác minh; thiếu `16` video dương + `5/5` Val dương consensus; ánh xạ sai `POS_07/08/17/18` (`.mp4` vs `.avi`); chưa có kiểm tra chéo 10% VN & rà soát rò rỉ cảnh. |
| **MT2** | ≥4 detector khác kiến trúc (YOLOv8n/s, YOLO11n/s, RT-DETR-R18) + B1 (màu+chuyển động) + B2 (MobileNetV3); D-Fire `mAP@0.5 ≥ 0.75`; 3 seed độc lập (`mean ± std`); FIRE/SMOKE riêng; FPS & full provenance. | Local `runs/detect/runs/benchmarks/`, `runs/benchmarks/benchmark_train_summary.json`; `3f9ee7d8`: `docs/baseline_b1_report.md`, `docs/baseline_b2_report.md`, `FINAL_RELEASE_GATE.json`. | Chỉ có **2/4 kiến trúc** được huấn luyện thực tế với raw `results.csv` + `best.pt`: `yolov8n` **3 seeds** (`seed42`: `0.76363`, `seed123`: `0.76817`, `seed456`: `0.76362` → `0.7651 ± 0.0026`) và `yolo11n` **chỉ 2 seeds** (`seed123`: `0.76256`, `seed456`: `0.76314`, **thiếu `yolo11n_seed42`**). **Không có raw training/eval của `yolov8s`, `yolo11s`, `RT-DETR-R18`**. `benchmark_train_summary.json` chỉ là `dry_run_success`. B1/B2 chỉ có code & báo cáo Markdown (B2 đánh giá classification trên 200 ảnh, không có raw log/JSON/checkpoint SHA lưu vết). | `PARTIAL` | Thiếu ≥2 kiến trúc detector (`YOLOv8s`/`YOLO11s`/`RT-DETR-R18`), thiếu seed 42 của `YOLO11n`, thiếu raw metrics/checkpoints B1 & B2. |
| **MT3** | TemporalVerifier + ByteTrack; FAR giảm ≥50%; Event Recall giảm ≤5 pp; Mean Delay ≤10 s; chọn & khóa OP trên Validation đã xác minh trước Test. | `3f9ee7d8`: `scientific_provenance_summary.json`, `FINAL_RELEASE_GATE.json`. | Code `TemporalVerifier` + `ByteTrackAdapter` + `event_eval.py` đã cài đặt. Nhưng `gate = BLOCKED`, `phase_3_eligible = false`, `official_far = null`. Mốc lịch sử `conf=0.35, K=3, N=8, feature=0.02, cooldown=5s, gap=2s` (FAR giảm `57.39%` trên `7.2026 h` chưa xác minh, có `3.446 h` nhiễm train; Delay `2.13 s`) vẫn chỉ là **`PROVISIONAL`** (`val_far_eligible = 0.0 h`). | `BLOCKED` | Scientific Gate `BLOCKED` (`0/5` Val dương, `0.0 h` âm tính hợp lệ); không được nâng OP lên `OFFICIAL` hay báo cáo FAR chính thức. |
| **MT4** | 3 chiến lược (Full / Freeze backbone / Freeze+Replay 20% D-Fire); VN `mAP@0.5` tăng ≥+5 pp; D-Fire giảm ≤2 pp; đối chiếu multi-seed & không chỉ kết luận từ 1-seed pilot. | Local `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.json`; `3f9ee7d8`: `scientific_provenance_summary.json` & `recovered/mt4/*`. | **GPU pilot 1 seed (`seed=42`, Validation `201` ảnh):** Baseline VN `0.4772` / D-Fire `0.8388`; (1) `full_finetune`: VN `0.4760` (**`-0.12 pp`**), D-Fire `0.7986` (quên **`4.02 pp`**); (2) `freeze_backbone`: VN `0.4719` (**`-0.54 pp`**), D-Fire `0.8127` (quên **`2.60 pp`**); (3) `replay_20_percent`: VN `0.4930` (**`+1.58 pp` < `+5.0 pp`**), D-Fire `0.8083` (quên **`3.05 pp` > `2.0 pp`**). **CPU run (`execution_20261116`):** chỉ `freeze_backbone` đủ 30 ep (`VN=0.4728`), `full_finetune` dừng `10/30` ep, không có `replay_20`. `selection_status = NOT_SELECTED_REQUIRES_LOCKED_VIDEO_ACCEPTANCE`. Chưa chạy 3 seed và chưa chạy Independent Test (`eligible_test=0`). | `FAIL` | Cả 3 chiến lược **không đạt** cả 2 ngưỡng đề cương (`+1.58 pp < +5 pp` và quên `3.05 pp > 2 pp`), mới chỉ là pilot 1 seed (`seed=42`) trên 585/201 ảnh VN và chưa track raw GPU comparison lên `main`. |
| **MT5** | ≥4 luồng RTSP; GPU ≥15 FPS/luồng; CPU ≥5 FPS/luồng (ONNX/OpenVINO); báo slowest stream, p50/p95, drop/queue, CPU/RAM/GPU/VRAM; cảnh báo ảnh điện thoại ≤5 s; chạy thử ≥2h. | `3f9ee7d8`: `CLOSURE_BENCHMARK_RESULTS.csv`, `soak_7200.json`, `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`; `fbd11dbe`: `PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json`; Local `windows_benchmark_summary.json`. | **RTSP giả lập MediaMTX (`main` `b8309c89`+diff, `imgsz=416`):** 4-cam GPU RTX 3060 FP16 (30 FPS input) đạt slowest `20.74–20.97 FPS` (`p95 15.3–17.8 ms`, VRAM `~433 MiB`, drop `540–555`/60s); 4-cam ONNX CPU đạt slowest `10.66–10.72 FPS` (`p95 26.0–29.0 ms`, drop `1159–1164`/60s); 2h soak (`7200.38 s`, exit `0`) đạt slowest `21.04 FPS`, `0` lỗi H.264, SQLite `ok`. **Docker ONNX CPU (`1805836e`, synthetic `320x240@12FPS`, `imgsz=416`):** slowest `9.73–10.04 FPS`. **V2.3 (`fbd11dbe`, chưa merge `main`):** 4-cam GPU `imgsz=640` slowest `23.91–23.96 FPS`, 4-cam ONNX CPU slowest `14.15–14.80 FPS`, 9-cam GPU `24.00 FPS`, 9-cam ONNX CPU `5.77 FPS`. **Local Windows `imgsz=640` file AVI (RTX 4050):** 4-cam PyTorch CUDA chỉ đạt slowest **`12.70–12.78 FPS`** (`<15 FPS`). **Thiếu:** camera RTSP vật lý (`NOT_VERIFIED`), TensorRT (`BLOCKED_ENVIRONMENT`), cảnh báo Telegram kèm ảnh tới điện thoại ≤5 s (`DEFERRED_BY_USER` / `NOT_VERIFIED`). | `PARTIAL` | Chưa có benchmark camera RTSP vật lý; TensorRT `BLOCKED_ENVIRONMENT`; benchmark trên `main` dùng `imgsz=416` trên working tree bẩn (`working_diff_sha256` != null); Telegram live receipt `NOT_VERIFIED`; tối ưu V2.3 chưa merge vào `main`. |
| **Ablation** | Ablation `imgsz`, `conf`, `K/N`, `Day/Night`, `temporal feature` trên Validation đã xác minh; không tính dry-run/synthetic. | Local `week6_ablation_protocol.json`, `week6_ablation_results.csv`, `p4_synthetic_event_ablation.json`. | Toàn bộ 6 cấu hình ablation trong `week6_ablation_results.csv` ghi `NOT_RUN` (`VALIDATION_GATE_BLOCKED_AND_PHASE3_NOT_APPROVED`). Các lượt trước chỉ là `9` dry-run và `p4_synthetic_event_ablation.json` (`scope: SYNTHETIC_ONLY`). Không có raw experiment thật cho `imgsz`, `conf`, `K/N`, `Day/Night`, `temporal feature` trên tập Val đã khóa. | `NOT_RUN` | Bị chặn tuyệt đối bởi `phase_3_eligible = false` (Scientific Gate `BLOCKED`). |
| **Export** | ONNX, OpenVINO, TensorRT FP16; kiểm tra graph, dynamic/static shape, NMS, class mapping, preprocessing, output parity, provider, SHA, manifest. | Local `export_and_parity_report.json`, `week6_export_manifest.json`; `3f9ee7d8`: `ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json`. | Trên local Windows (`week6_windows_closure_20261206_ebf22804`, chưa track lên `main`), từ M0 `yolov8n_seed42/weights/best.pt` (`f3631798...`, `{0: smoke, 1: fire}`): **ONNX FP32 b1** (`opset 17`, static `[1,3,640,640]`, `ba08172a...`) & **b4** (`35ad5933...`) pass `onnx_checker` + parity `48/48` frame (`42/42` det, `min_iou=0.999997`, `max_conf_delta=1.85e-6`, `CPUExecutionProvider`); **OpenVINO CPU FP32 b1** (`3c6da38c...`) pass `read_model` + parity `48/48` frame (`min_iou=0.999997`, `max_conf_delta=1.13e-6`). **TensorRT FP16**, **ORT CUDA EP**, **OpenVINO GPU** đều `BLOCKED_ENVIRONMENT`. File `.onnx` triển khai `416` (`4b8db0e5...`) nằm ở private archive ngoài repo (`onnx_drive_uploaded=false`). | `PARTIAL` | TensorRT FP16 chưa xuất/kiểm tra (`No module named 'tensorrt'`, thiếu `trtexec`/`nvcc`); parity local `week6_windows_closure` chưa được track trên `origin/main`; chưa xác minh parity cho ONNX 416 triển khai trong repo. |
| **Error Analysis** | Tối thiểu ≥50 lỗi được con người xác minh (FP/FN, smoke/fire confusion, low-light, reflection, fog/dust, camera movement, timestamp, provenance). | Local `runs/week6_m0_error_catalog_20261206_ebf22804/provenance_summary.json`; `e1a48f2a` (`audit/week6-human-review-20261206`). | Đã trích xuất đúng checkpoint M0 (`f3631798...`): **`60` candidate**, **`60` extracted**, **`0` reviewed**, **`0` verified** (`60/60 PENDING_REVIEW`; phân bố `1 val / 40 train / 19 test`; `14/60` ca bị trôi timestamp do `ffmpeg -ss`). | `BLOCKED` | **`0/50` lỗi được con người xác minh**; tỷ lệ tập Val rất thấp (`1/60`); `14/60` ảnh bằng chứng trôi mốc thời gian. |
| **Regression** | Toàn bộ test liên quan Week 6, dataset integrity, Gate, video audit, ablation, export, benchmark, TemporalVerifier, Detector, multi-camera; phân biệt targeted vs full. | `3f9ee7d8`: `FINAL_RC_REGRESSION_RECEIPT.json`, `RC_FULL_REGRESSION_RESULTS.json`; `fbd11dbe`: `v2_3_evidence/{targeted,broad}.log`; Local `regression_summary.json`, `test_summary.json`. | **Targeted PASS:** `main` (`1805836e`) `59 passed / 1 skipped` (exit 0); `optimization/firewatch-v2` (`fbd11dbe`) `27 passed` (exit 0); `sync/fix-4` portability no-pythonpath `5 passed` (exit 0). **Broad (exclude hardware/external/stability):** `main` (`1805836e`) `816 passed, 5 skipped, 4 deselected` (exit 0); `fbd11dbe` `840 passed, 5 skipped, 4 deselected` (exit 0). **Nhưng chưa full regression sạch toàn diện:** `RC_FULL_REGRESSION_RESULTS.json` (`7d6cb0ac`) lỗi `1 failed / 740 passed` (exit 1); `week6_p0_closure` (`ebf22804`) lỗi **`11 failed / 461 passed / 2 skipped`** (tổng `474`); bộ test hardening fail-closed (`test_week6_gate_fail_closed.py`, `test_sec_f1_*`, `test_week6_manifest_hash_parity.py`) **chưa chạy trên `origin/main`**. | `PARTIAL` | Các bộ test fail-closed P0 Tuần 6 chỉ nằm trên `sync`/`fix-4` chưa tích hợp vào `main`; lần chạy full regression của nhánh `fix-4` (`ebf22804`) còn `11` test fail; `main` chưa có receipt chạy full regression sạch sau khi hợp nhất các test Tuần 6. |
| **Scientific Gate** | `phase_3_eligible`, GT positive/negative consensus, valid negative exposure ≥5h, timestamp validity, fail-closed behavior. | `3f9ee7d8`: `FINAL_RELEASE_GATE.json`, `3f9ee7d8:scripts/validate_week6_gate.py` (`blob a0ab6f991d80`); `e44d85e4:scripts/validate_week6_gate.py` (`blob fbb40d34d81e`). | `validation_gate = BLOCKED`, `phase_3_eligible = false`, `operating_point = PROVISIONAL`, `official_far = null`. Nghiêm trọng hơn: **`origin/main` vẫn chạy bản Gate cũ `921` dòng bị 2 lỗi fail-open P0** (`L520` chấp nhận `PROBED_OPENCV_OK_UNVERIFIED_EOF`, `L477` gán `sha_match=True` khi file thiếu trên đĩa; `trust_root_blocker=False`, `sec_f1_checks=False`). Bản cứng `1.850` dòng fail-closed mới chỉ nằm ở `sync` (`e44d85e4`) & `fix-4` (`ac2ad282`). | `BLOCKED` | `phase_3_eligible = false` do thiếu GT con người (MT1), đồng thời bản sửa lỗi fail-closed của Gate chưa được đưa lên `origin/main`. |

### Tỷ lệ hoàn thành minh bạch (Không đặt trọng số tùy ý)

Tính trực tiếp theo số hạng mục trong **10 dòng Acceptance Matrix**:
- Đạt `VERIFIED` / `ACCEPTED` / `PASS`: **0 / 10 (0%)**
- Đạt `PARTIAL`: **4 / 10 (40%)** — `MT2`, `MT5`, `Export`, `Regression`
- Trạng thái `FAIL`: **1 / 10 (10%)** — `MT4`
- Trạng thái `BLOCKED` hoặc `NOT_RUN`: **5 / 10 (50%)** — `MT1`, `MT3`, `Ablation`, `Error Analysis`, `Scientific Gate`

---

## 7. Scientific Gate Status

- **Trạng thái:** `BLOCKED` (`phase_3_eligible = false`).
- **Thông số xác minh trực tiếp (`3f9ee7d8:deliverables/week8/validation/recovered/scientific_provenance_summary.json`):**
  - Positive events Val đồng thuận: **`0 / 5`** (`VAL_POS_07`, `08`, `17`, `18` chưa xác minh + sai ánh xạ đường dẫn trong worksheet).
  - Negative videos xác minh bởi con người: **`0 / 13`** (trên tổng `79/79 PENDING_HUMAN_REVIEW`).
  - Admissible FAR exposure: **`0.0 h / 5.0 h`** (`shortfall = 5.0 h`; `3.446 h` nhiễm tập train; `2` video `VN_NEG_10`/`VN_NEG_48` bị cụt stream).
  - Operating Point: **`PROVISIONAL`** (tuyệt đối không được nâng lên `OFFICIAL`).
- **Sai lệch thực thi Gate giữa các nhánh:** `origin/main` (`3f9ee7d8`) & `audit` (`e1a48f2a`) chưa vá 2 lỗi fail-open P0 trong `scripts/validate_week6_gate.py` (`blob a0ab6f991d80`); bản fail-closed `1.850` dòng (`blob fbb40d34d81e`) mới chỉ nằm trên `sync/fix4-all-files-20261207` (`e44d85e4`) và local `fix-4` (`ac2ad282`).

---

## 8. Ablation Status

- **Trạng thái:** `NOT_RUN` (trên tập Validation đã xác minh).
- Bằng chứng trực tiếp: `runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_ablation_results.csv` có 6 biến thể đều `NOT_RUN` (`VALIDATION_GATE_BLOCKED_AND_PHASE3_NOT_APPROVED`).
- Các lượt từng chạy chỉ là `9` dry-run (`week6_ablation_protocol.json`) và 1 lượt tổng hợp giả `runs/week6_closure_20261205_ebf22804/p4_synthetic_event_ablation.json` (`"scope": "SYNTHETIC_ONLY"`, `12.0 s` âm tính giả).

---

## 9. Export Status

- **Trạng thái:** `PARTIAL`.
- **Đã xác minh cục bộ (`runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json`, chưa track trên `main`):**
  - Nguồn: `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (`SHA f3631798de1cbc57...`, class mapping `{0: smoke, 1: fire}`, LetterBox `640x640`, NMS `conf=0.35, iou=0.70, max_det=25`).
  - **ONNX FP32 b1** (`m0_fp32_b1_fresh.onnx`, `opset 17`, static `[1,3,640,640]`, `SHA ba08172a...`) & **b4** (`35ad5933...`): `onnx_checker = PASS`, parity `48/48` frame (`42/42` det, `min_matched_iou = 0.999997`, `max_conf_delta = 1.85e-6`, provider `CPUExecutionProvider`).
  - **OpenVINO CPU FP32 b1** (`m0_fp32_b1.xml`, `SHA 3c6da38c...`): `read_model = PASS`, parity `48/48` frame (`min_matched_iou = 0.999997`, `max_conf_delta = 1.13e-6`, device `CPU`).
- **Chưa đạt / Bị chặn:** TensorRT FP16 (`No module named 'tensorrt'`, thiếu `trtexec`/`nvcc`), ONNX Runtime CUDA EP & OpenVINO GPU đều `BLOCKED_ENVIRONMENT`. File ONNX 416 triển khai (`4b8db0e5...`) nằm ở private archive ngoài repo (`onnx_drive_uploaded = false`, `onnx_cross_machine_verified = false`).

---

## 10. Error Analysis Status

- **Trạng thái:** `BLOCKED` (chưa đạt mục tiêu ≥50 lỗi được xác minh).
- Phân tách 4 tầng (`runs/week6_m0_error_catalog_20261206_ebf22804/provenance_summary.json` & `e1a48f2a`):
  - **Candidate:** `60`
  - **Extracted:** `60` (từ đúng M0 `f3631798...`, `14/60` ca trôi timestamp do `ffmpeg -ss`, phân bố `1 val / 40 train / 19 test`)
  - **Reviewed:** **`0`**
  - **Verified:** **`0`** (`60/60 PENDING_REVIEW`)

---

## 11. Regression Status

- **Trạng thái:** `PARTIAL`.
- **Các lần chạy có raw log & exit code xác minh:**
  1. `origin/main` (`1805836e`, `FINAL_RC_REGRESSION_RECEIPT.json`): Targeted `59 passed, 1 skipped` (exit `0`); Broad `816 passed, 5 skipped, 4 deselected` (exit `0`, loại trừ `hardware`/`external_service`/`stability`).
  2. `origin/main` (`7d6cb0ac`, `RC_FULL_REGRESSION_RESULTS.json`): Broad **exit `1`**, `1 failed, 740 passed, 5 skipped, 4 deselected`.
  3. `origin/optimization/firewatch-v2` (`fbd11dbe`, `v2_3_evidence/{targeted,broad}.log`): Targeted `27 passed` (exit `0`); Broad `840 passed, 5 skipped, 4 deselected` (exit `0`).
  4. Local `fix-4` (`ebf22804`, `runs/week6_p0_closure_20261206_ebf22804/regression_summary.json`): 5 suite tổng `474` test → **`461 passed, 11 failed, 2 skipped`** (portability recheck `test_week6_gate_fail_closed.py` `-o pythonpath=` PASS `5/5`, exit `0`).

---

## 12. Những phần đã làm xong nhưng chưa tích hợp vào `origin/main`

1. **Từ `sync/fix4-all-files-20261207` (`e44d85e4`, +114 files so với `main`):** `scripts/validate_week6_gate.py` bản cứng fail-closed `1.850` dòng (`blob fbb40d34d81e`), `scripts/build_week6_failure_catalog.py`, các test fail-closed P0 (`test_week6_gate_fail_closed.py`, `test_sec_f1_*`, `test_week6_manifest_hash_parity.py`). Lưu ý loại bỏ file rác `-remote --heads origin` trước khi merge.
2. **Từ `fix-4` local (`ac2ad282`):** commit `ebf22804` (`cohort preflight`, `event metrics`, `model input checks`), không được merge thô vì cũ hơn `main` `67` commit và bị chặn push bởi video >100 MB trong `49e62b2e`.
3. **Từ `origin/audit/week6-human-review-20261206` (`e1a48f2a`):** 13 file gói blind review M0 & Gate blockers.
4. **Từ `origin/optimization/firewatch-v2` (`fbd11dbe`, +11 commits):** tối ưu hóa V2/V2.1/V2.2/V2.3 (CUDA micro-batch scheduler, `FramePacket`, ONNX CPU thread tuning, benchmark 9-cam RTSP giả lập).
5. **Artifact local chưa track:** `export_and_parity_report.json` (ONNX & OpenVINO CPU parity) và `final_gpu_handoff/comparison.json` (MT4 GPU pilot).

---

## 13. Những phần chưa thực hiện

- Xác minh con người cho **≥ 5.0 giờ video âm tính** hợp lệ (`0.0 h` hiện tại).
- Xác minh đồng thuận cho **16 video dương tính còn lại**, đặc biệt **5/5 sự kiện Val dương** và sửa ánh xạ `POS_07/08/17/18`.
- Kiểm tra chéo **≥ 10% khung hình VN** và xử lý trùng byte `VN_POS_50/51` + cụm cảnh `SCENE_0cb59466783f80a1`.
- Huấn luyện đầy đủ **MT2**: `yolo11n_seed42`, ≥ 2 kiến trúc nữa (`YOLOv8s`, `YOLO11s`, `RT-DETR-R18`) đủ **3 seed** (`mean ± std`), và lưu raw evidence cho B1 & B2.
- Chạy **MT3** và **Week 6 Ablation** (`imgsz`, `conf`, `K/N`, `Day/Night`, `temporal feature`) sau khi mở Gate (`phase_3_eligible = true`).
- Thực nghiệm **MT4** đạt ngưỡng (`+≥5 pp` VN, quên `≤2 pp` D-Fire) đủ **3 seed** và đánh giá Independent Test.
- Xuất & kiểm chứng **TensorRT FP16**.
- Human review & xác minh **≥ 50 lỗi** cho Error Analysis (hiện `0/60`, cần sửa `14/60` lỗi `ffmpeg -ss`).
- Benchmark **camera RTSP vật lý** và đo thực tế **cảnh báo Telegram kèm ảnh tới điện thoại ≤ 5 s**.

---

## 14. Những phần có báo cáo nhưng thiếu Raw Evidence (hoặc mâu thuẫn với Raw Evidence)

1. **Tuyên bố "Hoàn tất 100% Tuần 4 — khóa OP OFFICIAL (`FAR -57.39%`, `7.20h`)":** Bác bỏ bởi `3f9ee7d8:FINAL_RELEASE_GATE.json` và `scientific_provenance_summary.json` (`official_far = null`, `operating_point = PROVISIONAL`, `human_verified_negative_duration_hours = 0.0`, `3.446 h` nhiễm train).
2. **Baseline B1 & B2 (`docs/baseline_b1_report.md`, `docs/baseline_b2_report.md`):** Chỉ có báo cáo Markdown, thiếu raw log, JSON/CSV metrics và checkpoint SHA (`NOT_VERIFIED`).
3. **MT2 `runs/benchmarks/benchmark_train_summary.json`:** Toàn bộ 6 dòng chỉ là `"status": "dry_run_success"`, không phải kết quả huấn luyện thật.
4. **ONNX 416 triển khai (`firewatch-best-416.onnx`, `4b8db0e5...`):** Nằm ở `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\`, không có trong Git/LFS (`onnx_drive_uploaded = false`).
5. **Benchmark MT5 trên `main` (`bench_gpu_final.json`, `soak_7200.json`):** Chạy trên working tree bẩn (`b8309c89` + `working_diff_sha256 = 29ec79eb...`) ở `imgsz=416`.

---

## 15. Blocker nghiêm trọng (P0 / P1)

1. **[P0 — Scientific Gate BLOCKED]** `phase_3_eligible = false` (`0.0 h / 5.0 h` negative verified, `0/5` Val positive agreed, `8/24` total positive verified, `cross_review_10_percent = NOT_VERIFIED`, cảnh `SCENE_0cb59466783f80a1` rò rỉ giữa train/val/test).
2. **[P0 — Gate Fail-Open trên `origin/main`]** `3f9ee7d8:scripts/validate_week6_gate.py` (`921` dòng) còn 2 lỗ hổng fail-open P0 chưa được vá từ `sync`/`fix-4`.
3. **[P0 — Error Analysis 0/50 verified]** `60` ứng viên trích xuất nhưng `0` reviewed / `0` verified; `14/60` trôi timestamp.
4. **[P0 — MT2 thiếu kiến trúc & seed]** Mới train 2/4 kiến trúc detector (`yolov8n` 3 seed, `yolo11n` 2 seed); thiếu `YOLOv8s`/`YOLO11s`/`RT-DETR-R18` và raw evidence B1/B2.
5. **[P0 — MT4 không đạt ngưỡng]** Pilot 1 seed GPU cho thấy cả 3 chiến lược không đạt chỉ tiêu (`replay_20_percent` tốt nhất chỉ `+1.58 pp` VN < `+5 pp`, quên `3.05 pp` > `2 pp`).
6. **[P1 — TensorRT & phần cứng thực tế]** TensorRT FP16 `BLOCKED_ENVIRONMENT`; chưa có RTSP vật lý và Telegram live receipt ≤ 5 s.
7. **[P1 — Phân mảnh nhánh Git]** Mã nguồn & bằng chứng phân tán trên 5 nhánh (`main`, `sync`, `audit`, `optimization`, `fix-4`).

---

## 16. Danh sách công việc còn lại

1. Hợp nhất có chọn lọc bản vá fail-closed Gate + test P0 + gói blind review + tối ưu V2.3 vào `main` (bỏ file rác `-remote --heads origin`) và chạy full regression sạch trên clean SHA.
2. Đóng blocker dữ liệu con người MT1: sửa ánh xạ `POS_07/08/17/18`, đồng thuận `5/5` Val dương & `≥ 20` video dương, xác minh đủ `≥ 5.0 h` âm tính sạch, kiểm tra chéo `≥ 10%` VN và xử lý trùng lặp/rò rỉ cảnh.
3. Hoàn tất MT2: train `yolo11n_seed42` + ≥ 2 kiến trúc khác đủ 3 seed (`mean ± std`), xuất raw metrics/checkpoints B1 & B2.
4. Khi `phase_3_eligible = true`, chạy MT3 + Week 6 Ablation thật trên Validation, khóa OP `OFFICIAL`, sau đó đánh giá Test độc lập.
5. Tinh chỉnh & chạy MT4 đủ 3 seed trên GPU đạt ngưỡng (`+≥5 pp` VN, quên `≤2 pp` D-Fire) và lưu raw receipts vào repo.
6. Sửa `14/60` lỗi `ffmpeg -ss`, tăng độ phủ Val, và hoàn tất human review/verify `≥ 50` lỗi cho Error Analysis.
7. Cài TensorRT xuất + đo parity/FPS TensorRT FP16, đồng bộ phân phối ONNX, đo RTSP vật lý (hoặc ghi rõ phạm vi) và xác minh Telegram live receipt ≤ 5 s.

---

## 17. Kết luận cuối cùng & Trả lời câu hỏi quyết định (Mục 12)

- **Trạng thái Tuần 6:** **`NOT COMPLETE`**
- **Câu hỏi mục 12:** *Nếu hôm nay giảng viên yêu cầu nghiệm thu Tuần 6 theo đúng đề cương, nhóm có đủ bằng chứng để được công nhận hoàn thành hay không?*

### **NO**

1. **Scientific Gate `BLOCKED` (`phase_3_eligible = false`):** `0.0 h / 5.0 h` âm tính được xác minh, `0 / 5` Val dương đồng thuận (`8 / 24` tổng dương), kiểm tra chéo 10% VN `NOT_VERIFIED`, còn rò rỉ cảnh `SCENE_0cb59466783f80a1`.
2. **Week 6 Ablation `NOT_RUN`:** 6/6 biến thể chưa chạy thật vì Gate bị khóa; OP vẫn là `PROVISIONAL`, `official_far = null`.
3. **Error Analysis `0 / 50` lỗi xác minh:** `60` ứng viên trích xuất nhưng `0` reviewed / `0` verified, `14/60` trôi mốc thời gian.
4. **MT2 và MT4 nền tảng chưa hoàn tất / không đạt ngưỡng:** MT2 mới có 2/4 kiến trúc (`yolov8n` 3 seed, `yolo11n` 2 seed) và thiếu raw evidence B1/B2; MT4 pilot 1 seed chỉ đạt tối đa `+1.58 pp` VN (< `+5 pp`) với quên `3.05 pp` (> `2 pp`).
5. **Export & MT5 mới `PARTIAL`:** TensorRT FP16 `BLOCKED_ENVIRONMENT`, parity ONNX/OpenVINO mới ở local `runs/`, ONNX 416 nằm ngoài repo, chưa có RTSP vật lý và Telegram live receipt ≤ 5 s.
6. **Phân mảnh nhánh & lỗi fail-open trên `main`:** `origin/main` (`3f9ee7d8`) vẫn mang `scripts/validate_week6_gate.py` bản fail-open cũ `921` dòng, chưa hợp nhất bản cứng Gate, gói blind review và V2.3 để chạy full regression thống nhất.
