# BÁO CÁO THỰC THI WEEK 6 — V10.1 FINAL INDEPENDENT TASKS

- **Ngày thực thi (UTC):** 2026-12-19
- **Nhánh làm việc:** `week6/technical-closure-20261208`
- **Baseline HEAD:** `81e79760f15972d6b1129121cfd2b03bdfcd523f`
- **Trạng thái Scientific Gate:** `BLOCKED` (`phase_3_eligible=false`) — bảo toàn nguyên vẹn.
- **Thư mục bằng chứng:** `reports/audits/week6/v10_1_final_independent_tasks_20261219/`

---

## 1. Bảng Tổng Hợp 6 Nhiệm Vụ Độc Lập

| Nhiệm vụ | Trạng thái | Kết quả xác minh thực tế | Tệp bằng chứng chính |
|---|---|---|---|
| **NV1 — Hoàn tất Full Regression** | **PARTIAL (OS_BLOCKED_SYMLINK)** | Chạy lại 6 test lỗi ở môi trường host Windows chuẩn (không tự nâng quyền, không sửa test): **`1/6 PASSED`** (`test_pins_and_atomic_no_replace` hết lỗi `WinError 5`!), **`5/6 FAILED`** (`test_validation_gate.py` do Windows thiếu đặc quyền `SeCreateSymbolicLinkPrivilege` — `WinError 1314`; host không cài WSL). Gộp kết quả V10.0 + V10.1: **`1,278 passed, 0 errors, 0 lỗi mã nguồn`**, chỉ còn 5 test symlink chờ Linux/CI hoặc Windows Developer Mode. | `FULL_REGRESSION_V10_1_REPORT.md`, `raw/SIX_TESTS_SANDBOX.log`, `raw/SIX_TESTS_HOST.log` |
| **NV2 — Chuẩn bị kiểm định 60 ứng viên lỗi** | **READY_FOR_HUMAN_REVIEW** | Đóng gói `M0_PTS_LEDGER_V1_PROPOSAL.json` (38 ca `TECHNICALLY_RECONCILED` đầy đủ `archive_pts`, `proposed_pts`, ticks, `time_base`, SHA-256 video nguồn và file bằng chứng, trạng thái `PENDING_INDEPENDENT_APPROVAL`) + `M0_60_REVIEW_PACKAGE.md` kèm hướng dẫn & lệnh mở Studio cho cả 22 ca sẵn sàng và 38 ca chờ duyệt ledger. Không tự duyệt ledger hay xác nhận FP/FN (`0/50` human verified). | `M0_PTS_LEDGER_V1_PROPOSAL.json`, `M0_60_REVIEW_PACKAGE.md` |
| **NV3 — Đơn giản hóa Ground Truth còn thiếu** | **READY_FOR_HUMAN_APPROVAL** | Tái sử dụng toàn bộ `SUBMITTED` reviews từ `HUMAN_REVIEW_REMAINING.csv`. Tách rạch ròi 2 gói: (1) `AVI_CANONICAL_APPROVAL_PACKAGE.md` cho chủ dự án ký duyệt nguồn AVI gốc (`POS_07`, `POS_17`, `POS_18`, và 12/13 video âm), và (2) `POS_08_AMENDMENT_BRIEF.md` xử lý riêng ngoại lệ timestamp `25.80s > 10.706s` của `POS_08`. Không yêu cầu review lại toàn bộ video; không giả chữ ký. | `AVI_CANONICAL_APPROVAL_PACKAGE.md`, `POS_08_AMENDMENT_BRIEF.md` |
| **NV4 — Chuẩn bị quyết định Test27 (PA1)** | **READY_FOR_SIGN_OFF** | Kiểm tra read-only trực tiếp bằng `ultralytics.data.utils.verify_image_label` trên toàn bộ 27 ảnh Test: **`27/27` ảnh hợp lệ, `103/103` bbox được đọc nguyên vẹn, `0` box bị drop, `0` ảnh corrupt, `all_label_sha256_unchanged = true`**. Xuất phiếu phê duyệt PA1 giữ nguyên 2.153 ảnh Test gốc bất biến. | `TEST27_PA1_APPROVAL_SHEET.md`, `raw/TEST27_DATALOADER_CHECK.json` |
| **NV5 — Chuẩn bị pipeline sau Geometry149** | **VERIFIED_DRY_RUN** | Kiểm thử độc lập materialization runner và `src/training_guard.py` (`require_training_permit`) bằng bộ test fixture: **`75 passed, 6 skipped, 40 subtests passed, exit 0`** (`38.72s`). Xuất sẵn cấu hình chuẩn hóa MT2/MT4 (3 seeds `42, 123, 2026`, schema checkpoint binding & evaluation receipt). Không materialize dataset chính thức và không train. | `POST_GEOMETRY149_READINESS.md`, `POST_GEOMETRY149_PIPELINE_CONFIG.json`, `raw/TASK5_PIPELINE_GUARD_TESTS.log` |
| **NV6 — Chuẩn bị bàn giao tích hợp Tuần 7** | **DONE (READ-ONLY)** | Đối chiếu read-only `origin/main` (`cdb403f8`) vs `week6` (`81e79760`), `merge-base = 3f9ee7d8` (`21` vs `119` commits). Xác định chính xác chỉ có **5 tệp giao nhau** (`camera_manager.py`, `detector.py`, `config.py`, `ground_truth_studio/app.py`, `test_gt_studio_ui.py`); `web_app.py`, `Dockerfile`, `docker-compose.yml` không xung đột. Lập kế hoạch tái sử dụng OpenVINO Shared-Batch (`6.813 FPS/stream`) và TensorRT 11 (`42.95/37.97 FPS/stream`) cho Tuần 7. | `WEEK7_INTEGRATION_HANDOFF.md`, `raw/MAIN_VS_WEEK6_DIFF_STAT.txt` |

