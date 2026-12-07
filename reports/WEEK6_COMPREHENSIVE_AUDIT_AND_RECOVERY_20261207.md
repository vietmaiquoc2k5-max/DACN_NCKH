# ANTI AGENT — BÁO CÁO KIỂM TOÁN TOÀN DIỆN & PHỤC HỒI NGHIỆM THU TUẦN 6 FIREWATCH (READ-ONLY)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Thời điểm xác minh live:** `2026-12-07T23:36+07:00`
- **Chính sách:** STRICT READ-ONLY — Chỉ đọc commit, diff, tree, source, tests, configs, manifests, receipts và artifacts. Không chỉnh sửa mã nguồn/dữ liệu nghiên cứu, không nâng trạng thái `BLOCKED`/`HOLD`/`PENDING`/`FAIL` thành `PASS`.

---

## 1. Executive Summary

- **Trạng thái nghiệm thu Tuần 6:** **`BLOCKED`** (**CHƯA HOÀN THÀNH**).
- **Đối chiếu snapshot tham chiếu (`3f9ee7d8`, 07/12/2026):** `origin/main` vẫn dừng ở `3f9ee7d8858c18059e56915224c8f3715382bdb3` (PR #7 Docker acceptance), trong khi các tiến triển mới hơn nằm rời rạc trên 3 nhánh chưa merge (`optimization/firewatch-v2` `+11` commits, `sync/fix4-all-files-20261207` `+4` commits, `audit/week6-human-review-20261206` `+1/-9`) và nhánh local `fix-4` (không thể push do 6 video >100 MB).
- **Phát hiện mâu thuẫn bằng chứng trên chính `origin/main` (`3f9ee7d8`):**
  1. `FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md` thực chất là snapshot lịch sử ngày `29/11/2026` (`cbb0ad36`, `run_20261129_cbb0ad36`), chưa phản ánh Docker ONNX CPU staging (`1805836e`) lẫn V2.3 (`fbd11dbe`), nhưng các blocker khoa học cốt lõi (Gate, MT1, MT2, MT3, MT4, Ablation, Error Analysis) **vẫn giữ nguyên chưa được giải quyết**.
  2. `deliverables/week8/validation/CLOSURE_INTEGRATION_RECEIPT.json` (`cd404ea4`) ghi `"docker": "BLOCKED"` và `"telegram_phone_receipt": "USER_CONFIRMED"`, mâu thuẫn với `deliverables/week8/validation/FINAL_RELEASE_GATE.json` (`3f9ee7d8`) ghi `"docker": "PASS_STAGING_SYNTHETIC_RTSP"` và `"telegram_phone_receipt": "DEFERRED_BY_USER"` (`phone_photo_target: "NOT_VERIFIED"`).
  3. `3f9ee7d8:scripts/validate_week6_gate.py` (`921` dòng, `blob a0ab6f99`) vẫn còn **2 lỗi fail-open P0** (`allow_unverified_eof=True`, `sha_match=True` khi file thiếu trên đĩa); bản fail-closed `1.850` dòng (`blob fbb40d34`) mới chỉ nằm trên `sync/fix4-all-files-20261207` và `fix-4`.
  4. `.github/workflows/ci.yml` trên `main` chỉ chạy `unittest discover` + `7` file pytest chọn lọc, **không chạy full pytest suite** và **không chạy các test fail-closed Gate**.

---

## 2. Latest Commit and Branch Verification (Live `git ls-remote --heads origin`, exit `0`)

| Nhánh | Remote / Local | Full HEAD SHA | Thời gian | Merge-base vs `origin/main` | Ahead / Behind vs `origin/main` |
|---|---|---|---|---|---|
| `origin/main` | Remote | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `2026-12-07T16:54:58+07:00` | `3f9ee7d8858c` | `0 / 0` |
| `origin/sync/fix4-all-files-20261207` | Remote + Local `HEAD` | `0db764364ffb8fc166761320e44e2a8321d57c8a` | `2026-12-07T23:27+07:00` | `3f9ee7d8858c` | `+4 / 0` |
| `origin/optimization/firewatch-v2` | Remote | `fbd11dbe00dca1caec70f87b232963637e5321f3` | `2026-12-07T20:39:12+07:00` | `3f9ee7d8858c` | `+11 / 0` |
| `origin/audit/week6-human-review-20261206` | Remote | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `2026-12-06T21:34:54+07:00` | `a829ced69072` | `+1 / -9` |
| `origin/publish/week6-hardening` | Remote | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `2026-11-30T17:02:53+07:00` | `7d6cb0ac3800` | `0 / -42` |
| `origin/release/week6-engineering-selective` | Remote | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | `2026-11-30T16:07:01+07:00` | `dd46fc22fbbc` | `0 / -66` |
| `fix-4` | **Local-only (không có trên `origin`)** | `ac2ad282caa8b79a755cd6994070ce93821b2e95` | `2026-12-07T21:30:14+07:00` | `0275afeb5456` | `+9 / -67` |
| `main` (local) | Local (cũ) | `2f768050edb8e5bbd062ff20747df1df2673de51` | `2026-11-15T19:13:42+07:00` | `2f768050edb8` | `0 / -89` |

**Kiểm tra danh mục tệp Mục 7 trên `3f9ee7d8`:** Toàn bộ đều `FOUND` (`0` `NOT_FOUND`): `FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md`, `configs/experiments/week6_protocol.yaml`, `deliverables/week8/validation/ARTIFACT_RECOVERY_REPORT.md`, `deliverables/week8/validation/DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`, `deliverables/week8/validation/DOCKER_ONNX_STAGING_RECEIPT.json`, `deliverables/week8/validation/CLOSURE_INTEGRATION_RECEIPT.json`, `deliverables/week8/validation/ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json`, `.github/workflows/ci.yml`, `docker-compose.yml`, `README.md`, `DeCuong_NCKH_PhatHienChay_Camera.docx`.

---

## 3. Commit Changes Since Previous Snapshot (`3f9ee7d8`)

- **Trên `origin/main`:** `0` commit mới sau `3f9ee7d8`. (Chú ý: PR #7 `3f9ee7d8` thực tế là merge no-op đối với `parent1=53e02509` vì commit `fix(docker): ...` đã được cherry-pick thành `1805836e` + `3be7c07d` trước đó).
- **Thay đổi mới hơn `3f9ee7d8` nhưng CHƯA tích hợp vào `main`:**
  1. `origin/optimization/firewatch-v2` (`a7a4d83a` → `fbd11dbe`, `+11` commits): CUDA micro-batch scheduler, `FramePacket`, tối ưu ONNX CPU threads, benchmark RTSP 1/4/9 camera (`imgsz=640`, GPU `23.91–24.00 FPS`, ONNX CPU `14.15–14.80 FPS` cho 4 cam, `5.77 FPS` cho 9 cam) và broad pytest `840 passed, 0 failed`.
  2. `origin/sync/fix4-all-files-20261207` (`e44d85e4` → `0db76436`, `+4` commits): đưa bản cứng fail-closed `scripts/validate_week6_gate.py` (`1.850` dòng), bộ test P0 (`test_week6_gate_fail_closed.py`, `test_sec_f1_*`, `test_week6_manifest_hash_parity.py`) và 3 báo cáo kiểm toán ngày 07/12/2026 lên nền `3f9ee7d8` (chứa 1 file rác `-remote --heads origin` cần loại khi tích hợp).
  3. `origin/audit/week6-human-review-20261206` (`e1a48f2a`): gói 13 file blind review M0 & Gate blockers.
  4. **Local untracked (`runs/`):** `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json` (ONNX & OpenVINO CPU parity `48/48` frame — mới hơn báo cáo `cbb0ad36` từng ghi `BLOCKED_ENVIRONMENT`), và `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.json`.

---

## 4. MT1–MT5 Acceptance Matrix (Phase C Gap Analysis)

| Requirement | Expected Threshold | Current Evidence (Commit / Path / SHA / Run ID) | Actual Result | Status | Blocker | Required Action | Responsible |
|---|---|---|---|---|---|---|---|
| **MT1** Dataset & GT | D-Fire; ≥20 pos videos; ≥5h neg noise videos; ≥1.000 VN frames; ≥10% cross-review; video split; SHA & near-dup | `3f9ee7d8`: `events.jsonl`, `negative_videos_manifest.json`, `split_manifest.csv`, `scientific_provenance_summary.json`; `73034262`: duplicate/scene CSVs | `8/24` pos `cross_verified` (`0/5` Val); **`0.0 h / 5.0 h`** neg human-verified (`79/79 PENDING`, `3.446 h` nhiễm train, `2` truncated); VN `3.121` f nhưng `cross_review_10_percent = NOT_VERIFIED`, trùng `VN_POS_50=51`, rò rỉ cảnh `SCENE_0cb59466783f80a1` | `BLOCKED` | Thiếu human verification dương/âm/VN, sai mapping `POS_07/08/17/18`, rò rỉ cảnh | Duyệt 2 người ≥20 dương (`5/5` Val), ≥5.0 h âm sạch, sửa mapping `.avi`, cross-review ≥10% VN, làm sạch split | Human reviewer + Chủ dự án |
| **MT2** Detector benchmark | ≥4 architectures (YOLOv8, YOLO11, RT-DETR) + B1 + B2; D-Fire `mAP@0.5 ≥ 0.75`; 3 seeds `mean ± std`; per-class FIRE/SMOKE; FPS | `3f9ee7d8`: `runs/detect/runs/benchmarks/*` (`50` files); `docs/baseline_b1_report.md`, `baseline_b2_report.md` | Chỉ **2/4 kiến trúc** có raw `results.csv`+`best.pt`: `yolov8n` 3 seed (`0.7651 ± 0.0026`), `yolo11n` **2 seed** (`0.7629 ± 0.0004`, thiếu `seed42`); **0** `YOLOv8s`/`YOLO11s`/`RT-DETR`; B1/B2 thiếu raw logs/SHA (B2 chỉ classification 200 ảnh) | `PARTIAL` | Thiếu ≥2 kiến trúc, thiếu `yolo11n_seed42`, thiếu raw B1/B2 & per-class FIRE/SMOKE | Train `yolo11n_seed42` + ≥2 kiến trúc × 3 seed; chạy B1/B2 xuất raw JSON/logs & bảng per-class + FPS | Agent CV + Lê Minh Thiên |
| **MT3** Temporal verification | FAR `-≥50%`, Event Recall `-≤5 pp`, Mean Delay `≤10 s`; OP chọn trên Val, khóa trước Test | `3f9ee7d8`: `FINAL_RELEASE_GATE.json`, `scientific_provenance_summary.json`, `configs/experiments/week6_protocol.yaml` | `phase_3_eligible = false`, `exposure = 0.0 h` ⇒ **`FAR = UNDEFINED`**; OP `conf=0.35, K=3, N=8, feat=0.02, cooldown=5s, gap=2s` vẫn `PROVISIONAL` / `UNLOCKED`, `official_far = null` | `BLOCKED` | Gate `BLOCKED`; tuyệt đối không chạy Phase 3 hoặc dùng Tuần 4 chưa xác minh | Mở Gate (MT1) → chạy ablation/eval trên Val → khóa OP `OFFICIAL` → chạy Test | Agent CV (chờ Gate PASS) |
| **MT4** Domain adaptation | 3 chiến lược (Full / Freeze / Freeze+Replay 20% D-Fire); VN `+≥5 pp`; D-Fire giảm `≤2 pp`; đúng protocol | `3f9ee7d8`: `EVIDENCE_REGISTRY.json` (`L105–127`), `recovered/mt4/*`; local `final_gpu_handoff/comparison.json` (`strategy_c_best.pt` `356a288f...`) | GPU pilot `seed=42` (`585/201` VN, `12.409/2.547` D-Fire, Replay `147` ảnh = `20.08%`, `0` Test): Full (`-0.12/-4.02 pp`), Freeze (`-0.54/-2.60 pp`), Replay (`+1.58 pp < +5 pp`, **`-3.05 pp > 2 pp`**). CPU run chỉ xong Freeze (`30` ep), Full dừng `10/30` | `FAIL` | Cả 3 chiến lược pilot `FAIL` ngưỡng; mới có 1 seed; chưa có Independent Test | Tinh chỉnh LR/BN-freeze/replay trên VN sạch, chạy đủ 3 seed + Independent Test, commit raw receipts | Agent CV + Lê Minh Thiên |
| **MT5** Multi-camera & deployment | ≥4 RTSP cams; GPU ≥15 FPS/stream; CPU ≥5 FPS/stream (ONNX/OV); Telegram ảnh điện thoại ≤5 s; SQLite; Docker; soak ≥2h | `3f9ee7d8`: `CLOSURE_BENCHMARK_RESULTS.csv`, `soak_7200.json`, `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`; `fbd11dbe`: `V2_3` receipt | **Synthetic RTSP `main`** (`imgsz=416`, dirty diff `29ec79eb`): GPU `20.74–20.97`, ONNX CPU `10.66–10.72`, soak 2h `21.04 FPS` (exit `0`, SQLite `ok`). **Docker CPU staging** (`1805836e`, `320x240@12FPS`, `416`): `9.73–10.04 FPS`. **V2.3** (`fbd11dbe`, chưa merge): GPU `640` `23.91–23.96`, CPU `14.15–14.80`. **Local AVI `640` RTX 4050**: `12.70–12.78 FPS` (`<15`); lịch sử PyTorch `cbb0ad36`: GPU `5.05` / CPU `1.39`. **Physical RTSP & Telegram ≤5 s:** `NOT_VERIFIED` | `PARTIAL` | Chưa có RTSP vật lý; Telegram `DEFERRED_BY_USER` (`NOT_VERIFIED`); benchmark `main` dirty diff & `416`; V2.3 chưa merge | Merge V2.3, chạy benchmark clean SHA (`640`), đo RTSP thật (tách bảng synthetic), đo Telegram ảnh tới điện thoại ≤5 s | Agent MLOps + Mai Quốc Việt |

---

## 5. Scientific Gate Audit

- **Trạng thái hiện tại:** `BLOCKED` (`phase_3_eligible = false`, `operating_point = PROVISIONAL`, `lock_status = UNLOCKED`, `official_far = null`).
- **Kiểm tra tính fail-closed của code Gate:**
  - `origin/main` (`3f9ee7d8:scripts/validate_week6_gate.py`, `921` dòng, `blob a0ab6f99`): **KHÔNG FAIL-CLOSED** — còn 2 lỗ hổng P0 (`allow_unverified_eof=True` tại `L520`, `sha_match=True` khi file thiếu tại `L477`; `trust_root_blocker=False`, `sec_f1_checks=False`).
  - `sync/fix4-all-files-20261207` (`0db76436:scripts/validate_week6_gate.py`, `1.850` dòng, `blob fbb40d34`): **ĐÃ FAIL-CLOSED** (`allow_unverified_eof=False`, `trust_root_blocker=True`, `sec_f1_checks=True`), nhưng **chưa được merge vào `main`**.
- **Điều kiện chặn Phase 3:** `scripts/run_week6_ablation.py` đã có guard fail-closed chặn tạo output/nạp model khi `phase_3_eligible=false`.

---

## 6. Dataset / Ground Truth Provenance Audit (P0 Per-Video Table)

### A. Toàn bộ 24 video dương tính (`3f9ee7d8:data/video_dataset_list.csv` + `data/ground_truth/events.jsonl`)

| ID | Source file (`.avi`) | Duration | FPS | Frames | PTS / Offset Status | Label Status | Reviewer (`a1` / `a2`) | Cross-review | Gate Eligibility |
|---|---|---:|---:|---:|---|---|---|---|---|
| `POS_02` | `posVideo10.869.avi` | `7.84 s` | `29.97` | `235` | Trong biên | `fire_pos` / `cross_verified` | `annotator_01` / `annotator_02` | `VERIFIED` | Đạt (không thuộc 5 Val) |
| `POS_03` | `posVideo11.870.avi` | `11.87 s` | `15.0` | `178` | Trong biên | `fire_pos` / `cross_verified` | `annotator_01` / `annotator_02` | `VERIFIED` | Đạt (không thuộc 5 Val) |
| `POS_04` | `posVideo2.871.avi` | `17.02 s` | `29.97` | `510` | Trong biên | `fire_pos` / `cross_verified` | `annotator_01` / `annotator_02` | `VERIFIED` | Đạt |
| `POS_05` | `posVideo3.872.avi` | `12.71 s` | `29.97` | `381` | Trong biên | `fire_pos` / `cross_verified` | `annotator_01` / `annotator_02` | `VERIFIED` | Đạt |
| `POS_10` | `posVideo8.877.avi` | `17.12 s` | `29.97` | `513` | Trong biên | `fire_pos` / `cross_verified` | `annotator_01` / `annotator_02` | `VERIFIED` | Đạt |
| `POS_12` | `testpos01.817.avi` | `16.96 s` | `24.0` | `407` | Trong biên | `smoke_pos` / `cross_verified` | `annotator_01` / `annotator_02` | `VERIFIED` | Đạt |
| `POS_23` | `testpos12.828.avi` | `12.12 s` | `29.94` | `363` | Trong biên | `smoke_pos` / `cross_verified` | `annotator_01` / `annotator_02` | `VERIFIED` | Đạt |
| `POS_24` | `testpos13.829.avi` | `15.48 s` | `29.97` | `464` | Trong biên | `smoke_pos` / `cross_verified` | `annotator_01` / `annotator_02` | `VERIFIED` | Đạt |
| `POS_07` | `posVideo5.874.avi` | `80.28 s` | `29.97` | `2406` | **VƯỢT BIÊN `+6.400 s` trên MP4 ghim sai** | `fire_pos` / `pending_verification` | `annotator_01` / `None` | `BLOCKED` | **KHÔNG ĐẠT (Val)** |
| `POS_08` | `posVideo6.875.avi` | `25.80 s` | `10.0` | `258` | **VƯỢT BIÊN `~15.094 s` (FIRE+SMOKE) trên MP4 ghim sai** | `fire_pos` / `pending_verification` | `annotator_01` / `None` | `BLOCKED` | **KHÔNG ĐẠT (Val)** |
| `POS_17` | `testpos06.822.avi` | `20.10 s` | `10.0` | `201` | Trong biên (ghim nhầm `VN_POS_17.mp4`) | `smoke_pos` / `pending_verification` | `annotator_01` / `None` | `BLOCKED` | **KHÔNG ĐẠT (Val)** |
| `POS_18` | `testpos07.823.avi` | `70.10 s` | `10.0` | `701` | Trong biên (ghim nhầm `VN_POS_18.mp4`) | `smoke_pos` / `pending_verification` | `annotator_01` / `None` | `BLOCKED` | **KHÔNG ĐẠT (Val)** |
| `POS_01,06,09,11,13–16,19–22` (`12` video) | `posVideo1/4/7/9`, `testpos02–05/08–11.avi` | `21.47–109.58 s` | `4.69–30.0` | `293–1964` | Chưa kiểm PTS từng clip | `pending_verification` | `annotator_01` / `None` | `NOT_VERIFIED` | **KHÔNG ĐẠT** |

*(SHA-256 từng file `.avi` chưa được ghi cột trong `video_dataset_list.csv` → `NOT_VERIFIED` ở bảng catalog gốc; chỉ 4 clip Val được pin SHA trong forensic report).*

### B. Tổng hợp 79 video âm tính (`3f9ee7d8:data/negative_videos_manifest.json`)
- **Tổng số:** `79` video (có `sha256` từng file, ví dụ `VN_NEG_01` `2a149fd6839b`, `VN_NEG_03` `25fda9ea2b1c`, `VN_NEG_04` `eb242b46c304`, `VN_NEG_10` `3ed5b015393c`...); **Split = `None` cho `79/79` video trong manifest**.
- **Trạng thái kỹ thuật / EOF:** `19` `VALID` (`NORMAL_EOF`), `60` `NEEDS_REVIEW` (trong đó `2` bị `TRUNCATED_STREAM`: `VN_NEG_10` thiếu `3.248` f và `VN_NEG_48` thiếu `5.912` f; Cohort 12 = `1.4023 h`, HOLD `VN_NEG_44`/`45`).
- **Trạng thái review con người:** **`79 / 79` `PENDING_HUMAN_REVIEW`**, `0` cross-review, `3.4460 h` bị nhiễm tập train ⇒ **Admissible FAR exposure = `0.0 h` (`0 / 18.000 s`)**, **Gate eligibility = `0 / 79`**.

---

## 7. Ablation Status

- **Trạng thái:** `NOT_RUN` (bị chặn bởi Gate `phase_3_eligible = false`).
- `runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_ablation_results.csv`: 6/6 biến thể `NOT_RUN` (`VALIDATION_GATE_BLOCKED_AND_PHASE3_NOT_APPROVED`). `9` dry-run lịch sử và `p4_synthetic_event_ablation.json` (`SYNTHETIC_ONLY`) không tính là thực nghiệm.

---

## 8. Export / Parity Status

- **Trạng thái:** `PARTIAL`.
- **Đã đạt cục bộ (local `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json`, CHƯA commit `main`):** Từ M0 `f3631798...` (`{0: smoke, 1: fire}`, LetterBox `640`, NMS `conf=0.35, iou=0.70, max_det=25`), **ONNX FP32 b1** (`ba08172a...`, `opset 17`, static `[1,3,640,640]`) & **b4** (`35ad5933...`) và **OpenVINO CPU FP32 b1** (`3c6da38c...`) đạt `Exported` + `Loaded` + `Inference tested` + `Parity verified` (`48/48` frame, `42/42` det, `min_iou = 0.999997`, `max_conf_delta ≤ 1.85e-6`, provider thực `CPUExecutionProvider` / `OpenVINO CPU`, không fallback PyTorch).
- **Chưa đạt / Bị chặn:** **TensorRT FP16** (`No module named 'tensorrt'`, thiếu `trtexec`/`nvcc`), **ORT CUDA EP** (`onnxruntime 1.20.1` thiếu CUDA EP — cần `onnxruntime-gpu`), **OpenVINO GPU** (`available_devices=['CPU']`) đều `BLOCKED_ENVIRONMENT`. File ONNX `416` (`4b8db0e5...`) nằm ngoài repo (`FIREWATCH_PRIVATE_ARCHIVE`), `NOT_VERIFIED` parity trong repo.

---

## 9. Performance Benchmark Status

- **Trạng thái:** `PARTIAL` (đạt trên synthetic RTSP, chưa đạt trên local AVI `640` RTX 4050 và chưa có camera RTSP vật lý + Telegram ≤ 5 s):
  - **Local file AVI PyTorch (lịch sử `cbb0ad36`):** Model-only CUDA `29.01 ± 1.53`, CPU `5.72 ± 0.74`; 4-cam slowest CUDA **`5.05 ± 0.48`**, CPU **`1.39 ± 0.02`**.
  - **Local file AVI PyTorch (`week6_windows_closure`, RTX 4050, `640`):** 4-cam slowest **`12.70–12.78 FPS`** (`< 15 FPS`).
  - **Synthetic MediaMTX RTSP (`3f9ee7d8`, RTX 3060, `416`, dirty diff `29ec79eb`):** 4-cam GPU slowest **`20.74–20.97 FPS`**, ONNX CPU **`10.66–10.72 FPS`**, 2h soak (`7200.38 s`, exit `0`) slowest **`21.04 FPS`**, `0` lỗi H.264, SQLite `ok`.
  - **Docker ONNX CPU staging (`1805836e`, synthetic `320x240@12FPS`, `416`):** slowest **`9.73–10.04 FPS`** (`PASS_DOCKER_CPU_TARGET_5FPS_STAGING` — chỉ là staging).
  - **Synthetic RTSP V2.3 (`fbd11dbe`, CHƯA merge `main`, `640`):** 4-cam GPU slowest **`23.91–23.96 FPS`**, 4-cam ONNX CPU **`14.15–14.80 FPS`**, 9-cam GPU **`24.00 FPS`**, 9-cam ONNX CPU **`5.77 FPS`**.
  - **Physical RTSP & Telegram phone photo ≤ 5 s:** **`NOT_VERIFIED`**.

---

## 10. Error Analysis Status

- **Trạng thái:** `BLOCKED`.
- `60` ứng viên (`60` ảnh tồn tại, M0 `f3631798...`, `1 val / 40 train / 19 test`, `14/60` trôi mốc thời gian do `ffmpeg -ss`), **`0` reviewed, `0 / 50` human verified**.

---

## 11. Regression Status (Đối chiếu chính xác 3 lỗi cũ)

- **Trạng thái:** `PARTIAL`.
- **Truy nguyên chính xác 3 lỗi trong snapshot cũ (`576 passed, 3 failed, 10 skipped, 1 deselected`, exit `1`, `582.72 s`, `WEEK6_REGRESSION_TEST_REPORT.md`):**
  1. **RTSP benchmark test ghi đè file tracked `docs/multicamera_rtsp_benchmark_report.md`:** Đã sửa chuyển output sang `tmp_path` (`RC_BUG_FIX_REPORT.md`, nhánh `week8/rc-7d6cb0ac`) → PASS ở rerun `44/44` và `741/741` (`RC_POST_FIX_RESULTS.json`).
  2. **`tests/test_video_audit_v2.py::TestV2Gates::test_timeout` (`WinError 32` giữ file với launcher `.venv`):** Đã chuyển fixture sang executable CPython gốc → PASS ở rerun `44/44`.
  3. **Test hai tiến trình Studio (`multiprocessing.Queue` gặp `WinError 5` named pipe trong sandbox Windows):** Giữ nguyên test; đã PASS ở môi trường không chặn IPC trong broad pytest `1805836e` (`816 passed, 0 failed, 5 skipped, 4 deselected`, exit `0`) và `fbd11dbe` (`840 passed, 0 failed`, exit `0`).
  - *10 skip cũ:* thiếu `ffprobe`; *1 deselected:* `tests/test_fix4_evidence_gates.py::TestFix4EvidenceGates::test_clean_checkout_preserves_crlf_in_both_git_modes`.
- **Khoảng trống hiện tại:** CI `.github/workflows/ci.yml` chỉ chạy 7 file pytest; local `fix-4` (`ebf22804`) còn `11 failed / 474`; bộ test fail-closed P0 Tuần 6 (`test_week6_gate_fail_closed.py`, `test_sec_f1_*`, `test_week6_manifest_hash_parity.py`) chưa được hợp nhất và chạy full regression thống nhất trên clean `main`.

---

## 12. Root Cause Analysis

1. **Nghẽn nhân lực gán nhãn/duyệt độc lập (MT1 & Error Analysis):** Toàn bộ `5/5` Val dương, `79/79` video âm, `10%` cross-review VN và `60/60` lỗi đều bị treo ở trạng thái `PENDING` chỉ có 1 reviewer hoặc 0 reviewer → khóa chết Scientific Gate (`phase_3_eligible=false`) và kéo theo `MT3` + `Ablation` thành `NOT_RUN`/`BLOCKED`.
2. **Nhầm lẫn file `.mp4` vs `.avi` trong worksheet Val:** Gây lệch vượt biên `+6.400 s` (`POS_07`) và `~15.094 s` (`POS_08`).
3. **Thiếu năng lực tính toán GPU & môi trường TensorRT:** Khiến MT2 mới train được `5` run trên `2` kiến trúc nhẹ (`yolov8n`, `yolo11n`), MT4 mới chạy pilot `1` seed bị overfitting/quên `-3.05 pp`, và TensorRT FP16 bị `BLOCKED_ENVIRONMENT`.
4. **Phân mảnh nhánh Git không có quy trình merge chuẩn:** 4 nhánh song song + `fix-4` dính video >100 MB khiến bản vá fail-closed Gate và tối ưu V2.3 bị kẹt ngoài `main`, đồng thời tạo ra mâu thuẫn giữa các receipt cũ/mới trên `main`.

---

## 13. Human-Required Action List (Bắt buộc con người — Agent KHÔNG được làm thay)

1. Phê duyệt timeline mapping chính xác (`.avi` gốc) cho `POS_07`, `POS_08`, `POS_17`, `POS_18`.
2. Hai người đánh giá độc lập ký đồng thuận **≥ 20 video dương** (bắt buộc đủ **5/5 Val**).
3. Xem & xác nhận đủ **≥ 5.0 giờ (`≥ 18.000 s`)** video âm tính sạch (Cohort 12 mới có `1.4023 h`, cần bổ sung và duyệt thêm `≥ 3.60 h`).
4. Thực hiện kiểm tra chéo độc lập **≥ 10% tập khung hình VN** (`≥ 312` ảnh, ghi Reviewer ID + agreement), quyết định xử lý trùng byte `VN_POS_50=VN_POS_51` và rò rỉ cụm `SCENE_0cb59466783f80a1`.
5. Duyệt & ký xác minh **≥ 50 lỗi** Error Analysis (FP/FN/ambiguous + nguyên nhân).
6. Cung cấp quyền ghi/PR để hợp nhất nhánh lên `main`; cung cấp camera RTSP vật lý (hoặc xác nhận bằng văn bản giới hạn phạm vi với GVHD) và đo thời gian nhận ảnh Telegram thực tế trên điện thoại (`≤ 5 s`).

---

## 14. Technical Action List (Sau khi được cấp quyền ghi / môi trường — P0 → P3)

- **P0 (Gate & Tích hợp):** Hợp nhất có chọn lọc `scripts/validate_week6_gate.py` (`1.850` dòng fail-closed) + test P0 + gói review lên nhánh tích hợp từ `3f9ee7d8` (bỏ file rác `-remote --heads origin`); bổ sung full pytest vào `.github/workflows/ci.yml`; xử lý đồng nhất mâu thuẫn giữa `CLOSURE_INTEGRATION_RECEIPT.json` và `FINAL_RELEASE_GATE.json`.
- **P1 (MT2, Export, MT5, Regression):** Train `yolo11n_seed42` + ≥2 kiến trúc (`YOLOv8s`, `YOLO11s`, `RT-DETR`) × 3 seed + raw B1/B2 & per-class FIRE/SMOKE + FPS; cài `tensorrt`/`onnxruntime-gpu` xuất & verify parity TensorRT FP16 + commit parity ONNX/OpenVINO lên `main`; merge V2.3 (`fbd11dbe`) và chạy benchmark 1/2/4-cam (`640`) trên clean SHA + RTSP thật + Telegram receipt; sửa `14/60` ảnh trôi PTS trong Error Analysis; chạy full regression (`0 failed`, exit `0`).
- **P2 (MT3, Ablation, MT4 — CHỈ chạy MT3/Ablation sau khi Gate `PASS`):** Chạy `scripts/run_week6_ablation.py --split val` cho đủ 6 nhóm tham số, khóa OP `OFFICIAL` + config hash trước khi chạy Test; tinh chỉnh & chạy MT4 đủ 3 chiến lược × 3 seed trên VN sạch + Independent Test.
- **P3 (Báo cáo & Tái lập):** Cập nhật `FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md` và manifest tái lập trên 1 clean commit SHA thống nhất khớp 100% raw artifacts.

---

## 15. Dependency Graph

```mermaid
flowchart TD
    P0A["P0-1: Merge Gate Fail-Closed + P0 Tests + CI"] --> P0B["P0-2: Human Review MT1 (Pos 20 / Val 5 / Neg 5h / VN 10%)"]
    P0B -->|"phase_3_eligible = true"| P2A["P2-1: MT3 & Week 6 Ablation (Val only) -> Lock OP OFFICIAL"]
    P0B --> P2B["P2-2: MT4 3 Strategies x 3 Seeds (Clean VN Split)"]
    P0A --> P1A["P1-1: MT2 (>=4 Detectors x 3 Seeds + Raw B1/B2)"]
    P0A --> P1B["P1-2: Export & Parity (ONNX + OpenVINO + TensorRT FP16)"]
    P0A --> P1C["P1-3: Fix 14 PTS Drift + Human Verify >=50 Errors"]
    P1B --> P1D["P1-4: Merge V2.3 + MT5 Clean SHA + Physical RTSP + Telegram + Full Regression"]
    P1A --> P3["P3: Final Week 6 Acceptance Report & Reproducibility Audit"]
    P2A --> P3
    P2B --> P3
    P1C --> P3
    P1D --> P3
```

---

## 16. Week 6 Completion Checklist

- [ ] `origin/main` có bản `scripts/validate_week6_gate.py` fail-closed (`1.850` dòng) & CI chạy full pytest.
- [ ] `validation_gate_result.json` đạt `phase_3_eligible = true` (`≥20` dương gồm `5/5` Val, `≥5.0 h` âm sạch, `≥10%` cross-review VN, `0` rò rỉ cảnh, sửa `POS_07/08/17/18`).
- [ ] MT2 có ≥4 kiến trúc detector × 3 seed (`mAP@0.5 ≥ 0.75`, `mean ± std`, per-class FIRE/SMOKE, FPS) + raw B1/B2.
- [ ] MT3 & Week 6 Ablation chạy thật trên Val xác minh, khóa OP `OFFICIAL` trước Test (FAR `-≥50%`, Recall `-≤5 pp`, Delay `≤10 s`).
- [ ] MT4 có 3 chiến lược × 3 seed + Independent Test có raw receipts (`VN +≥5 pp`, `D-Fire -≤2 pp`, hoặc báo cáo trung thực).
- [ ] Export xác minh đủ 5 mức (Export/Load/Inference/Parity/Benchmark) cho ONNX, OpenVINO, TensorRT FP16, không fallback âm thầm.
- [ ] Error Analysis có `≥50` lỗi human-verified (`0` trôi timestamp).
- [ ] MT5 có benchmark clean SHA (`640`), phân tách synthetic vs physical RTSP, 2h soak, và Telegram ảnh điện thoại `≤5 s`.
- [ ] Full regression `0 failed` (exit `0`) trên clean SHA cuối cùng; báo cáo khớp 100% raw artifacts.

---

## 17. Final Acceptance Verdict (Section 12)

| Hạng mục | Status | Bằng chứng | Blocker | Người xử lý tiếp |
|---|---|---|---|---|
| **MT1 (Dataset/GT)** | `BLOCKED` | `3f9ee7d8`: `events.jsonl`, `negative_videos_manifest.json`, `split_manifest.csv` | `0.0 h / 5.0 h` âm verified; `8/24` dương (`0/5` Val); sai `POS_07/08/17/18`; `10%` VN `NOT_VERIFIED`; rò rỉ cảnh | Human reviewer + Chủ dự án |
| **MT2 (Detector benchmark)** | `PARTIAL` | `3f9ee7d8`: `runs/detect/runs/benchmarks/*` (`yolov8n` 3 seed, `yolo11n` 2 seed) | Thiếu `yolo11n_seed42`, ≥2 kiến trúc (`YOLOv8s`/`YOLO11s`/`RT-DETR`), raw B1/B2 & per-class FIRE/SMOKE | Agent CV + Lê Minh Thiên |
| **MT3 (Temporal verification)** | `BLOCKED` | `3f9ee7d8`: `FINAL_RELEASE_GATE.json`, `week6_protocol.yaml` | `phase_3_eligible=false`, `FAR=UNDEFINED`, OP `PROVISIONAL` / `UNLOCKED` | Agent CV (sau MT1) |
| **MT4 (Domain adaptation)** | `FAIL` | `3f9ee7d8`: `EVIDENCE_REGISTRY.json`; local `final_gpu_handoff/comparison.json` | Pilot `seed=42` Replay chỉ `+1.58 pp` VN (< `+5 pp`) và quên `-3.05 pp` D-Fire (> `2 pp`); thiếu 3 seed & Test | Agent CV + Lê Minh Thiên |
| **MT5 (Multi-camera/Deploy)** | `PARTIAL` | `3f9ee7d8`: `CLOSURE_BENCHMARK_RESULTS.csv`, `soak_7200.json`, `DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`; `fbd11dbe`: `V2_3` | Chưa có RTSP vật lý & Telegram ảnh ≤5 s; benchmark `main` dirty diff `416`; V2.3 chưa merge `main` | Agent MLOps + Mai Quốc Việt |
| **Scientific Gate** | `BLOCKED` | `3f9ee7d8`: `FINAL_RELEASE_GATE.json`, `scripts/validate_week6_gate.py` (`a0ab6f99`) | `phase_3_eligible=false` + `origin/main` vẫn chạy bản Gate cũ bị 2 lỗi fail-open P0 | Agent QA + Human reviewer |
| **Ablation** | `NOT_RUN` | Local `week6_ablation_results.csv` (`6/6 NOT_RUN`); `3f9ee7d8:EVIDENCE_REGISTRY.json` | Bị chặn tuyệt đối bởi Scientific Gate `BLOCKED` | Agent CV (sau Gate PASS) |
| **Export (ONNX/OV/TRT)** | `PARTIAL` | Local `export_and_parity_report.json` (`48/48` ONNX/OV CPU parity); `ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json` | TensorRT FP16 / ORT CUDA / OV GPU `BLOCKED_ENVIRONMENT`; parity chưa commit `main`; ONNX 416 ngoài repo | Agent MLOps |
| **Error analysis (≥50)** | `BLOCKED` | `3f9ee7d8:EVIDENCE_REGISTRY.json`; `e1a48f2a`; local `runs/week6_m0_error_catalog_20261206_ebf22804/` | `60` ứng viên, **`0 / 50` human verified**, `14/60` trôi timestamp, `1/60` Val | Human reviewer + Agent QA |
| **Regression (Full suite)** | `PARTIAL` | `3f9ee7d8:FINAL_RC_REGRESSION_RECEIPT.json` (`816/821`), `RC_BUG_FIX_REPORT.md`; `fbd11dbe:broad.log` (`840/845`) | CI chỉ chạy 7 file pytest; test fail-closed P0 Tuần 6 chưa chạy full regression thống nhất trên clean `main` | Agent QA |
| **Reproducibility** | `PARTIAL` | `3f9ee7d8:FINAL_RELEASE_GATE.json`, `CLOSURE_INTEGRATION_RECEIPT.json` | 5 nhánh phân mảnh; mâu thuẫn giữa 2 receipt tracked; benchmark `main` chạy trên dirty tree; ONNX 416 ngoài repo | Agent MLOps + Agent QA |

### Trả lời trực tiếp 7 câu hỏi chốt nghiệm thu

1. **Tuần 6 đã hoàn thành chưa?**  
   **CHƯA (`BLOCKED` / `NOT COMPLETE`).**
2. **Nếu chưa, còn chính xác bao nhiêu điều kiện nghiệm thu chưa đạt hoặc chưa có bằng chứng?**  
   **10 / 10 điều kiện** trong bảng tiêu chí Mục 9 (MT1, MT2, MT3, MT4, MT5, Ablation, Export, Error analysis, Regression, Reproducibility) đều **chưa đạt trạng thái `PASS` / `VERIFIED` toàn phần** (trong đó `4` `BLOCKED`/`NOT_RUN`, `1` `FAIL`, và `5` `PARTIAL`).
3. **Điều kiện nào bắt buộc cần người dùng / người gán nhãn?**  
   (a) Sửa mapping `POS_07/08/17/18`; (b) Duyệt đồng thuận 2 người cho ≥20 video dương (đủ `5/5` Val); (c) Duyệt ≥5.0 h video âm tính sạch; (d) Kiểm tra chéo ≥10% khung VN (`≥312` ảnh) & xử lý `VN_POS_50/51` + cụm cảnh `SCENE_0cb59466783f80a1`; (e) Xác minh ≥50 lỗi Error Analysis; (f) Cung cấp/xác nhận RTSP vật lý & Telegram ảnh điện thoại ≤5 s; (g) Phê duyệt PR hợp nhất lên `main`.
4. **Điều kiện nào agent có thể xử lý sau khi được cấp quyền ghi (và môi trường GPU/TensorRT)?**  
   Hợp nhất bản vá fail-closed Gate + test P0 + V2.3 lên clean `main` & mở rộng CI full pytest; huấn luyện bổ sung MT2 (`yolo11n_seed42` + ≥2 kiến trúc × 3 seed + raw B1/B2); sửa `14/60` ca trôi PTS Error Analysis; xuất & kiểm chứng parity ONNX/OpenVINO/TensorRT FP16 và commit vào `main`; tinh chỉnh & chạy MT4 3 seed; chạy MT3 & Ablation (**chỉ sau khi người mở Gate**); chạy benchmark MT5 clean SHA & full regression.
5. **Gate có đủ điều kiện mở Phase 3 không?**  
   **KHÔNG (`phase_3_eligible = false`).**
6. **Có thể nghiệm thu kỹ thuật riêng phần nào?**  
   Chỉ có thể ghi nhận **nghiệm thu kỹ thuật từng phần (Engineering / Staging Partial)** cho: (i) kiến trúc pipeline đa luồng end-to-end; (ii) 5 run MT2 (`yolov8n` 3 seed + `yolo11n` 2 seed đều > `0.76 mAP@0.5`); (iii) benchmark synthetic MediaMTX RTSP 4-cam GPU/ONNX CPU, Docker ONNX CPU staging (`9.73–10.04 FPS`), 2h soak (`21.04 FPS`, SQLite `ok`) và tối ưu V2.3 (`fbd11dbe`); (iv) parity cục bộ ONNX/OpenVINO CPU `48/48` frame; (v) broad pytest (exclude hardware/external/stability) `816/821` trên `main` và `840/845` trên `fbd11dbe`. **Không hạng mục nào trong số này thay thế được nghiệm thu khoa học Tuần 6.**
7. **Việc đầu tiên cần thực hiện là gì?**  
   **Song song 2 bước P0 ngay lập tức:** (1) Hợp nhất bản cứng fail-closed `scripts/validate_week6_gate.py` + test P0 vào `main` (để loại bỏ 2 lỗ hổng fail-open đang tồn tại trên `origin/main`), và (2) Chủ dự án + 2 Human reviewer bắt đầu ngay việc khóa mapping `POS_07/08/17/18` và duyệt GT dương/âm/VN nhằm mở khóa `phase_3_eligible = true`.
