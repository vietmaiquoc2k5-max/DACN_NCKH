# Week 6 Remaining Tasks (Sau V10.0 Parallel Blocker Closure)

## 1. Công việc BẮT BUỘC con người / chủ dự án thực hiện

1. **Kiểm định 149 ảnh Geometry149 (P0):** Mở Annotation Studio với `GT_DFIRE_GEOMETRY_ASSIST=1` để duyệt 149 ảnh `MANUAL_GEOMETRY` (196 bbox đề xuất sẵn).
2. **Chốt chính sách 27 ảnh Test (P0):** Đọc `TEST27_POLICY_DECISION.md` và ký chọn **PA1** (giữ Test gốc bất biến) hoặc **PA2** (bổ sung song song `dfire_test_clean_v1` cho phân tích độ nhạy).
3. **Đóng Scientific Gate — Positive GT (P0):**
   - Chủ dự án ký duyệt **AVI** là nguồn canonical cho `POS_07`, `POS_08`, `POS_17`, `POS_18` và chốt amendment `POS_08` (`FIRE`/`SMOKE`).
   - Reviewer A hoàn tất & submit blind review trên AVI (tái sử dụng 5 bản khóa AVI của Reviewer B).
4. **Đóng Scientific Gate — Negative Cohort & Exposure ≥ 5 giờ (P0):**
   - Tích hợp trust root + chữ ký attestation cho 2 video đã đồng thuận (`VN_NEG_03`, `VN_NEG_51`).
   - Adjudicator phân xử 5 video `NORMAL_EOF` đang bất đồng A vs. B (`VN_NEG_42`, `VN_NEG_43`, `VN_NEG_50`, `VN_NEG_52`, `VN_NEG_53`) và chốt `VN_NEG_46`.
   - Quyết định thay nguồn sạch hoặc cách ly 5 video lỗi decode (`VN_NEG_44/45/47/48/49`).
   - Phê duyệt và thu thập bổ sung tối thiểu ~`4,67 giờ` exposure âm tính held-out (`EXPOSURE_CLOSURE_PLAN.csv`: mục tiêu thô 390 phút trên 7 bối cảnh độc lập).
5. **Danh mục 50 lỗi M0 (`0/50` verified) (P1):**
   - Phê duyệt xuất bản ledger PTS có phiên bản cho 38 ca đã `TECHNICALLY_RECONCILED` (mở khóa đủ 60/60 ứng viên).
   - Thực hiện human semantic review độc lập (tối thiểu 50 ca) theo taxonomy trong `ERROR_CATALOG_REVIEW_QUEUE.csv`.
6. **Phê duyệt huấn luyện & MT2/MT4 (P1):**
   - Sau khi xong Geometry149 + Test27, phê duyệt materialize `dfire_clean_v1` và cấp `training_permit` để hoàn tất MT2 (YOLO11n seed 3, YOLOv8s, YOLO11s, RT-DETR, B2 MobileNetV3) và chạy lại MT4 có đủ lineage binding.
7. **4 Camera RTSP vật lý (P1):** Cung cấp 4 luồng RTSP thực tế để chạy nghiệm thu MT5 (thay cho phạm vi phát lại AVI cục bộ hiện tại).

## 2. Công việc Agent có thể tiếp tục ngay khi có đầu vào tương ứng

- **Không cần chờ Gate:** Hỗ trợ chạy Full Regression trên token Windows có quyền symlink (`SeCreateSymbolicLinkPrivilege`) hoặc môi trường Linux/CI để xác nhận `0 failed` cho 6 ca đặc quyền OS.
- **Ngay sau khi chủ dự án duyệt ledger PTS 38 ca:** Xuất gói context review đầy đủ cho 60/60 ca M0.
- **Ngay sau khi xong Geometry149 + duyệt PA1/PA2 Test27:** Materialize `dfire_clean_v1`, hash toàn bộ manifest, chạy loader preflight và chạy MT2/MT4 theo lệnh phê duyệt.
- **Ngay sau khi Scientific Gate chuyển `phase_3_eligible=true`:** Chạy toàn bộ lưới Ablation Validation (`imgsz`, `conf`, `(K, N)`, day/night), tính FAR/Recall/Delay + 95% CI, khóa Operating Point và sinh biểu đồ báo cáo cuối.
