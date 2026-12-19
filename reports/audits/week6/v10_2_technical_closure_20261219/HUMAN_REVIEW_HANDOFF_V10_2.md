# TASK 5 — HUMAN REVIEW HANDOFF CHECKLIST (V10.2)

- **Ngày lập (UTC):** 2026-12-19
- **Nhánh:** `week6/technical-closure-20261208`
- **Nguyên tắc:** Không nâng cấp Studio khi không có lỗi; không tự phê duyệt bất kỳ dữ liệu, chữ ký, hay Ground Truth nào thay người dùng.

---

## 1. Lệnh Mở Ground Truth & Annotation Studio (Dùng Chung)

```powershell
cd D:\DACN_NCKH
.\.venv\Scripts\python.exe -m streamlit run ground_truth_studio/app.py
```

---

## 2. Thứ tự 7 Hạng Mục Cần Chủ Dự Án Trực Tiếp Thực Hiện

| Thứ tự | Hạng mục | Việc cần làm cụ thể | Tài liệu / Công cụ mở sẵn | Trạng thái hiện tại |
|---:|---|---|---|---|
| **1** | **PA1 Test27** | Ký duyệt giữ nguyên **2.153 ảnh Test gốc bất biến** (đã có bằng chứng `verify_image_label`: 27/27 ảnh hợp lệ, 103/103 bbox đọc đủ, 0 drop). | `reports/audits/week6/v10_1_final_independent_tasks_20261219/TEST27_PA1_APPROVAL_SHEET.md` | Chờ ký duyệt |
| **2** | **Geometry149** | Mở Annotation Studio → trang **D-Fire V9.2 Review** → chọn cohort **Geometry149** → xem bbox gốc vs bbox clipping đề xuất, chỉnh sửa/chấp nhận/từ chối và lưu cho đủ 149 ảnh. | `ground_truth_studio/app.py` (không sửa 95 ảnh Rounding đã duyệt) | `0/149` đã duyệt |
| **3** | **Nguồn AVI Canonical** | Ký phê duyệt dùng nguồn AVI gốc làm canonical cho `POS_07`, `POS_17`, `POS_18` và 12/13 video âm nhằm tái sử dụng toàn bộ các phiên review đã `SUBMITTED` (không phải xem lại từ đầu). | `reports/audits/week6/v10_1_final_independent_tasks_20261219/AVI_CANONICAL_APPROVAL_PACKAGE.md` | Chờ ký duyệt |
| **4** | **POS_08 Amendment** | Xác minh video gốc `POS_08` (timestamp ghi `25.80s` > thời lượng thực `10.706s`) và ký chọn phương án sửa đổi (amendment) theo hồ sơ bằng chứng. | `reports/audits/week6/v10_1_final_independent_tasks_20261219/POS_08_AMENDMENT_BRIEF.md` | Chờ quyết định |
| **5** | **Ledger PTS (38 ca M0)** | Phê duyệt độc lập bản đề xuất ánh xạ PTS có phiên bản cho 38 ứng viên lỗi đã đối soát kỹ thuật (`TECHNICALLY_RECONCILED`). | `reports/audits/week6/v10_1_final_independent_tasks_20261219/M0_PTS_LEDGER_V1_PROPOSAL.json` | `PENDING_INDEPENDENT_APPROVAL` |
| **6** | **Kiểm định ≥ 50/60 lỗi (M0)** | Chấm xác nhận mắt thật FP/FN cho tối thiểu **50/60 ứng viên lỗi** (22 ca sẵn sàng ngay + 38 ca sau khi duyệt Ledger PTS) theo hướng dẫn mở Studio. | `reports/audits/week6/v10_1_final_independent_tasks_20261219/M0_60_REVIEW_PACKAGE.md` | `0/50` đã xác nhận |
| **7** | **GT & Negative Exposure còn thiếu** | Hoàn tất kiểm định các video dương/âm còn thiếu trong hàng đợi rút gọn để đạt **≥ 5 giờ exposure âm tính hợp lệ** trên Validation Split (mở khóa Scientific Gate cho Phase 3 / MT3). | `reports/audits/week6/v10_parallel_blocker_closure_20261219/HUMAN_REVIEW_REMAINING.csv` | `BLOCKED` (`phase_3_eligible=false`) |

---

## 3. Hai Quyết Định Hạ Tầng Bổ Sung (Tùy Chọn Khi Sẵn Sàng)
- **Mở khóa Full Regression (Task 1):** Cho phép push nhánh `week6/technical-closure-20261208` lên GitHub để Linux CI chạy 1 lần duy nhất `exit 0` cho 5 test symlink `tests/test_validation_gate.py` (hoặc bật Windows Developer Mode trên máy).
- **Cấp Training Permit sau khi xong mục 1 + 2:** Khi `Geometry149` và `PA1 Test27` đã ký xong, cấp permit cho `src/training_guard.py` để materialize `dfire_clean_v1` và chạy hoàn tất MT2 (seeds `[42, 123, 456]`) + MT4 (lưu ý `freeze=11` cho `YOLO11n/s`, `freeze=10` cho `YOLOv8n/s` và `RT-DETR-L`).