---

## 2. Xác Nhận Bảo Toàn Ràng Buộc

- **Không benchmark lại CPU/GPU, không export lại backend:** Bảo toàn kết quả V10.0 (`OpenVINO CPU 6.813 FPS/stream`, `TensorRT GPU 42.95/37.97 FPS/stream`).
- **Bảo toàn dữ liệu & GT:** `95/95` ảnh Rounding đã duyệt nguyên vẹn; `0/149` ảnh Geometry tự duyệt; `27/27` ảnh Test bất biến (`all_label_sha256_unchanged = true`); `0/50` lỗi M0 tự xác nhận; không tạo chữ ký hay GT giả; không chạy Phase 3.
- **Bảo toàn Git:** Chỉ làm việc trên `week6/technical-closure-20261208`, không chạm `main`, không ghi đè thư mục bằng chứng cũ, không push khi chưa được phép.

---

## 3. Danh Sách Việc Cần Chủ Dự Án Trực Tiếp Thực Hiện (Action Checklist)

1. **Ký duyệt `TEST27_PA1_APPROVAL_SHEET.md` (PA1):** Giữ nguyên 2.153 ảnh Test gốc bất biến (đã có bằng chứng dataloader đọc đủ 103/103 bbox).
2. **Duyệt `Geometry149` (149 ảnh) trong Annotation Studio:**
   ```powershell
   cd D:\DACN_NCKH
   .\.venv\Scripts\python.exe -m streamlit run ground_truth_studio/app.py
   ```
   Vào trang **D-Fire V9.2 Review** → chọn cohort **Geometry149**.
3. **Ký duyệt nguồn AVI gốc & xử lý `POS_08`:**
   - Ký `AVI_CANONICAL_APPROVAL_PACKAGE.md` để tận dụng các review `SUBMITTED` hiện có.
   - Quyết định phương án amendment cho `POS_08` theo `POS_08_AMENDMENT_BRIEF.md` (và hoàn tất video âm còn thiếu để đạt ≥ 5 giờ exposure hợp lệ cho Validation Gate).
4. **Duyệt `M0_PTS_LEDGER_V1_PROPOSAL.json` & kiểm định ≥ 50/60 ứng viên lỗi:**
   - Mở `M0_60_REVIEW_PACKAGE.md` để xem hướng dẫn ký ledger PTS (38 ca) và chấm FP/FN bằng mắt thật.
5. **Xác nhận 5 test symlink `test_validation_gate.py` trên Linux CI (hoặc Windows Developer Mode):**
   - Cho phép push nhánh `week6/technical-closure-20261208` lên GitHub để GitHub Actions Ubuntu chạy xanh 100% 5 test symlink `WinError 1314`.
