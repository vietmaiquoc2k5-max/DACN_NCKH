# ANTI AGENT — MASTER AUDIT & KẾ HOẠCH NGHIỆM THU TUẦN 6 FIREWATCH (READ-ONLY)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Thời điểm kiểm toán live:** `2026-12-07T23:24+07:00`
- **Chính sách Git:** STRICT READ-ONLY — Chỉ đọc commit, diff, tree, source, tests, configs, manifests và artifacts. Không thay đổi mã nguồn/dữ liệu nghiên cứu, không nâng trạng thái `PENDING`/`HOLD`/`FAIL` thành `PASS`.
- **Nguồn yêu cầu gốc đối chiếu:** `DeCuong_NCKH_PhatHienChay_Camera.docx` (`P120`, `P138`, `P166–P167`), `configs/research/week6_experiment_plan.json`, `configs/experiments/week6_protocol.yaml`, `deliverables/week8/validation/FINAL_RELEASE_GATE.json`.

---

## 1. Current HEAD

- **Remote `origin/main`:** `3f9ee7d8858c18059e56915224c8f3715382bdb3` (`2026-12-07T16:54:58+07:00`)
- **Active local `HEAD` (`sync/fix4-all-files-20261207`):** `5d9010b05ea13a1c78676d047cf3769b98010e0b` (`2026-12-07T23:18:06+07:00`, khớp 100% với `origin/sync/fix4-all-files-20261207`)
- **Local `fix-4` (KHÔNG có trên `origin`):** `ac2ad282caa8b79a755cd6994070ce93821b2e95` (`2026-12-07T21:30:14+07:00`)

---

## 2. Branches Checked & 3. Commit SHA (Full Metadata + URL)

Xác minh live qua `git ls-remote --heads origin` (exit `0`) và `git show` / `git merge-base` / `git rev-list`:

| Nhánh | Remote / Local | Full SHA | Tác giả | Thời gian | Message | Merge-base vs `origin/main` | Ahead / Behind vs `origin/main` | URL |
|---|---|---|---|---|---|---|---|---|
| `origin/main` | Remote | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `thienle-c <thienanhheo2@gmail.com>` | `2026-12-07T16:54:58+07:00` | `Merge pull request #7 from vietmaiquoc2k5-max/week8/docker-acceptance-20261207` | `3f9ee7d8858c` | `0 / 0` | https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/3f9ee7d8858c18059e56915224c8f3715382bdb3 |
| `origin/sync/fix4-all-files-20261207` | Remote + Local `HEAD` | `5d9010b05ea13a1c78676d047cf3769b98010e0b` | `minhthien26102005 <minhthien26102005@gmail.com>` | `2026-12-07T23:18:06+07:00` | `docs(audit): add Week 6 audit and P0/P1/P2 execution plan (2026-12-07)` | `3f9ee7d8858c` | `+3 / 0` | https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/5d9010b05ea13a1c78676d047cf3769b98010e0b |
| `origin/optimization/firewatch-v2` | Remote | `fbd11dbe00dca1caec70f87b232963637e5321f3` | `thienle <thienanhheo6@gmail.com>` | `2026-12-07T20:39:12+07:00` | `docs: identify canonical and checkout hashes for the V2.2 receipt` | `3f9ee7d8858c` | `+11 / 0` | https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/fbd11dbe00dca1caec70f87b232963637e5321f3 |
| `origin/audit/week6-human-review-20261206` | Remote | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `minhthien26102005 <minhthien26102005@gmail.com>` | `2026-12-06T21:34:54+07:00` | `audit: add week6 human review and validation gate blocker package` | `a829ced69072` | `+1 / -9` | https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d |
| `origin/publish/week6-hardening` | Remote | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `maiquocviet <vietmaiquoc2k5@gmail.com>` | `2026-11-30T17:02:53+07:00` | `fix: restore week5 APIs and test dependencies` | `7d6cb0ac3800` | `0 / -42` | https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/7d6cb0ac38006d9028e0ce0fdc85c8297f766916 |
| `origin/release/week6-engineering-selective` | Remote | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | `minhthien26102005 <minhthien26102005@gmail.com>` | `2026-11-30T16:07:01+07:00` | `fix(week6): harden ablation execution and resume guards` | `dd46fc22fbbc` | `0 / -66` | https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/dd46fc22fbbcfd810353b4ea7de45abe1afdd769 |
| `fix-4` | **Local-only (chặn push GH001)** | `ac2ad282caa8b79a755cd6994070ce93821b2e95` | `minhthien26102005 <minhthien26102005@gmail.com>` | `2026-12-07T21:30:14+07:00` | `chore(fix-4): commit all 121 pending project files, audits, scripts, and tests` | `0275afeb5456` | `+9 / -67` | Local only (`NOT ON REMOTE`) |
| `main` (local) | Local (lỗi thời) | `2f768050edb8e5bbd062ff20747df1df2673de51` | `minhthien26102005 <minhthien26102005@gmail.com>` | `2026-11-15T19:13:42+07:00` | `feat: add domain adaptation and replay dataset modules along with test suite` | `2f768050edb8` | `0 / -89` | https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/2f768050edb8e5bbd062ff20747df1df2673de51 |

---

## 4. Files Inspected

