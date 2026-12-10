# Gói người duyệt

Dùng human_review_required.csv để tìm các ca timestamp, video âm tính, lỗi giải mã, HOLD và nguồn chưa được xác minh. Điền phiếu review_template.csv theo quy trình hai reviewer độc lập. Trước khi ký, kiểm SHA của media, xem ngữ cảnh video nguồn và ghi UTC. Với negative cần xác nhận xem toàn bộ khoảng đề nghị chấp nhận. Các trường nhãn và phán quyết trong phiếu dành cho người duyệt.

Contact sheet dùng ảnh đã kiểm SHA từ gói trước và ràng buộc lại SHA video hiện tại. Khung lấy theo frame index và PTS đã ghim, dùng để định vị. Các event timestamp hoặc HOLD thiếu ràng buộc frame được giữ trong hàng đợi review.
