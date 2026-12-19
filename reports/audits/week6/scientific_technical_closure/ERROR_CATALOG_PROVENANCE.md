# M0 Error Catalog — readiness bằng chứng

Đã mở lại catalog bằng pin trong `ground_truth_studio/m0_catalog.py` và kiểm SHA-256 nguồn/ảnh bằng chứng. Cả 60/60 cặp khớp, giữ split 1 Validation, 40 Train và 19 Test. Test chỉ dùng kiểm toán, không tuning. Cột trùng trong CSV đếm nhóm cùng source SHA, frame ordinal và PTS; không gộp ứng viên theo độ giống hình ảnh.

Kho riêng có 64 revision, 22 head SUBMITTED và 1 head DRAFT theo reviewer/case. Hàng đợi có 22 ca chờ bằng chứng chấp nhận và 38 ca giữ `HOLD_PTS`. Số lỗi có verdict khoa học xác minh trong phạm vi đọc là 0/50. Reviewer blind nhận đường dẫn nguồn, frame và PTS từ queue, không nhận dự đoán, confidence, nguyên nhân hoặc quyết định của reviewer trước. Clip tạm chỉ giúp xem ngữ cảnh, không thay thế chứng cứ PTS hoặc ảnh pin.

Phát hiện lịch sử `416` trong script và `640` trong provenance vẫn chưa có binding đủ chứng minh preset thực sự chạy. Catalog pin M0 và ghi confidence/class trong summary lịch sử, thiếu bbox gốc cùng trace inference liên kết. Không dùng inference mới để hợp thức hóa bbox cũ. Các ca HOLD cần khôi phục mapping manifest/packet/PTS và receipt nguồn trước semantic review. Các ca còn lại cần đánh giá A/B độc lập và phân xử khi bất đồng. Đối chiếu `reports/audits/week6/final_blocker_closure_v6_20261217T093711Z/ERROR_CATALOG_PROVENANCE_REPORT.md`.