- **Đề cương & Quy chuẩn:** `DeCuong_NCKH_PhatHienChay_Camera.docx`, `configs/research/week6_experiment_plan.json`, `configs/experiments/week6_protocol.yaml`.
- **Gate & Provenance (`3f9ee7d8`):** `deliverables/week8/validation/FINAL_RELEASE_GATE.json`, `deliverables/week8/EVIDENCE_REGISTRY.json`, `deliverables/week8/validation/recovered/scientific_provenance_summary.json`, `scripts/validate_week6_gate.py` (so sánh `3f9ee7d8` blob `a0ab6f99` vs `e44d85e4` blob `fbb40d34`).
- **MT1:** `data/ground_truth/events.jsonl`, `data/video_dataset_list.csv`, `data/negative_videos_manifest.json`, `datasets/vn_dataset/split_manifest.csv`, `73034262:data/vn_pos_exact_duplicates.csv`, `73034262:data/vn_pos_scene_review_required.csv`.
- **MT2:** `3f9ee7d8:runs/detect/runs/benchmarks/*` (`50` files), `runs/benchmarks/benchmark_train_summary.json`, `scripts/train_benchmarks.py`, `baselines/*`, `docs/baseline_b1_report.md`, `docs/baseline_b2_report.md`.
- **MT3/MT4/Ablation:** `src/temporal_verifier.py`, `src/bytetrack_adapter.py`, `src/event_eval.py`, `src/domain_adaptation/*`, `deliverables/week8/validation/recovered/mt4/*`, local `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.json`, local `runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_ablation_results.csv`, local `runs/week6_closure_20261205_ebf22804/p4_synthetic_event_ablation.json`.
- **MT5/Export/Error/Regression:** `deliverables/week8/validation/CLOSURE_BENCHMARK_RESULTS.csv`, `deliverables/week8/validation/recovered/mt5/soak_7200.json`, `deliverables/week8/validation/DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`, `deliverables/week8/validation/FINAL_RC_REGRESSION_RECEIPT.json`, `deliverables/week8/validation/RC_FULL_REGRESSION_RESULTS.json`, `fbd11dbe:deliverables/week8/validation/PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json`, `fbd11dbe:deliverables/week8/validation/v2_3_evidence/*`, local `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json`, local `runs/week6_windows_closure_20261206_ebf22804/benchmark/windows_benchmark_summary.json`, local `runs/week6_m0_error_catalog_20261206_ebf22804/provenance_summary.json`, toàn bộ `84` file test trong `3f9ee7d8:tests/`.

---

## 5. Commit Scope (Merged vs Unmerged & Provenance Boundary)

- **Đã merge vào `origin/main` (`3f9ee7d8`):** Pipeline cốt lõi, `50` file MT2 (`yolov8n` 3 seed + `yolo11n` 2 seed), recovered MT4 CPU receipts, MT5 synthetic RTSP + Docker ONNX CPU receipts, `FINAL_RELEASE_GATE.json`. Lưu ý: PR #6 (`53e02509`) và PR #7 (`3f9ee7d8`) có `diff vs parent1 == 0` vì các commit nguồn (`aff9439b`, `3aacd2ed`, `b6b34856`) đã được cherry-pick trước vào `3be7c07d`.
- **Chưa merge vào `origin/main`:**
  1. `sync/fix4-all-files-20261207` (`e44d85e4`..`5d9010b0`): chứa bản cứng fail-closed `scripts/validate_week6_gate.py` (`1.850` dòng), test P0 fail-closed và 2 báo cáo kiểm toán (`bf51f2c6`, `5d9010b0`), nhưng có 1 file rác `-remote --heads origin` cần bỏ trước khi merge.
  2. `optimization/firewatch-v2` (`fbd11dbe`, +11 commits): tối ưu V2/V2.1/V2.2/V2.3 & benchmark RTSP 1/4/9 cam (`imgsz=640`).
  3. `audit/week6-human-review-20261206` (`e1a48f2a`): gói 13 file blind review M0 & Gate blockers.
  4. `fix-4` local (`ac2ad282`): cũ hơn `main` 67 commits, bị chặn push bởi commit `49e62b2e` (6 video `154–190 MB`).
