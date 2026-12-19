# BÁO CÁO TỔNG KẾT THỰC THI TUẦN 6 — FIREWATCH V12.0

- **Thời điểm tạo (UTC):** 2026-12-19T18:14:13.943744+00:00
- **Nhánh Git:** `week6/technical-closure-20261208` (Lưu ý: nhánh `fix-4` cũ ở `ac2ad282` đã không còn upstream; toàn bộ chuỗi Tuần 6 đang phát triển và đồng bộ trên `week6/technical-closure-20261208`).
- **HEAD SHA:** `709d61116164d8fda7f757ae4ac0778b0c867f6b` (`chore(week6): close Geometry149 review and record technical evidence`)
- **Trạng thái Publication:** `UNCOMMITTED` (tuân thủ nghiêm quy định không tự commit/push/merge).
- **Phạm vi:** Tuyệt đối chỉ Tuần 6 (hủy bỏ mọi hạng mục Tuần 7).

---

## 1. Tiến bộ Thực tế Đạt được trong Lượt Thực thi V12.0

1. **Khắc phục triệt để lỗi Loader Preflight của `DFIRE_CLEAN_V1` (Phase A):**
   - Trước V12.0, `DFIRE_MATERIALIZATION_RECEIPT.json` ghi nhận `loader.pass_counts = false` do `PermissionError: [WinError 5] Access is denied`.
   - Trong V12.0, đã sao lưu bảo toàn `DFIRE_MATERIALIZATION_RECEIPT.json` thành `DFIRE_MATERIALIZATION_RECEIPT_v11_2_backup.json` (giữ nguyên 100% file cũ, không ghi đè), đọc động số lượng kỳ vọng từ `split_manifest.csv` (`SHA-256 = c246458a7bf274b1c55ba06f578ef2125009e66d688b604e3f384045286ab3c2`), và chạy thực tế `Ultralytics 8.4.190` `build_yolo_dataset` trên cả 3 tập `train`, `val`, `test` (`RUN_DFIRE_LOADER_PREFLIGHT_V12.py`):
     - **`pass_counts = True`** (`exit code 0`)
     - Chi tiết: `train: 9037/9037 imgs, 14063/14063 bbox, val: 1793/1793 imgs, 2909/2909 bbox, test: 2153/2153 imgs, 2617/2617 bbox` — **0 ảnh hỏng (0 corrupt), khớp tuyệt đối 12.983 ảnh và 19.589 bbox**!
     - Giữ nguyên PA1 bất biến trên Test (2.153 ảnh / 2.617 bbox), giữ nguyên Rounding95 (95/95) & Geometry149 (149/149), không xóa cache cũ, không chạy training khi chưa có permit.
2. **Xác nhận Full Regression PASS trên đúng `HEAD = 709d61116164d8fda7f757ae4ac0778b0c867f6b` (Phase G):**
   - Raw log `regression/FULL.log` (`exit code 0`): **`1317 passed, 15 skipped, 1 warning, 83 subtests passed in 954.44s (0:15:54)`**. Toàn bộ 15 test skipped là các opt-in browser / hardware / Tuần 7 RTSP / optional `openvino` đã giải trình đầy đủ trong `regression/SKIPPED_TEST_DISPOSITION.csv`.
3. **Tổng hợp Đầy đủ Gói Bằng chứng Cấu trúc Chuẩn Mục 18 (`week6_v11_2_blocker_closure_evidence.zip`):**
   - Tổ chức đầy đủ 16 thư mục chuyên đề + 6 tệp gốc (`README.md`, `SOURCE_PROVENANCE.json`, `EXECUTION_COMMANDS.log`, `ACCEPTANCE_MATRIX.csv`, `HUMAN_ACTIONS_REQUIRED.md`, `SHA256SUMS.txt`), kiểm chứng toàn vẹn CRC, SHA-256 và không rò rỉ bí mật.

---

## 2. Trạng thái Tổng thể Từng Hạng mục Tuần 6

