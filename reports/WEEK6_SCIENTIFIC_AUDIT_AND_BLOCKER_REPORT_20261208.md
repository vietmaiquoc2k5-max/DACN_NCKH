# BÁO CÁO KIỂM TOÁN KHOA HỌC & ĐÁNH GIÁ NGHIỆM THU TUẦN 6 — FIREWATCH

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Thời điểm xác minh live GitHub:** `2026-12-08T14:50+07:00` (`git ls-remote --heads origin`, exit `0`)
- **Phương pháp kiểm toán:** `STRICT READ-ONLY` trên commit Git đã tồn tại (không thay đổi Ground Truth, chữ ký reviewer, split membership, timestamp, checkpoint hay manifest lịch sử).
- **Nhánh lưu báo cáo:** `week6/technical-closure-20261208` *(KHÔNG sửa và KHÔNG merge vào `main`)*
- **Đánh giá cuối cùng:** **`WEEK 6: BLOCKED`**

---

## 1. Repository và HEAD SHA Mới Nhất

| Remote Branch | Verified HEAD SHA | Merge-base vs `origin/main` | Behind / Ahead (`origin/main...branch`) | Ghi chú |
|---|---|---|---:|---|
| `origin/main` | `6ced87ad7090d694f8e0bfc17aeface7581b1a2d` | `6ced87ad7090...` | `0 / 0` | `+2` commit UI `web_app.py` sau `3f9ee7d8`; **còn dùng Gate bản cũ `43.675` byte (`blob a0ab6f99`)** |
| `origin/week6/technical-closure-20261208` | `2d277c30f2ada586b138ce163ce94123f956f949` | `3f9ee7d8858c...` | `2 / 16` | Gate bản cứng `94.681` byte (`blob fbb40d34`), validator Failure Catalog, MT2 D-Fire `test`, Export/Parity ONNX & OpenVINO, Benchmark 1/2/4-cam `640`, sửa lỗi `detector.py`/`camera_manager.py`, Full Regression receipt |
| `origin/optimization/firewatch-v2` | `5bebec60323445f3970b367fc8889eb4d314c1d0` | `3f9ee7d8858c...` | `2 / 13` | Tối ưu V2/V2.1/V2.2/V2.3 (CUDA micro-batching `b=4`, `FramePacket`, RTSP synthetic 1/4/9-cam) + xác minh `best.pt` demo bị `BLOCKED_PROVENANCE` (`6d33e7be`, `5bebec60`) |
| `origin/sync/fix4-all-files-20261207` | `60d6304b13be17b339a5832faee59c09f7e31924` | `3f9ee7d8858c...` | `2 / 8` | Base của nhánh `week6/technical-closure-20261208` |
| `origin/audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `a829ced69072...` | `11 / 1` | Gói blind human review M0 (`val_positive_blockers.csv`, `val_negative_blockers.csv`, `pts_frame_mapping_audit.csv`, `adjudication_master_template.csv`) |
| `origin/publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `7d6cb0ac3800...` | `44 / 0` | Tổ tiên đã tích hợp vào `main` |
| `origin/release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | `dd46fc22fbbc...` | `68 / 0` | Tổ tiên đã tích hợp vào `main` |

---

## 2. Danh Sách Commit Liên Quan & Commit Phát Sinh Sau Mốc `3f9ee7d8`

### 2.1. Commit mới trên `origin/main` (`3f9ee7d8..6ced87ad`)
- `f8d82a10bc68971b02034b6a2b868a6c0fb503f8` (`2026-12-08 00:31:29 +0700`, `maiquocviet`): `feat: add test video selection dropdown to camera config forms` (`web_app.py`, `+72/-3`)
- `6ced87ad7090d694f8e0bfc17aeface7581b1a2d` (`2026-12-08 00:38:07 +0700`, `maiquocviet`): `feat: replace pre-existing test video selection with local file uploader` (`web_app.py`, `+35/-55`)

### 2.2. Commit trọng yếu trên `origin/week6/technical-closure-20261208` (`60d6304b..2d277c30`)
- `de755fcc`: 7 regression test fail-closed cho Gate + fallback `python-dotenv` trong `src/config.py`.
- `ec6656eb`: Validator chống tự duyệt `scripts/week6/validate_failure_catalog.py` + 5 unit test + `deliverables/week6/failure_catalog_validation_20261208.json`.
- `55941296`: Đánh giá chuẩn hóa MT2 trên toàn bộ D-Fire `test` (`2.153` ảnh) + `deliverables/week6/mt2_standardized_eval_20261208.json`.
- `55604b3c`: Export ONNX/OpenVINO mới + Parity `48/48` + Benchmark 1/2/4-cam `640` (`week6_export_parity_receipt_20261208.json`, `week6_runtime_benchmark_receipt_20261208.json`).
- `3012dee6`: Sửa fallback khóa suy luận `src/detector.py` + `pytest.importorskip("fastapi")` cho 2 file test API.
- `ed2acb5f`: Sửa rò rỉ handle `VideoCapture.release()` & backend POSIX `CAP_ANY` trong `src/camera_manager.py`.
- `87f8db30`: Receipt Full Regression trên clean SHA `ed2acb5f` (`deliverables/week6/week6_full_regression_receipt_20261208.json`).
- `2d277c30`: Báo cáo `reports/WEEK6_FINAL_COMPLETION_AND_ACCEPTANCE_20261208.md`.

### 2.3. Commit trọng yếu trên `origin/optimization/firewatch-v2` (`3f9ee7d8..5bebec60`)
- `a7a4d83a`, `d9cbce80`, `7b05c84e`, `61c91f0e`, `a65106be`, `ac02706d`, `e771f8b3`, `53ca60f7`: Tối ưu ONNX CPU threads, `FramePacket`, CUDA micro-batch scheduler (`b=4`), benchmark synthetic RTSP 1/4/9 camera (`PERFORMANCE_BENCHMARK_RECEIPT_V2_2.json`, `V2_3.json`), regression `840/845`.
- `6d33e7be` (`2026-12-08 00:02:37 +0700`, `thienle`): `fix: gate FireWatch validation on full provenance and leakage review`.
- `5bebec60` (`2026-12-08 00:07:02 +0700`, `thienle`): `docs: record FireWatch final detection provenance and validation blocker` (`FINAL_DETECTION_VALIDATION_RECOVERY.md`, `DETECTION_VALIDATION_READINESS_RECEIPT.json` — xác nhận `best.pt` demo `SHA b9163379...` bị **`BLOCKED_PROVENANCE`**, `accuracy_evaluation = NOT_RUN`).

---

## 3. Bảng Trạng Thái MT1–MT5 & Hạng Mục Tuần 6

| Hạng mục | Code / Pipeline | Verification / Acceptance Status | Tóm tắt Bằng chứng Đã Commit |
|---|---|---|---|
| **Scientific Gate** | `IMPLEMENTED` + `TESTED` (`closure` `fbb40d34`); `main` vẫn dùng bản cũ `a0ab6f99` | **`BLOCKED`** (`phase_3_eligible = false`) | `0/5` positive agreed, `0/13` negative verified, `0.0h / 5.0h` admissible exposure; `runs/audits/week6/*.csv` chưa commit vào `origin/main` |
| **MT1 (Dữ liệu & GT)** | `IMPLEMENTED` | **`BLOCKED`** | D-Fire mirror `14.122/3.099/4.306` khớp basename tác giả (`direct_onedrive_archive_digest_verified = false`); VN `3.121` dòng / `143` video (`cross_review_10_percent = NOT_VERIFIED`); Val dương `0/5` đồng thuận + lệch `POS_07` (`+6.40s`) & `POS_08` (`~15.09s`); âm tính hợp lệ `0.0h / 5.0h` (`3.446h` nhiễm train, `VN_NEG_48` cụt stream) |
| **MT2 (Bộ phát hiện)** | `IMPLEMENTED` + `TESTED` | **`PARTIAL`** | Trên D-Fire `test` (`2.153` ảnh, `2d277c30:mt2_standardized_eval_20261208.json`): `yolov8n` **3 seed** `mAP@0.5 = 0.76670 ± 0.00051` (**`PASS ≥ 0.75`**), `yolo11n` **2/3 seed** `0.76856 ± 0.00038` (**`PARTIAL`** — thiếu `seed=42`); `yolov8s`, `yolo11s`, `rtdetr-l` = **`NOT_RUN`** (`9` runs); **B1** = **`VERIFIED`** (`P=0.01244, R=0.16660, F1=0.02314, FPR_neg=97.21%, 29.12 FPS CPU`); **B2** (`MobileNetV3`, classification) = **`BLOCKED`** (`BLOCKED_MISSING_CHECKPOINT`) |
| **MT3 (Temporal & FAR)** | `IMPLEMENTED` + `TESTED` | **`BLOCKED`** (`PROVISIONAL`) | `phase_3_eligible = false`, `admissible_far_exposure_hours = 0.0` ⇒ **`official_far = null` (`UNDEFINED`, tuyệt đối không báo `0`)**. OP `conf=0.35, K=3, N=8, feat=0.02, cooldown=5s, gap=2s` vẫn **`PROVISIONAL`** |
| **MT4 (Domain Adaptation)** | `IMPLEMENTED` + `TESTED` | **`FAIL`** *(Pilot `seed=42`)* / **`NOT_RUN`** *(3 seed + Test)* | Pilot GPU `seed=42` (`EVIDENCE_REGISTRY.json` & `comparison.csv`, M0 `f3631798...`): **cả 3 chiến lược FAIL ngưỡng** — Full `ΔVN -0.12 pp / ΔD-Fire -4.02 pp`, Freeze `ΔVN -0.54 pp / ΔD-Fire -2.60 pp`, Freeze+Replay 20% **`ΔVN +1.58 pp` (`< +5 pp`) & `ΔD-Fire -3.05 pp` (`> 2 pp`)**. CPU run `execution_20261116` thiếu Strategy C, `eligible_test = 0`, `runtime_git_revision = NOT_BOUND_IN_RECEIPTS` |
| **MT5 (Export & Multi-Cam)** | `IMPLEMENTED` + `TESTED` | **`PARTIAL`** | Export mới M0 (`2d277c30`): ONNX CPU FP32 & OpenVINO CPU FP32 = **`VERIFIED`** (`48/48` frames, `min_IoU=0.999997`, zero fallback); TensorRT FP16 / ORT CUDA EP / OpenVINO GPU = **`BLOCKED`** (`BLOCKED_ENVIRONMENT`, exit `3`). Multi-cam `640` `batch=1` local AVI (`2d277c30`): GPU 4-cam `4.42–4.48 FPS/luồng`, CPU 4-cam `2.66–3.43 FPS/luồng`. Trên `5bebec60` (synthetic RTSP MediaMTX, `best.pt` demo `BLOCKED_PROVENANCE`): GPU `640` `b=4` đạt **`23.91–23.96 FPS/luồng`** (4 cam) & **`24.00 FPS/luồng`** (9 cam); ONNX CPU `416` đạt **`14.15–14.80 FPS/luồng`** (4 cam) nhưng chưa có accuracy parity `416` vs `640` (`NOT_RUN`). Camera **RTSP vật lý = `NOT_VERIFIED`**, **Telegram điện thoại = `BLOCKED`** |
| **Ablation Study** | `IMPLEMENTED` (guard `TESTED` `7/7`) | **`NOT_RUN`** (`BLOCKED` bởi Gate) | Bị chặn hợp lệ vì `phase_3_eligible = false` |
| **Error Analysis (≥50)** | `IMPLEMENTED` + `TESTED` (`5/5` validator) | **`BLOCKED`** | `60/60` ứng viên từ M0 (`f3631798...`) toàn vẹn SHA (`0` trùng ảnh), nhưng **`0 / 50` human-verified** (`60 PENDING`), `14/60` trôi PTS FFmpeg (`MAE > 5.0`), chỉ `1/60` thuộc `Val` |
| **Regression & Integration** | `TESTED` | **`PARTIAL`** | Trên `2d277c30` (`ed2acb5f`): Targeted `110/110` **`PASS`** (`exit 0`), Broad `1.030 passed, 11 failed [100% SEC-F1 Windows OS], 5 skipped, 4 deselected` (`exit 1`). Trên `5bebec60`: Broad `840 passed, 5 skipped, 4 deselected` (`exit 0`, chưa có bộ test SEC-F1). CI `.github/workflows/ci.yml` trên `origin/main` chỉ chạy `7` file pytest cố định. |

---

## 4. Bảng Blocker Chi Tiết Theo Từng Video & Từng Hạng Mục

### 4.1. Blocker P0 — 5 Sự Kiện Dương Tính Val (`e1a48f2a:val_positive_blockers.csv`)

| Event ID | Video ID | Lớp | Tệp MP4 đang ghim | SHA-256 (prefix) | FPS / Thời lượng MP4 | GT Annotator 1 (onset–offset) | Sai lệch / Nguyên nhân Blocker | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| `VAL_POS_07_FIRE` | `POS_07` | `FIRE` | `VN_POS_07.mp4` | `60d119f204a1` | `25.0` / `73.96s` (`73.88s` video) | `0.1s – 80.28s` | **Vượt biên `+6.400s`** so với MP4 ghim (GT từ `posVideo5.874.avi` `80.28s`); thiếu `annotator_02` blind review | `BLOCKED` (`PENDING_REVIEW`) |
| `VAL_POS_08_FIRE` | `POS_08` | `FIRE` | `VN_POS_08.mp4` | `ecdccc494555` | `29.98` / `10.74s` (`10.71s` video) | `0.4s – 25.80s` | **Vượt biên `~15.094s`** so với MP4 ghim (GT từ `posVideo6.875.avi` `25.80s`); thiếu `annotator_02` blind review | `BLOCKED` (`PENDING_REVIEW`) |
| `VAL_POS_08_SMOKE` | `POS_08` | `SMOKE` | `VN_POS_08.mp4` | `ecdccc494555` | `29.98` / `10.74s` | `8.8s – 25.80s` | **Vượt biên `~15.094s`** so với MP4 ghim; thiếu `annotator_02` blind review | `BLOCKED` (`PENDING_REVIEW`) |
| `VAL_POS_17_SMOKE` | `POS_17` | `SMOKE` | `VN_POS_17.mp4` | `12b0557237d1` | `25.0` / `1500.47s` | `0.4s – 20.10s` | Lệch nguồn/thời lượng MP4 (`1500.47s`) vs AVI gốc (`20.10s`), không có mapping được duyệt; thiếu `annotator_02` | `BLOCKED` (`PENDING_REVIEW`) |
| `VAL_POS_18_SMOKE` | `POS_18` | `SMOKE` | `VN_POS_18.mp4` | `beb07e78c7e9` | `30.0` / `4425.05s` | `11.2s – 70.10s` | Lệch nguồn/thời lượng MP4 (`4425.05s`) vs AVI gốc (`70.10s`), không có mapping được duyệt; thiếu `annotator_02` | `BLOCKED` (`PENDING_REVIEW`) |

### 4.2. Blocker P0 — 13 Video Âm Tính Cohort Val (`e1a48f2a:val_negative_blockers.csv`)

| Video ID | SHA-256 (prefix) | Duration (s) | FPS | Frames (OpenCV) | Decode Status | Overlap Train/Test | Nguyên nhân Blocker | Eligible Cohort 12 |
|---|---|---:|---:|---:|---|---|---|---|
| `VN_NEG_03` | `25fda9ea2b1c` | `35.10` | `30.0` | `1.053` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_42` | `0ee3d9e16ed5` | `321.64` | `25.0` | `8.041` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_43` | `b2eb931d53b5` | `48.80` | `30.0` | `1.464` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_44` | `f258e18b5154` | `322.12` | `25.0` | `8.053` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_45` | `0e6a343c81ce` | `187.92` | `25.0` | `4.698` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_46` | `346db12914a5` | `432.48` | `25.0` | `10.812` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_47` | `3b6f4e6cda8b` | `3286.97` | `30.0` | `98.609` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| **`VN_NEG_48`** | `d1d098b094d5` | `281.50` | `30.0` | `8.445` | **`TRUNCATED_STREAM`** | `False / False` | **`FAIL_TRUNCATED_STREAM` — Loại vĩnh viễn** | **`False`** |
| `VN_NEG_49` | `e0a2599f06c7` | `53.04` | `25.0` | `1.326` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_50` | `712ab0b47469` | `132.32` | `25.0` | `3.308` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_51` | `90c0a880490c` | `67.60` | `25.0` | `1.690` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_52` | `273294e4a2c3` | `85.04` | `25.0` | `2.126` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |
| `VN_NEG_53` | `2c1a0dababe5` | `75.20` | `25.0` | `1.880` | `PROBED_OPENCV_OK_UNVERIFIED_EOF` | `False / False` | Chưa xác nhận `NORMAL_EOF` FFmpeg + `PENDING_HUMAN_REVIEW` | `True` (sau duyệt) |

*Thiếu hụt phơi nhiễm: 12 video sạch của Cohort 12 chỉ có `5.048,23s` (`1,4023 giờ`); vẫn cần bổ sung tối thiểu **`3,5977 giờ` (`12.951,77s`)** nguồn âm tính sạch để đạt `≥ 5,0 giờ`.*

### 4.3. Error Analysis — Danh Sách 50 Case Ưu Tiên Cho Con Người Review (`e1a48f2a`)

- **Kiểm chứng:** `60/60` ứng viên từ M0 (`f3631798de1cbc57...`), `60/60` ảnh SHA-256 duy nhất (`0` trùng lặp), `17` video nguồn xác minh SHA, `0/50` human-verified. Phân bố split: `1` `VAL_PRIORITY_1`, `40` `TRAIN_NON_TUNING`, `19` `TEST_AUDIT_ONLY_NO_TUNING`. `46/60` sạch PTS (`MAE ≤ 5.0`), `14/60` trôi PTS FFmpeg (`MAE 5.37–16.30`). *(`pred_class` và `confidence` được ẩn `BLIND` trong worksheet commit `e1a48f2a` để bảo toàn blind review; đối chiếu sau duyệt nằm trong `human_review_manifest.csv` với phân bố `30 FIRE / 30 SMOKE`.)*
- **Nhóm 1 — Validation (`1` case, `MAE ≤ 5.0`):** `ERR_006` (`VN_NEG_03`, `t=13.80s`, `MAE=1.02`, img SHA `2795ca33fd`).
- **Nhóm 2 — Train Non-Tuning (`26` case, `MAE ≤ 5.0`):** `ERR_038`, `ERR_052`, `ERR_035`, `ERR_044`, `ERR_040`, `ERR_002`, `ERR_004`, `ERR_013`, `ERR_025`, `ERR_050`, `ERR_058`, `ERR_011`, `ERR_047`, `ERR_053`, `ERR_043`, `ERR_009`, `ERR_060`, `ERR_021`, `ERR_059`, `ERR_017`, `ERR_019`, `ERR_045`, `ERR_046`, `ERR_042`, `ERR_015`, `ERR_023`.
- **Nhóm 3 — Test Audit-Only (`19` case, `MAE ≤ 5.0`, toàn bộ `VN_NEG_04`, CHỈ hậu kiểm — CẤM tuning):** `ERR_024`, `ERR_030`, `ERR_028`, `ERR_007`, `ERR_001`, `ERR_005`, `ERR_003`, `ERR_018`, `ERR_034`, `ERR_022`, `ERR_020`, `ERR_012`, `ERR_032`, `ERR_026`, `ERR_010`, `ERR_008`, `ERR_014`, `ERR_016`, `ERR_036`.
- **Nhóm 4 — Bổ sung đủ 50 (`4` case `TRAIN`, `MAE = 5.37–6.44`, cần xem video gốc tại `pts_seconds`):** `ERR_054` (`VN_NEG_11`, `5.37`), `ERR_029` (`VN_NEG_31`, `5.49`), `ERR_048` (`VN_NEG_08`, `6.00`), `ERR_039` (`VN_NEG_31`, `6.44`).

### 4.4. Ma Trận Xung Đột Tích Hợp 3 Nhánh (`origin/main`, `closure`, `optimization/firewatch-v2`)
- `origin/main` (`6ced87ad`) vs `origin/week6/technical-closure-20261208` (`2d277c30`): **`0` file trùng nhau**.
- `origin/main` (`6ced87ad`) vs `origin/optimization/firewatch-v2` (`5bebec60`): **Trùng `1` file** (`web_app.py`).
- `origin/week6/technical-closure-20261208` (`2d277c30`) vs `origin/optimization/firewatch-v2` (`5bebec60`): **Trùng `3` file** (`src/camera_manager.py`, `src/config.py`, `src/detector.py`) — cần bảo toàn các bản vá `dotenv` fallback, `acquire_inference_slot` fallback và `VideoCapture.release()`/POSIX `CAP_ANY` khi tích hợp CUDA micro-batching (`b=4`, `FramePacket`).

---

## 5. Bằng Chứng Artifact & SHA-256

| Artifact | Nhánh / Commit | SHA-256 (Full) |
|---|---|---|
| `deliverables/week6/failure_catalog_validation_20261208.json` | `2d277c30` | `566a0c0310c055d83f882818f5f7c3ebfb00b21b42444d5432b73fc669f700fc` |
| `deliverables/week6/mt2_standardized_eval_20261208.json` | `2d277c30` | `ef33a35f0ee15a0856bfbcb860fdacb4d6065c31696e1b436bffc03184a142fb` |
| `deliverables/week6/week6_export_parity_receipt_20261208.json` | `2d277c30` | `1ea80e0fab45e0d9c71d6dcfb830c6041ab3fe4dfab1aaba7fbfd24fbca2f1ce` |
| `deliverables/week6/week6_runtime_benchmark_receipt_20261208.json` | `2d277c30` | `ef75ecefd89061480c408b6b11bd03a452fe37b86cd3b420ea52fb6f2c3801a4` |
| `deliverables/week6/week6_full_regression_receipt_20261208.json` | `2d277c30` | `170d96231273a9fe0deb65b96375bbe96a97b3cc05baa3a6896651aa400da6ff` |
| `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (M0) | `main` & `2d277c30` | `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` |
| `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv` | `origin/main` | `5394a5c203d95887335c8af6aac2dc994fa352e1869d6e5f0d62d20a6b323d65` |
| `datasets/vn_dataset/split_manifest.csv` | `origin/main` | `2e7567b16d0aa378bb700a52fbc18e025440bb8131083422baa908a86f7c5fd4` |
| `data/ground_truth/events.jsonl` | `origin/main` | `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3` |
| `best.pt` (demo V2.3 — `BLOCKED_PROVENANCE`) | `5bebec60` | `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` |

---

## 6. Test Commands & Exit Codes Đã Commit

| Suite | Nhánh / Commit | Exit Code | Kết quả |
|---|---|---:|---|
| Targeted Week 6 + Core (10 files) | `2d277c30` (`ed2acb5f`) | **`0`** | `110 passed, 0 failed` (`34.54s`, raw log SHA `055ea3da...`) |
| Broad Full Suite (gồm SEC-F1) | `2d277c30` (`ed2acb5f`) | **`1`** | `1.030 passed, 11 failed [100% SEC-F1 Windows OS], 5 skipped, 4 deselected, 0 errors` (`288.41s`, raw log SHA `c55e9237...`) |
| V2.3 Targeted + Broad | `5bebec60` (`e771f8b3`) | **`0`** | Targeted `27 passed` (`9.34s`); Broad `840 passed, 5 skipped, 4 deselected` (`136.83s`; chưa có SEC-F1) |
| GitHub Actions Linux CI | `origin/main` (`.github/workflows/ci.yml`) | Chưa chạy trên `2d277c30` | Chỉ chạy `unittest` + `7` file pytest cố định (thiếu `test_validation_gate.py` & các test fail-closed Tuần 6) |

---

## 7. Công Việc Bắt Buộc Con Người Thực Hiện (`HUMAN_REQUIRED`) & Lệnh Tái Lập

1. Chốt nguồn `.avi` gốc & timeline cho `POS_07` (`+6.400s`), `POS_08` (`~15.094s`), `POS_17`, `POS_18`.
2. Hai người đánh giá độc lập chấm mù & ký đồng thuận đủ `5/5` sự kiện Val dương (và `≥ 20` video dương).
3. Cung cấp, chạy FFmpeg EOF audit và ký duyệt đủ `≥ 5,0 giờ` video âm tính sạch (loại `VN_NEG_48`/`VN_NEG_10` cụt và `3,446h` nhiễm train; bổ sung tối thiểu `3,5977h` ngoài Cohort 12).
4. Cross-review độc lập `≥ 10%` khung hình VN (`≥ 312` ảnh) và xử lý trùng/rò rỉ cảnh.
5. Chạy lại Gate đạt `phase_3_eligible = true` rồi mới chạy MT3, Week 6 Ablation và khóa OP `OFFICIAL` trên Val trước khi đánh giá Test.
6. Hai reviewer độc lập xác minh tối thiểu `50` case Error Analysis theo danh sách ưu tiên Mục 4.3.
7. Phê duyệt GPU compute huấn luyện bổ sung `10` run MT2 (`yolo11n_seed42`, `yolov8s`, `yolo11s`, `rtdetr-l` × 3 seed), `Baseline B2` và MT4 (`3` chiến lược × `3` seed + Independent Test trên VN sạch).
8. Cấp môi trường TensorRT / `onnxruntime-gpu` (hoặc chốt phạm vi giới hạn với GVHD) và xử lý `BLOCKED_PROVENANCE` của `best.pt` V2.3 (hoặc chuyển sang M0 `f3631798...`).
9. Đo MT5 trên camera RTSP vật lý (≥ 4 luồng) và thu nhận `TELEGRAM_RECEIPT.json` (`≤ 5s`).
10. Review & phê duyệt PR hợp nhất có chọn lọc `week6/technical-closure-20261208` + `optimization/firewatch-v2` vào `main`, đồng thời cập nhật Linux CI chạy đủ `test_validation_gate.py`.

```powershell
# Kiểm tra Gate / Failure Catalog / MT2 / Ablation / MT4 / Export / Full Regression
python -B scripts/validate_week6_gate.py --output-dir runs/audits/week6_recheck
python -B scripts/week6/validate_failure_catalog.py --output-json deliverables/week6/failure_catalog_verified.json
python scripts/train_benchmarks.py --models yolo11n --seeds 42 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
python scripts/train_benchmarks.py --models yolov8s yolo11s rtdetr-l --seeds 42 123 456 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
python baselines/train_b2.py --epochs 15 --batch 32
python baselines/evaluate_b2.py
python scripts/run_week6_ablation.py --split val --output-dir runs/benchmarks/week6_ablation_official
python src/domain_adaptation/train_da.py --strategies full freeze replay20 --seeds 42 123 456
python src/domain_adaptation/eval_da.py --split test
python -B -m pytest -ra -m "not hardware and not external_service and not stability"
```

---

## 8. Đánh Giá Cuối Cùng: **`WEEK 6: BLOCKED`**