- **Git LFS:** **0 pointer** trên `3f9ee7d8`. File ONNX 416 triển khai (`4b8db0e5...`) nằm ngoài repo (`D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\`).

---

## 6. MT1–MT5 Status

### Objective A — MT1: Dataset & Ground Truth (`BLOCKED`)
1. **Danh sách video hợp lệ (human `cross_verified`):**
   - Dương tính (**`8 / 24`**): `POS_02`, `POS_03`, `POS_04`, `POS_05`, `POS_10`, `POS_12`, `POS_23`, `POS_24` (`11/35` sự kiện).
   - Âm tính (**`0 / 79`**): **KHÔNG CÓ VIDEO NÀO** được con người xác nhận độc lập.
2. **Danh sách video chưa hợp lệ:**
   - Dương tính `pending_verification` (**`16 / 24`**): `POS_01`, `POS_06`, `POS_07`, `POS_08`, `POS_09`, `POS_11`, `POS_13`, `POS_14`, `POS_15`, `POS_16`, `POS_17`, `POS_18`, `POS_19`, `POS_20`, `POS_21`, `POS_22` (bao gồm **`0/5`** sự kiện Validation dương).
   - Âm tính (**`79 / 79`** `PENDING_HUMAN_REVIEW`): gồm `2` video cụt stream (`VN_NEG_10` thiếu `3.248` f, `VN_NEG_48` thiếu `5.912` f), `3.4460 h` bị nhiễm tập train, và Cohort 12 (`1.4023 h`, `0/12` verified).
3. **Danh sách timestamp cần người kiểm tra (mâu thuẫn AVI gốc vs MP4 ghim sai trong worksheet):**
   - `POS_07`: `events.jsonl` ghi `0.1–80.28s` (khớp `posVideo5.874.avi` `80.28s`), worksheet ghim nhầm `VN_POS_07.mp4` ngắn hơn `80.28s`.
   - `POS_08`: `events.jsonl` ghi `0.4–25.8s` (khớp `posVideo6.875.avi` `25.80s`), worksheet ghim nhầm `VN_POS_08.mp4`.
   - `POS_17`: `events.jsonl` ghi `0.4–20.1s` (khớp `testpos06.822.avi` `20.10s`), worksheet ghim nhầm `VN_POS_17.mp4`.
   - `POS_18`: `events.jsonl` ghi `11.2–70.1s` (khớp `testpos07.823.avi` `70.10s`), worksheet ghim nhầm `VN_POS_18.mp4`.
4. **Tổng thời lượng âm tính được chấp nhận:** **`0.0 giờ` (`0 / 18.000 giây`)** — thiếu trọn `5.0 giờ`.
5. **Tỷ lệ cross-review:**
   - Tập khung hình VN (`3.121` ảnh / `143` video): **`NOT VERIFIED`** (yêu cầu ≥10% = ≥312 ảnh; `review_status.csv` chỉ có `1.361/2.521` `is_reviewed=True` không có Reviewer ID). Trùng byte intra-train `VN_POS_50 = VN_POS_51` (`fe0ff123...`) và cụm cảnh `SCENE_0cb59466783f80a1` (`80/80 PENDING`) xuyên qua `train`/`val`/`test`.
   - Video dương tính: `8/24` (`33.3%`) `cross_verified`; tập Val dương: **`0/5` (`0%`)**.
6. **Blocker chủ dự án cần xử lý:** Duyệt GT dương/âm, sửa mapping `POS_07/08/17/18`, cross-review ≥10% VN và loại rò rỉ cụm cảnh.

### Objective B — MT2: Detector Experiments (`PARTIAL`)
- **Các run có raw `results.csv` + `best.pt` đã commit trên `origin/main` (`3f9ee7d8`):**
  - `YOLOv8n` (`3` seeds): `seed42` (`f3631798...`, `mAP50=0.76363`, `mAP50-95=0.42947`, `P=0.7644`, `R=0.6913`), `seed123` (`620061ff...`, `0.76817`), `seed456` (`4b01af75...`, `0.76362`) ⇒ **`0.7651 ± 0.0026`** (đạt ≥ 0.75).
  - `YOLO11n` (**chỉ `2` seeds**): `seed123` (`f3381f9b...`, `0.76256`), `seed456` (`0b96d6fc...`, `0.76314`) ⇒ **`0.7629 ± 0.0004`**, **thiếu `yolo11n_seed42`**.
- **Còn thiếu bằng chứng:**
  - Thiếu hoàn toàn **≥ 2 kiến trúc detector độc lập** (`YOLOv8s`, `YOLO11s`, `RT-DETR-R18` — `NOT_RUN`).
  - `runs/benchmarks/benchmark_train_summary.json` chỉ là `dry_run_success`.
  - Thiếu raw per-class `FIRE`/`SMOKE` metrics & FPS đồng nhất cho toàn bảng.
  - `Baseline B1` & `Baseline B2 (MobileNetV3)` chỉ có báo cáo Markdown (B2 đo classification trên 200 ảnh, không phải detection mAP), không có raw log/JSON/checkpoint SHA (`NOT VERIFIED`).

### Objective C — MT3: Temporal Verification (`BLOCKED`)
- `phase_3_eligible = false`, `valid_negative_exposure = 0.0 h` ⇒ **`FAR = UNDEFINED`** (tuyệt đối không ghi `0`).
- Mốc lịch sử `conf=0.35, K=3, N=8, feature=0.02, cooldown=5s, gap=2s` (`FAR -57.39%`, `Delay 2.13s`) vẫn là **`PROVISIONAL`**, `official_far = null` vì chạy trên `7.2026 h` chưa xác minh (có `3.446 h` nhiễm tập train). Không được phép chạy Phase 3.

### Objective D — MT4: Domain Adaptation (`FAIL`)
- **GPU pilot `seed=42` (`final_gpu_handoff/comparison.json`, local-only + tóm tắt trong `3f9ee7d8:EVIDENCE_REGISTRY.json` L105–127; M0 `f3631798...`, Val `201` ảnh):**
  - Baseline: VN `0.4772` / D-Fire `0.8388`
  - (1) `full_finetune`: VN `0.4760` (**`-0.12 pp`**), D-Fire `0.7986` (quên **`-4.02 pp`**) → **`FAIL`**
  - (2) `freeze_backbone`: VN `0.4719` (**`-0.54 pp`**), D-Fire `0.8127` (quên **`-2.60 pp`**) → **`FAIL`**
  - (3) `replay_20_percent` (`strategy_c_best.pt` SHA `356a288f...`): VN `0.4930` (**`+1.58 pp` < `+5.0 pp`**), D-Fire `0.8083` (quên **`-3.05 pp` > `2.0 pp`**) → **`FAIL`**
- **CPU run (`3f9ee7d8:recovered/mt4/*`):** chỉ xong `freeze_backbone` (`30` ep, `VN=0.4728`), `full_finetune` dừng `10/30` ep, không có Strategy C, `runtime_git_revision = NOT_BOUND_IN_RECEIPTS`.
- Chưa có thí nghiệm **3 seed** và chưa có đánh giá **Independent Test** (`eligible_test = 0`). Giữ nguyên kết quả pilot `FAIL` trong lịch sử.

### Objective E — MT5: System Performance (`PARTIAL`)
- **Synthetic MediaMTX RTSP (`3f9ee7d8`, `b8309c89` + dirty diff `29ec79eb`, `imgsz=416`, RTX 3060):** 4-cam GPU slowest `20.74–20.97 FPS` (`p95 15.3–17.8 ms`, VRAM `~433 MiB`, drop `540–555`/60s); 4-cam ONNX CPU slowest `10.66–10.72 FPS` (`p95 26.0–29.0 ms`, drop `1159–1164`/60s); 2h soak (`7200.38 s`, exit `0`) slowest `21.04 FPS`, `0` lỗi H.264, SQLite `ok`.
- **Docker ONNX CPU staging (`3f9ee7d8`, `1805836e`, synthetic `320x240@12FPS`, `imgsz=416`):** slowest `9.73–10.04 FPS` (chỉ là staging Week 8, không nghiệm thu camera vật lý).
- **V2.3 synthetic 30 FPS RTSP (`fbd11dbe`, CHƯA merge `main`):** 4-cam GPU `imgsz=640` slowest `23.91–23.96 FPS`, 4-cam ONNX CPU `14.15–14.80 FPS`, 9-cam GPU `24.00 FPS`, 9-cam ONNX CPU `5.77 FPS`.
- **Local file AVI (`week6_windows_closure`, RTX 4050, `imgsz=640`):** 4-cam PyTorch CUDA chỉ đạt slowest **`12.70–12.78 FPS`** (`< 15 FPS`); lịch sử local PyTorch 4-stream trên `EVIDENCE_REGISTRY.json` từng ghi GPU `5.05 FPS` / CPU `1.39 FPS`.
- **Thiếu / Chưa xác minh:** Camera **RTSP vật lý** (`NOT VERIFIED`), **Telegram ảnh tới điện thoại ≤ 5 s** (`DEFERRED_BY_USER` / `NOT VERIFIED`), **TensorRT** (`BLOCKED_ENVIRONMENT`).

---

## 7. Ablation Status (`NOT_RUN`)

- 6/6 cấu hình trong `week6_ablation_results.csv` đều `NOT_RUN` (`VALIDATION_GATE_BLOCKED_AND_PHASE3_NOT_APPROVED`).
- Chỉ có `9` dry-run và `p4_synthetic_event_ablation.json` (`SYNTHETIC_ONLY`), không tính là thực nghiệm. Bị chặn hoàn toàn bởi Scientific Gate.

---

## 8. Export Status (`PARTIAL`)

Tách biệt 5 trạng thái (`Exported` / `Loaded` / `Inference tested` / `Parity verified` / `Benchmarked`):

| Backend | Exported | Loaded | Inference | Parity | Benchmarked | Ghi chú provenance |
|---|---|---|---|---|---|---|
| **ONNX FP32 (b1/b4, 640)** | YES (local) | YES (local) | YES (`CPUExecutionProvider`) | YES (`48/48` f, `min_iou=0.999997`) | YES (local) | Chỉ nằm local trong `runs/week6_windows_closure_20261206_ebf22804/` từ M0 `f3631798...`, **chưa commit lên `main`** |
| **ONNX FP32 (416 triển khai)** | YES (external) | YES | YES (`CPUExecutionProvider`) | `NOT VERIFIED` trong repo | YES (synthetic RTSP & Docker) | SHA `4b8db0e5...` nằm ở `FIREWATCH_PRIVATE_ARCHIVE`, không có trong Git/LFS |
| **OpenVINO CPU FP32 (b1)** | YES (local) | YES (local) | YES (`CPU`) | YES (`48/48` f, `min_iou=0.999997`) | YES (local) | Chỉ nằm local, **chưa commit lên `main`** |
| **ONNX Runtime CUDA EP** | N/A | `BLOCKED` | `BLOCKED` | `NOT_RUN` | `NOT_RUN` | `onnxruntime 1.20.1` thiếu `CUDAExecutionProvider` |
| **OpenVINO GPU** | N/A | `BLOCKED` | `BLOCKED` | `NOT_RUN` | `NOT_RUN` | `available_devices=['CPU']` |
| **TensorRT FP16** | `BLOCKED` | `BLOCKED` | `BLOCKED` | `NOT_RUN` | `NOT_RUN` | Thiếu module `tensorrt`, `trtexec`, `nvcc` |

---

## 9. Error Analysis Status (`BLOCKED`)

- **Candidate:** `60` | **Extracted:** `60` (M0 `f3631798...`, phân bố `1 val / 40 train / 19 test`, `14/60` trôi mốc thời gian do `ffmpeg -ss`) | **Reviewed:** **`0`** | **Human Verified:** **`0 / 50`** (`60/60 PENDING_REVIEW`).

---

## 10. Regression Status (`PARTIAL`)

- Trên `origin/main` (`3f9ee7d8`) có `84` file test (bao phủ ONNX `1`, RTSP/Cam `4`, SQLite `1`, Telegram `5`, Week6 `8`, Gate `2`, DA `1`, Temporal/ByteTrack `2`, cùng unit/integration khác).
- **Receipts đã xác minh:**
  - `origin/main` (`1805836e`, `FINAL_RC_REGRESSION_RECEIPT.json`): Targeted `59 passed, 1 skipped` (exit `0`); Broad (exclude `hardware`/`external_service`/`stability`) `816 passed, 0 failed, 5 skipped, 4 deselected` (exit `0`).
  - `origin/main` (`7d6cb0ac`, `RC_FULL_REGRESSION_RESULTS.json`): Broad **exit `1`** (`1 failed, 740 passed`).
  - `origin/optimization/firewatch-v2` (`fbd11dbe`, `v2_3_evidence/*`): Targeted `27 passed` (exit `0`); Broad `840 passed, 0 failed, 5 skipped, 4 deselected` (exit `0`).
  - Local `fix-4` (`ebf22804`, `regression_summary.json`): 5 suite `474` test → **`461 passed, 11 failed, 2 skipped`**.
- **Thiếu sót:** Chưa có full regression sạch trên 1 clean commit `main` đã tích hợp bản cứng Gate (`test_week6_gate_fail_closed.py`, `test_sec_f1_*`, `test_week6_manifest_hash_parity.py`) + V2.3.

---

## 11. Evidence Matrix (Acceptance Table — Section 17)

| MT | Yêu cầu | Trạng thái | Evidence | Blocker | Owner |
|---|---|---|---|---|---|
| **MT1** | Dataset/GT | `BLOCKED` | `3f9ee7d8`: `events.jsonl`, `negative_videos_manifest.json`, `split_manifest.csv`, `scientific_provenance_summary.json`; `73034262`: duplicate/scene CSVs | `0.0 h / 5.0 h` âm verified; `8/24` dương (`0/5` Val); sai mapping `POS_07/08/17/18`; VN 10% cross-review `NOT VERIFIED`; rò rỉ cảnh `SCENE_0cb59466783f80a1` | `Human reviewer` + `Chủ dự án` |
| **MT2** | Detector benchmark | `PARTIAL` | `3f9ee7d8`: `runs/detect/runs/benchmarks/*` (`50` files: `yolov8n` 3 seed, `yolo11n` 2 seed) | Thiếu `yolo11n_seed42`, thiếu ≥2 kiến trúc (`YOLOv8s`/`YOLO11s`/`RT-DETR`), thiếu raw evidence B1/B2 & per-class FIRE/SMOKE + FPS | `Agent CV` + `Chủ dự án` (Lê Minh Thiên) |
| **MT3** | FAR/Recall/Delay | `BLOCKED` | `3f9ee7d8`: `FINAL_RELEASE_GATE.json`, `scientific_provenance_summary.json` | `phase_3_eligible=false`, `FAR=UNDEFINED`, OP `PROVISIONAL`, `official_far=null` | `Anti Agent` + `Agent CV` (chờ MT1) |
| **MT4** | Domain adaptation | `FAIL` | `3f9ee7d8`: `EVIDENCE_REGISTRY.json` (`L105–127`), `recovered/mt4/*`; local `final_gpu_handoff/comparison.json` | Cả 3 chiến lược pilot `seed=42` FAIL ngưỡng (tốt nhất Replay 20%: `+1.58 pp < +5 pp`, quên `-3.05 pp > 2 pp`); thiếu 3 seed & Independent Test | `Agent CV` + `Chủ dự án` (Lê Minh Thiên) |
| **MT5** | System performance | `PARTIAL` | `3f9ee7d8`: `CLOSURE_BENCHMARK_RESULTS.csv`, `soak_7200.json`, `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`; `fbd11dbe`: `V2_3` receipt | RTSP vật lý `NOT VERIFIED`; Telegram ảnh ≤5 s `NOT VERIFIED`; benchmark `main` chạy trên dirty diff `imgsz=416`; V2.3 chưa merge `main` | `Agent MLOps` + `Chủ dự án` (Mai Quốc Việt) |
| **Ablation** | Experimental study | `NOT_RUN` | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L130`); local `week6_ablation_results.csv` (`6/6 NOT_RUN`) | Bị chặn bởi Scientific Gate (`phase_3_eligible=false`) | `Agent CV` (chờ MT1) |
| **Export** | ONNX/OpenVINO/TensorRT | `PARTIAL` | Local `export_and_parity_report.json` (`48/48` ONNX & OpenVINO CPU parity); `3f9ee7d8:ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json` | TensorRT FP16 / ORT CUDA / OpenVINO GPU `BLOCKED_ENVIRONMENT`; parity chưa commit `main`; ONNX 416 ngoài repo | `Agent MLOps` |
| **Error analysis** | >=50 verified | `BLOCKED` | `3f9ee7d8:EVIDENCE_REGISTRY.json` (`L136–139`); `e1a48f2a`; local `runs/week6_m0_error_catalog_20261206_ebf22804/` | `0 / 50` human verified (`60` candidates, `14/60` trôi timestamp, `1/60` Val) | `Human reviewer` + `Agent QA` |
| **Regression** | Full suite | `PARTIAL` | `3f9ee7d8:FINAL_RC_REGRESSION_RECEIPT.json` (`816/821`); `fbd11dbe:broad.log` (`840/845`); local `fix-4` (`11 failed / 474`) | Bộ test fail-closed P0 Tuần 6 chưa hợp nhất và chạy full regression trên clean `main` | `Agent QA` |
| **Reproducibility** | Provenance | `PARTIAL` | `3f9ee7d8:FINAL_RELEASE_GATE.json` (`reproducibility_readiness: PARTIAL`) | 5 nhánh phân mảnh; benchmark `main` có `working_diff_sha256` bẩn; MT4 CPU không gắn `git_sha`; ONNX 416 ở private archive; B1/B2 thiếu raw logs | `Agent MLOps` + `Agent QA` |

---

## 12. Blockers P0 / P1 / P2

- **P0 (Chặn tuyệt đối nghiệm thu):** (1) Scientific Gate `BLOCKED` (`phase_3_eligible=false`, `0.0 h` âm verified, `0/5` Val dương, lệch `POS_07/08/17/18`, thiếu cross-review 10% VN, rò rỉ cảnh `SCENE_0cb59466783f80a1`); (2) `origin/main` vẫn chạy `validate_week6_gate.py` bản fail-open `921` dòng; (3) MT3 & Ablation bị khóa (`FAR = UNDEFINED`); (4) Error Analysis `0/50` verified.
- **P1 (Thiếu thực nghiệm / Fail ngưỡng / Môi trường):** (5) MT2 thiếu `yolo11n_seed42`, thiếu ≥2 kiến trúc (`YOLOv8s`/`YOLO11s`/`RT-DETR`) × 3 seed & raw evidence B1/B2; (6) MT4 `FAIL` ngưỡng trên GPU pilot 1 seed; (7) TensorRT FP16 `BLOCKED_ENVIRONMENT`, parity chưa commit `main`, RTSP vật lý & Telegram ảnh ≤ 5 s `NOT VERIFIED`; (8) 5 nhánh phân mảnh & thiếu full regression thống nhất trên clean `main`.
- **P2 (Báo cáo & Tái lập):** (9) Đồng bộ toàn bộ bảng metrics, phân tích lỗi, ablation, provenance manifest (clean `git_sha` + SHA-256) và Limitations trung thực sau P0+P1.

---

## 13. Human Actions Required (Con người bắt buộc thực hiện)

- **Chủ dự án (Mai Quốc Việt & Lê Minh Thiên):**
  1. Phê duyệt timeline mapping chính xác cho `POS_07`, `POS_08`, `POS_17`, `POS_18` (`.avi` gốc) và phê duyệt hợp nhất nhánh có chọn lọc vào `main` (loại file rác `-remote --heads origin`, loại bỏ `fix-4` bị nghẽn video >100 MB).
  2. Xác nhận nguồn camera RTSP vật lý (hoặc xác nhận bằng văn bản giới hạn phạm vi với GVHD) và trực tiếp đo/xác nhận ảnh cảnh báo Telegram trên điện thoại (`≤ 5 s`).
- **Human reviewer (2 người độc lập — KHÔNG giao AI):**
  3. Duyệt & ký đồng thuận cho ≥ 20 video dương (đủ `5/5` Val).
  4. Xem & xác nhận ≥ 5.0 giờ (`≥ 18.000 s`) video âm tính sạch (Cohort 12 mới có `1.4023 h`, cần bổ sung & duyệt thêm `≥ 3.60 h`).
  5. Kiểm tra chéo ≥ 10% tập khung hình VN (`≥ 312` ảnh) có Reviewer ID + quyết định xử lý `VN_POS_50/51` & cụm `SCENE_0cb59466783f80a1`.
  6. Duyệt & ký xác minh ≥ 50 lỗi Error Analysis (FP/FN/ambiguous + nguyên nhân).

---

## 14. Agent Actions Required & Task Breakdown (Section 16)

| ID | Công việc | Người phụ trách | Input | Dependency | Cách thực hiện | Test | Evidence | Acceptance |
|---|---|---|---|---|---|---|---|---|
| **P0-1** | Hợp nhất bản vá Gate fail-closed + test P0 lên clean `main` | `Agent QA` + `Chủ dự án` | `origin/main` (`3f9ee7d8`), `sync` (`5d9010b0`), `audit` (`e1a48f2a`) | None | Tạo nhánh sạch từ `3f9ee7d8`, đưa `validate_week6_gate.py` (`1.850` dòng) + test P0 + gói review (bỏ file rác), mở PR | `test_week6_gate_fail_closed.py`, `test_sec_f1_*`, `test_week6_manifest_hash_parity.py` | Clean SHA, pytest log exit `0`, SHA-256 Gate | `allow_unverified_eof=False`, `trust_root_blocker=True`, 100% Gate tests PASS |
| **P0-2** | Human review MT1 (dương, âm ≥5h, `POS_07/08/17/18`, VN 10% cross-review, cảnh trùng) | `Human reviewer` + `Chủ dự án` | Video gốc, `events.jsonl`, `negative_videos_manifest.json`, `split_manifest.csv` | P0-1 | Con người sửa mapping `.avi`, duyệt 2 người ≥20 dương (`5/5` Val), duyệt ≥5.0h âm sạch, cross-review ≥312 ảnh VN, khóa split sạch | `validate_week6_gate.py` + `test_validation_gate.py` | `validation_gate_result.json` + SHA-256 manifests | `phase_3_eligible=true`, `exposure >= 5.0 h`, `positive_val >= 5`, `cross_review_10_percent=VERIFIED` |
| **P1-1** | Hoàn tất MT2 (≥4 kiến trúc × 3 seed + raw B1/B2 + per-class FIRE/SMOKE & FPS) | `Agent CV` | `data_dfire.yaml` (split gốc), `train_benchmarks.py`, `baselines/*` | None | Train `yolo11n` seed 42; train `yolov8s`, `yolo11s`, `rtdetr-l/r18` × 3 seed trên GPU; eval xuất per-class FIRE/SMOKE & FPS; chạy B1/B2 xuất raw JSON/logs | `test_detector_accounting.py` + schema check | `results.csv`, `best.pt` SHAs, `mt2_summary.json`, B1/B2 raw logs | ≥4 kiến trúc × 3 seed `mAP@0.5 ≥ 0.75`, tách detection vs classification |
| **P1-2** | Chạy MT3 + Week 6 Ablation trên Val xác minh & khóa OP OFFICIAL | `Agent CV` + `Anti Agent` | `validation_gate_result.json` (`true`), M0 (`f3631798...`), `week6_protocol.yaml` | **P0-2 (Bắt buộc)** | Chạy `run_week6_ablation.py --split val` cho `imgsz`, `conf`, `K/N`, `Day/Night`, `feature`, `ROI/cooldown`; đóng băng OP + config hash trước Test | `test_week6_ablation_execution_guard.py`, `test_week6_event_metrics.py`, `test_temporal_verifier_bytetrack.py` | `week6_ablation_results.csv`, raw JSONL, `operating_point_official.json` | FAR giảm ≥50% (`exposure ≥5h`), Recall giảm ≤5 pp, Delay ≤10 s, OP khóa trước Test |
| **P1-3** | Thực nghiệm MT4 đủ 3 chiến lược × 3 seed trên VN sạch | `Agent CV` | M0 (`f3631798...`), VN split sạch (P0-2), D-Fire | P0-2 | Tinh chỉnh LR/schedule/BN-freeze/replay 20% trên Val, train đủ 3 chiến lược × 3 seed GPU, eval Val + 1 lần Independent Test | `test_domain_adaptation.py` | `training_receipt.json` (gắn `git_sha`, freeze hash, replay ratio), `comparison_3seed.json` | VN `+≥5 pp`, D-Fire quên `≤2 pp` (hoặc báo cáo trung thực `FAIL` ngưỡng kèm nguyên nhân) |
| **P1-4** | Export & Parity đầy đủ (ONNX, OpenVINO, TensorRT FP16) | `Agent MLOps` | M0 (`f3631798...`), máy GPU có TensorRT + OpenVINO + ORT | P0-1 | Xuất, load, inference, verify numerical parity (`IoU ≥ 0.99` FP32) & benchmark tách 5 trạng thái; cấm fallback PyTorch; commit manifest lên `main` | `test_onnx_cpu_backend.py`, `test_week6_model_inputs.py` | `week6_export_manifest.json`, `week6_model_parity_results.csv`, model SHAs | Đủ ONNX + OpenVINO + TensorRT FP16, `0` fallback âm thầm |
| **P1-5** | Sửa 14 ca trôi PTS & Human verify ≥50 lỗi Error Analysis | `Agent QA` + `Human reviewer` | `error_cases_catalog_m0.csv`, video gốc | None | `Agent QA` sửa trích xuất frame theo PTS chính xác & bổ sung mẫu Val; `Human reviewer` duyệt & ký ≥50 ca | `test_week6_infrastructure.py` | `data/error_cases_catalog_verified.csv` + image SHAs | `verified_count >= 50` có Reviewer ID, `0` trôi timestamp |
| **P1-6** | Hợp nhất V2.3, Benchmark MT5 clean SHA (RTSP thật + Telegram) & Full Regression | `Agent MLOps` + `Agent QA` + `Chủ dự án` | `fbd11dbe`, export P1-4, RTSP thật, Telegram `.env` | P0-1, P1-4 | Merge V2.3 vào `main`; đo 1/2/4-cam GPU/CPU trên clean SHA; đo RTSP thật (tách bảng synthetic); đo Telegram điện thoại ≤5 s; chạy full pytest | Full pytest suite + RTSP/SQLite/Telegram tests | `MT5_CLEAN_BENCHMARK.json`, `TELEGRAM_RECEIPT.json`, `REGRESSION_CLEAN_MAIN.json` | GPU ≥15 FPS & CPU ≥5 FPS slowest; soak ≥2h; Telegram ≤5 s; full regression `0 failed` |
| **P2-1** | Tổng hợp báo cáo nghiệm thu Tuần 6 & Audit đối chiếu cuối | `Anti Agent` + `Chủ dự án` | Toàn bộ raw receipts từ P0 & P1 | P0-2, P1-1..P1-6 | Sinh bảng metrics, error analysis, ablation, reproducibility manifest & Limitations; `Anti Agent` kiểm toán chéo lần cuối | Full pytest + `validate_week6_gate.py` | Báo cáo Tuần 6 gắn 100% SHA & clean commit | 100% số liệu khớp raw artifact, Gate `PASS`, 0 xung đột |

---

## 15. Exact Proposed Commands

```powershell
# [P0-1] Tích hợp sạch bản vá fail-closed Gate (sau khi chủ dự án duyệt)
git checkout -b integration/week6-gate-hardening origin/main
git checkout origin/sync/fix4-all-files-20261207 -- scripts/validate_week6_gate.py scripts/build_week6_failure_catalog.py tests/test_week6_gate_fail_closed.py tests/test_sec_f1_windows_reparse_and_invariants.py tests/test_week6_manifest_hash_parity.py

# [P0-2] Chạy lại Scientific Gate sau khi con người hoàn tất review MT1
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/validate_week6_gate.py --gt-worksheet runs/audits/week6/validation_gt_review_worksheet.csv --events-jsonl data/ground_truth/events.jsonl --neg-manifest runs/audits/week6/validation_negative_review_manifest.csv --split-manifest datasets/vn_dataset/split_manifest.csv --far-recon runs/audits/week6/far_exposure_reconciliation.json --output-dir runs/audits/week6

# [P1-1] Bổ sung MT2 còn thiếu (máy GPU)
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/train_benchmarks.py --models yolo11n --seeds 42 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/train_benchmarks.py --models yolov8s yolo11s rtdetr-l --seeds 42 123 456 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
D:\DACN_NCKH\.venv\Scripts\python.exe baselines/evaluate_b1.py
D:\DACN_NCKH\.venv\Scripts\python.exe baselines/evaluate_b2.py

# [P1-2] Ablation Tuần 6 (CHỈ CHẠY KHI validation_gate_result.json có phase_3_eligible=true)
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/run_week6_ablation.py --plan configs/research/week6_experiment_plan.json --protocol configs/experiments/week6_protocol.yaml --split val --output-dir runs/benchmarks/week6_ablation

# [P1-3] MT4 Domain Adaptation (3 chiến lược x 3 seed trên VN sạch)
D:\DACN_NCKH\.venv\Scripts\python.exe src/domain_adaptation/train_da.py --weights runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt --epochs 30 --batch 8 --imgsz 640 --output-dir runs/domain_adaptation_v2
D:\DACN_NCKH\.venv\Scripts\python.exe src/domain_adaptation/eval_da.py --baseline runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt --da-full runs/domain_adaptation_v2/da_full.pt --da-freeze runs/domain_adaptation_v2/da_freeze.pt --da-replay runs/domain_adaptation_v2/da_replay.pt --vn-yaml data_vn.yaml --dfire-yaml data_dfire.yaml

# [P1-4] Export & Parity ONNX / OpenVINO / TensorRT
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/export_and_benchmark_models.py --output-dir runs/benchmarks/week6_export_benchmarks --warmup 50 --frames 200 --imgsz 640
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/export_verified_onnx.py --export --weights runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt

# [P1-6] Telegram receipt & Full Regression trên clean main
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/collect_telegram_receipt.py
D:\DACN_NCKH\.venv\Scripts\python.exe scripts/verify_telegram_receipt.py
D:\DACN_NCKH\.venv\Scripts\python.exe -m pytest -ra --durations=20 -m "not hardware and not external_service and not stability"
```

---

## 16. Test Plan

1. **Unit & Gate Fail-Closed:** `pytest -v -rs tests/test_validation_gate.py tests/test_week6_gate_fail_closed.py tests/test_sec_f1_windows_reparse_and_invariants.py tests/test_week6_manifest_hash_parity.py tests/test_fix4_evidence_gates.py`
2. **TemporalVerifier, ByteTrack & Ablation Guards:** `pytest -v tests/test_temporal_verifier_bytetrack.py tests/test_temporal_features.py tests/test_week6_ablation_execution_guard.py tests/test_week6_event_metrics.py tests/test_week6_cohort.py`
3. **Export / ONNX / CUDA / DA:** `pytest -v tests/test_onnx_cpu_backend.py tests/test_week6_model_inputs.py tests/test_detector_accounting.py tests/test_domain_adaptation.py`
4. **Multi-camera / RTSP / SQLite / Telegram:** `pytest -v tests/test_camera_tracker_isolation.py tests/test_week7_camera.py tests/test_week7_database.py tests/test_telegram_receipt.py tests/test_telegram_reconnect.py tests/test_week7_telegram.py`
5. **Full Regression (Bắt buộc trên clean SHA cuối cùng):** `pytest -ra --durations=20 -m "not hardware and not external_service and not stability"` (kèm riêng lượt `-m hardware` trên máy GPU có camera/RTSP và lưu full raw log + SHA-256 + exit code `0`).

---

## 17. Acceptance Criteria (Điều kiện công nhận PASS Tuần 6)

1. `main` là một clean commit SHA duy nhất đã hợp nhất Gate fail-closed + V2.3 + toàn bộ raw receipts.
2. Scientific Gate `PASS` (`phase_3_eligible=true`: `≥20` video dương xác minh gồm `5/5` Val, `≥5.0 h` âm tính sạch, `≥10%` cross-review VN, `0` rò rỉ split).
3. MT2 đủ ≥4 kiến trúc × 3 seed (`mAP@0.5 ≥ 0.75`) + raw B1/B2.
4. MT3 & Ablation chạy thật trên Val xác minh, khóa OP `OFFICIAL` trước Test, đạt FAR `-≥50%`, Recall `-≤5 pp`, Delay `≤10 s`.
5. MT4 đủ 3 chiến lược × 3 seed có raw receipts (đạt ngưỡng hoặc báo cáo trung thực giới hạn).
6. Export đủ ONNX + OpenVINO + TensorRT FP16 có parity + không fallback âm thầm; MT5 đạt slowest GPU `≥15 FPS`, CPU `≥5 FPS`, soak `≥2h`, phân rõ RTSP vật lý vs giả lập, Telegram ảnh `≤5 s`.
7. Error Analysis `≥50` lỗi human-verified; Full Regression `0 failed` (exit `0`).

---

## 18. Final Verdict

### Trạng thái tổng thể Tuần 6: **`BLOCKED`**

- **Tuần 6 đã hoàn thành chưa?** **CHƯA (`BLOCKED` / `NOT COMPLETE`).**
- **Có đủ bằng chứng nghiệm thu không?** **KHÔNG (`NO`).** Không có bất kỳ hạng mục nào trong 10 dòng Acceptance Table đạt `VERIFIED`/`PASS` toàn phần (`0/10 PASS`).
- **Tiêu chí nào PASS thực sự?** **0/10** đạt PASS trọn vẹn theo đề cương (chỉ có các phần con đã `VERIFIED`: `yolov8n` 3 seed & `yolo11n` 2 seed trên D-Fire; synthetic MediaMTX RTSP + Docker staging + 2h soak; parity ONNX/OpenVINO CPU cục bộ chưa commit `main`; broad pytest loại trừ hardware trên `main`/`v2.3`).
- **Tiêu chí nào FAIL?** **MT4** (cả 3 chiến lược pilot `seed=42` đều dưới ngưỡng: tốt nhất `replay_20_percent` chỉ `+1.58 pp < +5 pp` VN và quên `-3.05 pp > 2 pp` D-Fire).
- **Tiêu chí nào BLOCKED?** **MT1**, **MT3** (`FAR = UNDEFINED`), **Ablation** (`NOT_RUN` do Gate), **Error Analysis** (`0/50` verified), và **Scientific Gate** (`phase_3_eligible = false`).
- **Cần con người làm gì?** Chủ dự án + 2 Human reviewer phải trực tiếp: sửa ánh xạ `POS_07/08/17/18`, duyệt đồng thuận ≥20 video dương (`5/5` Val), duyệt ≥5.0 h video âm sạch, cross-review ≥10% ảnh VN & xử lý rò rỉ cảnh, xác minh ≥50 lỗi Error Analysis, cung cấp/xác nhận RTSP vật lý & Telegram ảnh điện thoại ≤5 s, và phê duyệt PR hợp nhất nhánh.
- **Cần agent nào làm gì?**
  - `Agent QA`: hợp nhất bản vá fail-closed Gate + test P0 vào `main`, sửa `14/60` ca trôi PTS Error Analysis, chạy full regression trên clean SHA.
  - `Agent CV`: hoàn tất `yolo11n_seed42` + ≥2 kiến trúc MT2 × 3 seed + raw B1/B2; chạy MT4 3 seed trên VN sạch; chạy MT3 & Ablation **sau khi P0-2 mở Gate**.
  - `Agent MLOps`: hoàn tất Export/Parity/Benchmark TensorRT FP16 + commit parity ONNX/OpenVINO lên `main`, hợp nhất V2.3, chạy benchmark MT5 trên clean SHA & đóng gói provenance.
  - `Anti Agent`: kiểm toán chéo lần cuối (read-only) sau khi P0+P1 hoàn tất để đối chiếu 100% raw artifacts trước nghiệm thu.
- **Thứ tự hoàn thành tối ưu là gì?**  
  **`P0-1` (Hợp nhất Gate fail-closed)** → song song **`P0-2` (Human review MT1)** + **`P1-1` (MT2)** + **`P1-4` (Export/TensorRT)** + **`P1-5` (Sửa PTS & review ≥50 lỗi)** → ngay khi `P0-2` đạt `phase_3_eligible=true` chạy song song **`P1-2` (MT3 + Ablation)** + **`P1-3` (MT4 3 seed)** + **`P1-6` (V2.3 + MT5 clean SHA + Telegram + Full Regression)** → **`P2-1` (Báo cáo nghiệm thu & Audit cuối)**.
