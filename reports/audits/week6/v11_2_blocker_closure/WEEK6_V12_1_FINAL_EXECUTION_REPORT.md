# BÁO CÁO TỔNG KẾT THỰC THI TUẦN 6 — FIREWATCH V12.1

- **Thời điểm tạo (UTC):** `2026-12-19T18:32:26.348521+00:00`
- **Nhánh Git:** `week6/technical-closure-20261208`
- **HEAD SHA:** `e7c1996b11ccd1db0d028b1db7422f21d98be713`
- **Trạng thái Publication:** `UNCOMMITTED` (chỉ mới commit gói V11.2/V12.0 tại `e7c1996b`; các artifact mới V12.1 chờ chủ dự án phê duyệt commit/push).
- **Source code diff (`709d6111..HEAD` trên `src/ tests/ scripts/ ground_truth_studio/ configs/`):** `EMPTY (0 changes)`

---

## 1. Tiến bộ Thực tế Đóng dứt điểm trong Lượt Thực thi V12.1

1. **Đóng dứt điểm Blocker OpenVINO CPU 4 luồng (BLOCKED → PASS 3/3):**
   - Chạy thực tế trên máy rảnh tải (`preflight median = 6.1%`, `system_cpu_percent = 4.8%`, `CUDA_VISIBLE_DEVICES = -1`, `RUN_OPENVINO_CPU_V12_1.ps1`, `exit 0`, toàn bộ SHA-256 kiểm chứng preflight & postflight).
   - Kết quả 3 lượt × 60 giây (`raw/cpu_v12_1/cpu_BENCHMARK.json`): **`7.682 / 7.599 / 7.832 FPS/luồng`** (trung bình **`7.704 FPS/luồng`**, vượt +54% mục tiêu ≥ 5.0 FPS/luồng, **`0 drops`**, `0 errors`, `p50 = 583.3 ms`, `p95 max = 843.0 ms`, `RAM max = 978.3 MiB`).
2. **Xác nhận TensorRT GPU FP16 STRONGLY_TYPED 4 luồng trên máy rảnh (VERIFIED → PASS 3/3):**
   - Chạy thực tế trên RTX 4050 Laptop GPU (`RUN_TENSORRT_FP16_V12_1.ps1`, `exit 0`, toàn bộ SHA-256 kiểm chứng preflight & postflight).
   - Kết quả 3 lượt × 60 giây (`raw/fp16_v12_1/fp16_BENCHMARK.json`): **`41.733 / 42.744 / 42.705 FPS/luồng`** (trung bình **`42.394 FPS/luồng`**, gần 3× mục tiêu ≥ 15.0 FPS/luồng, **`0 drops`**, `p50 = 46 ms`, `p95 = 47 ms`, `VRAM max = 683.0 MiB`).
3. **Bảo toàn nguyên vẹn Bằng chứng đã Đạt:**
   - **TensorRT GPU FP32 4 luồng:** Bảo toàn nguyên vẹn `fp32_BENCHMARK.json` (`28.795 / 21.130 / 15.693 FPS/luồng`, 3/3 PASS).
   - **`DFIRE_CLEAN_V1` Ultralytics Loader Preflight:** Kế thừa kết quả V12.0 (`pass_counts=True`, `12,983 imgs / 19,589 bbox`, `0 corrupt`, `raw/DFIRE_LOADER_PREFLIGHT_V12.json`).
   - **Full Regression:** Kế thừa `raw/FULL.log` (`1317 passed, 15 skipped, 1 warning, 83 subtests passed in 954.44s (0:15:54)`, `exit 0`) với bằng chứng `0` thay đổi mã nguồn từ `709d6111` tới `HEAD`.
4. **Hoàn thiện Bảng FPS CPU/GPU Tổng hợp (`FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md` / `.csv`)** và đóng gói lại ZIP bằng chứng V12.1 hoàn chỉnh.

---

## 2. Những Hạng mục Còn Bị Chặn (100% Thuộc Thẩm quyền Con người)

Không còn bất kỳ blocker kỹ thuật độc lập nào trong Tuần 6. 4 hạng mục duy nhất còn `BLOCKED` (khiến Scientific Gate giữ `phase_3_eligible = false` và Phase 3 / Ablation / Operating Point / Full Video Eval giữ `NOT_RUN`):

1. **Positive Video GT:** Phê duyệt Canonical AVI (`POS_07/08/17/18`), chỉnh lý `POS_08`, review blind (`annotator_01`).
2. **Negative Exposure (`0 / 18,000 s`):** Hoàn tất Negative Review A/B (`VN_NEG_03/51/46`), Adjudication (`VN_NEG_42/43/50/52/53`), và thu bổ sung đủ `18,000 s` (5 giờ) video âm tính sạch decode.
3. **Error Analysis (`0 / 50` Gate-verified):** Ký duyệt độc lập `M0_PTS_APPROVAL_LEDGER.csv` (38 ca HOLD) và xác nhận ≥ 50 lỗi FP/FN.
4. **Trust Root & Permits:** Cấp public key (`TRUST_VERIFIER_NOT_PROVISIONED`), hoàn thiện Checkpoint Lineage & Training/Phase 3 Permits.

Chi tiết lệnh PowerShell, URL Studio, Object ID và từng bước thao tác nằm trong `HUMAN_ACTIONS_REQUIRED_V12_1.md`.
