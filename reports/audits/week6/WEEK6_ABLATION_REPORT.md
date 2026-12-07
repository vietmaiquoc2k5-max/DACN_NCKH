# FIREWATCH — WEEK 6 ABLATION AUDIT & PIPELINE READINESS REPORT

- **Run ID:** `week6_closure_20261205_ebf22804`
- **Timestamp (UTC):** `2026-12-05T16:08:39Z` (Dry-run & Live Gate Recheck)
- **Repository:** `D:\DACN_NCKH`
- **Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123`
- **Protocol Version:** `week6_v1_ablation_and_deployment` (`configs/experiments/week6_protocol.yaml`, SHA-256 `25f1a8386505336a8dfe4b18cd1e950f5133e4e6b890c1d79e3d79a855d273ba`)
- **Validation Gate Status:** **`BLOCKED`** (`phase_3_eligible = false`)
- **Operating Point Status:** **`PROVISIONAL / UNLOCKED`** (`conf=0.35`, `K=3`, `N=8`, `feature_threshold=0.02`, `cooldown_sec=5.0`, `merge_gap_sec=2.0`)
- **Overall Ablation Verdict:**
  - **Engineering / Pipeline / Guard / Dry-Run / Synthetic Event Logic:** **`PASS`**
  - **Scientific Ablation Execution (`imgsz`, `conf`, `K`, `N`, `day/night`) on Real Validation Data:** **`NOT_RUN / BLOCKED`**

---

## 1. Executive Summary

Theo yêu cầu đề cương NCKH và kế hoạch Tuần 6 (`configs/experiments/week6_protocol.yaml`), nghiên cứu ablation cần đánh giá hệ thống theo 5 trục: **`imgsz`**, **`conf`**, **`K`**, **`N`**, và **`day/night`** chỉ trên tập **Validation** (tuyệt đối khóa tập **Test**).

Tại thời điểm kiểm toán (`2026-12-05`), **Validation Gate tiếp tục ở trạng thái `BLOCKED` (`phase_3_eligible = false`)**. Do đó:
1. **Không chạy bất kỳ đánh giá khoa học Phase 3 hoặc ablation chính thức nào** trên dữ liệu thực khi Ground Truth và FAR exposure chưa qua Validation Gate.
2. Toàn bộ hạ tầng điều phối, cơ chế khóa fail-closed (`scripts/run_week6_ablation.py`), kiểm tra provenance/generation hash, chống rò rỉ tập Test, và logic tính toán sự kiện tổng hợp (`scripts/week6/synthetic_event_ablation.py`) đều đã được tái kiểm chứng trực tiếp và đạt **EXIT 0**.
3. Mọi chỉ số khoa học thực (`mAP@0.5`, `mAP@0.5:0.95`, `Event Recall`, `Mean Delay`, `FAR/hour`, `day/night strata`) được ghi nhận trung thực là **`NOT_RUN`** (không bịa số, không ước lượng, không suy diễn từ synthetic).

---

## 2. Live Validation Gate Recheck & Execution Guard Verification

Kết quả chạy trực tiếp `scripts/validate_week6_gate.py --output-dir runs/week6_closure_20261205_ebf22804/p0_gate_recheck` (**EXIT 0**, artifact `runs/week6_closure_20261205_ebf22804/p0_gate_recheck/validation_gate_result.json`):

| Gate Component | Status | Verified / Target | Key Evidence & Blocking Reason |
|---|---|---|---|
| **Overall Validation Gate** | `BLOCKED` | `phase_3_eligible = false` | Toàn bộ 3 nhánh kiểm định khoa học chưa mở khóa |
| **Positive Events Gate** | `BLOCKED` | `0 / 5` agreed (`5 PENDING_REVIEW`, `0 disputed`, `0 invalid`) | `VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_08_SMOKE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE` đều chờ `annotator_02` xác nhận chéo độc lập (`blind_intact = true`) |
| **Negative Videos Gate** | `BLOCKED` | `0 / 13` verified (`13 PENDING_HUMAN_REVIEW`, `1 technical fault`) | `VN_NEG_48` bị loại vĩnh viễn (`FAIL_TRUNCATED_STREAM`); 12 video còn lại (`VN_NEG_03`, `VN_NEG_42..47`, `VN_NEG_49..53`) có `total_exposure_sec = 5,329.73s` (1.4805 h gồm cả `VN_NEG_48`; Cohort 12 hợp lệ về giải mã là `5,046.96s` / ~1.4019 h), `0.0s` được xác nhận bởi con người |
| **FAR Exposure Gate** | `BLOCKED` | `0.0 / 5.0 h` (`0.0 / 18,000.0 s`) | `shortfall_sec = 18,000.0 s` (`meets_5h_criterion = false`). Ngay cả khi toàn bộ Cohort 12 vượt qua human review vẫn còn thiếu tối thiểu **~12,953 s (~3.60 giờ)** video âm tính hợp lệ cho tập Validation |
| **Provenance Gate** | `VALID` | `5 / 5` artifacts matched | `events.jsonl` (`8c6f30bb...`), `split_manifest.csv` (`2e7567b1...`), `validation_gt_review_worksheet.csv` (`470e6110...`), `validation_negative_review_manifest.csv` (`1a060fdc...`), `far_exposure_reconciliation.json` (`34c4116f...`) |

### Kiểm chứng cơ chế bảo vệ chống chạy sai / chống rò rỉ tập Test
- **Test-Split Protection:** `configs/experiments/week6_protocol.yaml` và bộ test `tests/test_week6_infrastructure.py::TestSplitProtectionAndAblationGuards` + `tests/test_week6_ablation_execution_guard.py` (10/10 PASS trong lần chạy này) xác nhận:
  - Mọi yêu cầu truyền `--split test` hoặc split không hợp lệ bị từ chối fail-closed.
  - Chạy mặc định không có receipt gate hợp lệ sẽ dừng trước khi tạo thư mục output.
  - Cờ phê duyệt đơn lẻ hoặc cờ pass không kèm provenance hash hợp lệ bị từ chối.
  - Receipt gate tự động vô hiệu hóa ngay khi bất kỳ file evidence nguồn nào thay đổi SHA-256.
  - Image runner từ chối chạy các trục event-level (`k_n`, `day/night`) nếu không có tầng event evaluator được mở khóa.

---

## 3. Baseline Reference vs. Planned 5-Axis Ablation Matrix

### 3.1. Checkpoint & Split Binding (Verified in Dry-Run)
- **Target Checkpoint (Protocol Winning Model):** `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/checkpoints/strategy_c_best.pt`
  - SHA-256: `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df`
  - Class map: `{0: smoke, 1: fire}`
- **Baseline M0 (for reference only):** `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt`
  - SHA-256: `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`
- **Validation Image Dataset Binding (`data_vn.yaml`, SHA-256 `9c268fc886bb2c80b6b00eaa6c1bd5a592ee59c6a10fd83093744c3f6166b7e4`):**
  - Split: `val` (`image_count = 623`, `membership_sha256 = db4929ab7c257605a5aa512602817f990ec4e5c05f20a4e075af70d97dcb24a9`).
- **Provisional Baseline Configuration (Control Point):**
  - `imgsz = 640`, `conf = 0.35`, `iou_nms = 0.70`, `K = 3`, `N = 8`, `feature_threshold = 0.02`, `cooldown_sec = 5.0`, `merge_gap_sec = 2.0`, `sampling_rate_fps = 5.0` (`NATIVE_PTS_SAMPLING`), ByteTrack (`track_thresh=0.35`, `match_thresh=0.80`, `track_buffer=30`).
- **Hardware Provenance Note:** `configs/experiments/week6_protocol.yaml` vẫn ghi `cpu_architecture: Intel64 Family 6 Model 141 Stepping 1` từ môi trường cũ, trong khi máy kiểm toán hiện tại dùng **AMD Ryzen 5 7535HS** (6C/12T) + **NVIDIA GeForce RTX 4050 Laptop GPU** (Driver `617.42`, CUDA `12.1`). Khi chạy Phase 3 chính thức cần đồng bộ metadata phần cứng thực tế trong log run (không sửa lịch sử protocol cũ).

### 3.2. Trạng thái 5 trục Ablation

| Axis | Baseline (Provisional) | Planned Values | Dry-Run / Pipeline Status | Scientific Evaluation Status | Blocking Reason |
|---|---|---|---|---|---|
| **1. `imgsz`** | `640` | `416`, `640`, `960` | `DRY_RUN PASS` (3 runs planned) | `NOT_RUN / BLOCKED` | `Validation Gate BLOCKED` (`phase_3_eligible=false`); chờ mở khóa toàn bộ Phase 3 & đóng băng dataset/label provenance |
| **2. `conf`** | `0.35` | `0.25`, `0.35`, `0.50` | `DRY_RUN PASS` (3 runs planned) | `NOT_RUN / BLOCKED` | `Validation Gate BLOCKED` (`0/5` val positive GT, `0/13` negative verified) |
| **3. `K` (confirm frames)** | `3` | `2`, `3`, `4` (paired with `N`) | `DRY_RUN PASS` + `SYNTHETIC PASS` | `NOT_RUN / BLOCKED` | `VALIDATION_EVENT_GROUND_TRUTH_PENDING_VERIFICATION` (`0/5` val events) & `FAR exposure = 0/18,000s` |
| **4. `N` (sliding window)** | `8` | `8`, `8`, `10` (`(2,8)`, `(3,8)`, `(4,10)`) | `DRY_RUN PASS` + `SYNTHETIC PASS` | `NOT_RUN / BLOCKED` | Cùng điều kiện khóa sự kiện như trục `K` |
| **5. `day/night` strata** | `N/A` | `day`, `night` | `SYNTHETIC PASS` (logic phân tầng đã kiểm chứng) | `NOT_RUN / BLOCKED` | **`HUMAN_METADATA_REQUIRED`**: chưa có bảng gán nhãn `day`/`night` đã kiểm duyệt cho từng video/clip trong Validation cohort + Gate `BLOCKED` |

---

## 4. Dry-Run Execution Verification (`scripts/run_week6_ablation.py`)

- **Command:**
  ```powershell
  .\.venv\Scripts\python.exe scripts/run_week6_ablation.py --dry-run --output-dir runs/week6_closure_20261205_ebf22804/p4_ablation_dry_run --data-yaml data_vn.yaml
  ```
- **Exit Code:** `0`
- **Generation ID:** `577c57e37b174f37843430814f10d325`
- **Artifacts:**
  - `runs/week6_closure_20261205_ebf22804/p4_ablation_dry_run/ablation_current.json`
  - `runs/week6_closure_20261205_ebf22804/p4_ablation_dry_run/generations/577c57e37b174f37843430814f10d325/ablation_results.json` (SHA-256: `a55a4698b79ff8ee0cc371f405fc7be921377a8f8fd6b48f25b012a6815cad52`)
  - `runs/week6_closure_20261205_ebf22804/p4_ablation_dry_run/generations/577c57e37b174f37843430814f10d325/ablation_results.csv` (SHA-256: `39f5f3e3a5605213263ed41933c9f64c4a227f737c9bef2a9c7fe6303d42e3ec`)
- **Input Hashes Logged:**
  - `evaluator_sha256`: `7d117d8337ee4e5ce64fd7390fbc6ead6937d16d19bdce34e30495de93e2d143`
  - `input_reader_sha256`: `793fc3c597e460814f43d1968de4bbf64fc97771f31d8206f57eefb3019e366d`
  - `gate_receipt_sha256`: `null` (đúng nguyên tắc vì chỉ chạy `--dry-run`)

### Bảng 9 cấu hình đã kiểm chứng trong Dry-Run (`split = val`)

| # | Run ID | Axis | Value | Config (`imgsz`, `conf`, `K`, `N`) | Config Hash | Dry-Run Status | Event-Level Status | `mAP@0.5` / Event Metrics |
|---|---|---|---|---|---|---|---|---|
| 1 | `ablation_imgsz_416_a155fdc2b17f1e44` | `imgsz` | `416` | `416, 0.35, 3, 8` | `a155fdc2b17f1e44` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |
| 2 | `ablation_imgsz_640_c2325eb3e51108bf` | `imgsz` | `640` | `640, 0.35, 3, 8` | `c2325eb3e51108bf` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |
| 3 | `ablation_imgsz_960_3b01cea43808277a` | `imgsz` | `960` | `960, 0.35, 3, 8` | `3b01cea43808277a` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |
| 4 | `ablation_conf_0.25_232efbd538782af9` | `conf` | `0.25` | `640, 0.25, 3, 8` | `232efbd538782af9` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |
| 5 | `ablation_conf_0.35_c2325eb3e51108bf` | `conf` | `0.35` | `640, 0.35, 3, 8` | `c2325eb3e51108bf` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |
| 6 | `ablation_conf_0.5_c95ce987ef40f634` | `conf` | `0.50` | `640, 0.50, 3, 8` | `c95ce987ef40f634` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |
| 7 | `ablation_k_n_[2, 8]_57d4a23e57d8febf` | `k_n` | `[2, 8]` | `640, 0.35, 2, 8` | `57d4a23e57d8febf` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |
| 8 | `ablation_k_n_[3, 8]_c2325eb3e51108bf` | `k_n` | `[3, 8]` | `640, 0.35, 3, 8` | `c2325eb3e51108bf` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |
| 9 | `ablation_k_n_[4, 10]_5a8e1b11ebb6fde5` | `k_n` | `[4, 10]` | `640, 0.35, 4, 10` | `5a8e1b11ebb6fde5` | `DRY_RUN` | `BLOCKED` | `null` (`NOT_RUN`) |

> **Lưu ý kiểm toán:** Trục `imgsz=640`, `conf=0.35`, và `k_n=[3, 8]` dùng chung cùng một `config_hash` (`c2325eb3e51108bf`), xác nhận điểm đối chứng baseline nhất quán giữa các trục. Trục `day/night` hiện chưa nằm trong mảng 9 cấu hình của `run_week6_ablation.py` (chỉ có bộ phân tầng logic ở `scripts/week6/synthetic_event_ablation.py`) và cần được bổ sung metadata ngày/đêm đã kiểm duyệt trước khi chạy Phase 3.

---

## 5. Synthetic Event Ablation Verification (`SYNTHETIC_ONLY` — Non-Scientific)

- **Command:** `scripts/week6/synthetic_event_ablation.py` -> `runs/week6_closure_20261205_ebf22804/p4_synthetic_event_ablation.json`
- **Exit Code:** `0`
- **Scope:** **`SYNTHETIC_ONLY`** (chỉ chứng minh toán học & logic ống đánh giá sự kiện hoạt động đúng, **tuyệt đối không phải kết quả khoa học của mô hình hoặc dataset thực**).

| Synthetic Case | Baseline Event Recall | Temporal Event Recall | Temporal Mean Delay (s) | Baseline FAR/h | Temporal FAR/h | Temporal Event F1 |
|---|---:|---:|---:|---:|---:|---:|
| `K=2, N=8` | `1.00` | `1.00` | `1.0` | `300.0` | `0.0` | `1.00` |
| `K=3, N=8` | `1.00` | `1.00` | `2.0` | `300.0` | `0.0` | `1.00` |
| `K=4, N=10` | `1.00` | `0.00` | `null` | `300.0` | `0.0` | `null` |
| Stratum `day` (`neg=0.0s`) | `1.00` | `1.00` | `2.0` | `null` | `null` | `1.00` |
| Stratum `night` (`neg=12.0s`) | `null` | `null` | `null` | `300.0` | `0.0` | `null` |

Kết quả này xác nhận chính xác các quy tắc toán học:
1. Tăng `K` làm tăng độ trễ phát hiện (`1.0s -> 2.0s`) và nếu `K` vượt quá độ dài chuỗi detection hợp lệ (`K=4`), sự kiện bị bỏ sót (`recall = 0.0`, `precision/delay/F1 = null` thay vì ép về 0 giả).
2. Khi mẫu số bằng 0 (`negative_observation_sec = 0.0` ở stratum `day`, hoặc không có positive event ở stratum `night`), metric trả về `null` (fail-closed, không bịa số chia cho 0).

---

## 6. Điều kiện mở khóa để chạy Scientific Ablation (Phase 3)

Scientific Ablation chỉ được phép chạy khi **100%** các điều kiện sau đạt đồng thời:
1. **Positive Validation GT (`5/5`):** `annotator_02` hoàn thành xác nhận độc lập mù (blind review) cho cả 5 sự kiện (`VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_08_SMOKE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE`) qua quy trình có chữ ký/provenance.
2. **Negative Validation Cohort & FAR Exposure (`>= 5.0 h` / `>= 18,000 s`):** Hoàn tất kiểm duyệt nội dung bằng người cho Cohort 12 (giữ nguyên loại trừ `VN_NEG_48`), **và** thu thập/kiểm duyệt bổ sung tối thiểu **~12,953 s (~3.60 giờ)** video âm tính Validation độc lập không trùng lặp nguồn/SHA với tập Test.
3. **Day/Night Metadata:** Gán nhãn trường `lighting_condition` (`day` / `night` / `dusk_dawn`) có kiểm duyệt người cho toàn bộ video Validation tham gia phân tầng.
4. **D-Fire & Handoff Integrity / MT2 & MT4 Alignment:** Xử lý dứt điểm xung đột checkpoint (`M0` vs `Strategy C`) và các lỗi toàn vẹn tập dữ liệu trước khi khóa mô hình đầu vào chính thức.
5. **Re-run Validation Gate:** `scripts/validate_week6_gate.py` trả về `validation_gate_status = "PASS"` và `phase_3_eligible = true`, tạo receipt có hash khớp trực tiếp với tập dữ liệu tiêu thụ.