| Hạng mục | Trạng thái | Kết quả & Bằng chứng truy nguồn |
|---|---|---|
| **DFIRE_CLEAN_V1 (Phase A)** | `VERIFIED` (chờ duyệt cuối để `ACCEPTED`) | Đã materialize `12,983` ảnh / `19,589` bbox tại `.tools/datasets/dfire_clean_v1` + V12 loader preflight **`pass_counts=True`** (`dataset/DFIRE_LOADER_PREFLIGHT_V12.json`). Giữ PA1 & quarantine. |
| **Rounding95 / Geometry149 / Test27** | `ACCEPTED` (kế thừa `709d6111`) | `95/95` Rounding, `149/149` Geometry (`585` bbox), `27/27` Test khóa bất biến PA1. |
| **Video GT & Positive Coverage (Phase B)** | `BLOCKED` | `0/5` validation positive events agreed; chờ duyệt canonical AVI (`POS_07/08/17/18`), amendment `POS_08`, review A/B độc lập. |
| **Negative Exposure (Phase B)** | `BLOCKED` | `0 / 18,000 s` hợp lệ (`remaining_seconds = 18,000 s`). 5 video âm `VN_NEG_44/45/47/48/49` giữ ngoài exposure do lỗi decode/timeout FFmpeg (`ground_truth/NEGATIVE_EOF_RESULTS.json`). |
| **Checkpoint Lineage & Permits (Phase C)** | `PARTIAL` / `BLOCKED` | M0 (`f3631798...`), Strategy C (`356a288f...`); B2 & ma trận 4 detector × 3 seed chưa đủ; `training_authorized=false`, `gate_authorized=false`. |
| **Scientific Gate (Phase D)** | `BLOCKED` | `phase_3_eligible = false`, `TRUST_VERIFIER_NOT_PROVISIONED` (`scientific_gate/SCIENTIFIC_GATE_STATUS.json`). |
| **ONNX Runtime CPU (Phase E)** | `VERIFIED` | `48/48` khung, `42/42` detection khớp (`min_matched_iou = 0.999997`, FP32 parity PASS). |
| **TensorRT GPU FP32 & FP16 (Phase E)** | `PASS` (FP32) / `VERIFIED` (FP16) | RTX 4050 GPU: FP32 `28.795 / 21.130 / 15.693 FPS/luồng` (`709d6111`) & V10.4 `32.375 / 28.309 / 20.614 FPS/luồng`; FP16 `STRONGLY_TYPED` V10.4 `16.231 / 17.349 / 23.530 FPS/luồng` (`3/3 >= 15 FPS/luồng`, native parity PASS). *(Chỉ là benchmark detector 4 luồng AVI, chưa phải nghiệm thu MT5 Tuần 7).* |
| **OpenVINO CPU 4 luồng (Phase E)** | `BLOCKED` (host load) | Máy rảnh V10.0 đạt `6.857 / 6.800 / 6.782 FPS/luồng` (`3/3 PASS`); V11.1 tải nền 71.4% đạt `1.683 / 2.083 / 2.933` (`FAIL_TARGET`); preflight V11.2 (`75.25%` CPU, `fczf.exe`) và V12.0 (`40.3%` CPU, `2496 MHz`) chưa đủ điều kiện máy rảnh để chạy lại. |
| **Error Analysis ≥ 50 lỗi (Phase F)** | `BLOCKED` | `0/50` lỗi FP/FN được Gate nghiệm thu; 60 ứng viên (`22` submission + `38` HOLD chờ ký `M0_PTS_APPROVAL_LEDGER.csv`; `19` ca Test chỉ audit). |
| **Full Regression (Phase G)** | `PASS` | `1317 passed, 15 skipped, 1 warning, 83 subtests passed in 954.44s (0:15:54)`, `exit 0` trên `HEAD = 709d61116164d8fda7f757ae4ac0778b0c867f6b`. |
| **Operating Point, Ablation, Full Video Eval & Charts (Phase H–I)** | `NOT_RUN` | Bị chặn hợp lệ do `phase_3_eligible = false`. `FAR = UNDEFINED` tại `0 s` exposure. Không sinh dữ liệu hoặc biểu đồ giả. |
