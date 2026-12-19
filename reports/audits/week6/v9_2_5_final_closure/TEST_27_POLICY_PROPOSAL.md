# Đề xuất chính sách cho 27 ảnh Test D-Fire

`TEST_27_SOURCE_INVENTORY.csv` đối chiếu đường dẫn và SHA-256 ảnh/nhãn với `STRICT_CANDIDATE_MANIFEST.csv` và `GEOMETRY_PROPOSALS.csv` của V9.1, commit `6be02cc69cdd96e7e27d06b229049caa041a82b1`. Cả 27 cặp có nguồn khớp pin và có ít nhất một bbox vượt biên khi kiểm tra số thập phân chính xác. Không thấy bbox trùng chính xác, diện tích không dương hoặc class ngoài 0/1 trong phạm vi này. Inventory ghi cả độ vượt biên theo pixel và lý do quy tắc làm tròn. Các pin xác định bản D-Fire đang dùng; nguồn gốc và quyền của từng ảnh ngoài hồ sơ nhà cung cấp vẫn cần chủ dự án kiểm chứng nếu xuất bản lại dữ liệu.

Theo bộ phân tích hiện hành, 8 ảnh qua tiêu chí sai số biểu diễn và 19 ảnh vượt ngưỡng. Cả 27 ảnh có trạng thái `TEST_LOCKED_READ_ONLY` trong bảng nguồn. Cột hành động kỹ thuật chỉ mô tả chẩn đoán hình học phục vụ xem xét chính sách.

`SUPPLIER_ARCHIVE_RECEIPT.json` tại cùng commit xác định bản Kaggle v1 do trang D-Fire của Gaia Solutions on Demand dẫn, khớp pin lưu trữ lịch sử. Tại lần thu trước, OneDrive trả HTTP 403 và chưa có digest do nhà cung cấp ký. `ARCHIVE_SPLIT_CROSSWALK.json` là bằng chứng ánh xạ theo hash ở mức tập dữ liệu. Bảng 27 dòng xác minh bản nguồn của dự án; chưa xác minh xuất xứ bên ngoài cho từng cặp độc lập với pin dự án.

Bbox vượt biên có thể ảnh hưởng cách loader cắt hoặc bỏ nhãn, diện tích dùng cho IoU và kết quả AP theo lớp/ngưỡng. Chưa đo độ lớn hoặc chiều sai lệch. Có thể giữ benchmark lịch sử với manifest, checkpoint, toolchain và báo cáo nguyên bản, ghi rõ hạn chế hình học khi trích dẫn số liệu.

Nếu chủ dự án phê duyệt benchmark sạch, tạo một phiên bản song song có manifest bất biến và hash riêng. Tách người xây mô hình khỏi người thẩm định Test; thẩm định mù nhãn dự đoán và kết quả mô hình. Giữ ảnh gốc, nhãn cũ và lịch sử thay đổi. Chốt protocol, mục tiêu, ánh xạ nguồn, phương pháp xử lý lỗi nhãn và danh sách checkpoint trước khi chạy Test. Khóa model, threshold và operating point bằng Validation trước khi mở benchmark sạch. So sánh với benchmark lịch sử chỉ khi mỗi kết quả có provenance riêng và cách so sánh được chốt trước.

Cần chủ dự án phê duyệt phạm vi sử dụng, người thẩm định, protocol và điều kiện công bố. Chỉ nghiệm thu khi có quyền sử dụng, cách ly split được kiểm chứng, manifest có phiên bản, quyết định độc lập và receipt chạy đánh giá tái lập. Hồ sơ này giữ Test ở chế độ chỉ đọc và không dùng Test để chọn mẫu, model hay operating point.
