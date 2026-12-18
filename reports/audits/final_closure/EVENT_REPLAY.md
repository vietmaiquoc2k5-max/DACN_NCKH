# Replay sự kiện trên validation

Chưa chạy trên dữ liệu nghiên cứu. Bản kiểm tra nội bộ này không xuất OP, không mở Test và không tạo phê duyệt. Cần người phụ trách xác nhận nguồn, nhãn ánh sáng, coverage, sampling và SHA-256 độc lập trước khi chạy. Hai cờ CLI thể hiện quyết định vận hành, không xác thực chữ ký số.

Chỉ sau khi được phép, dùng python -m scripts.replay_v7_events --gate GATE --bundle BUNDLE --approved-bundle-sha256 DIGEST --checkpoint MODEL --output NEW_DIR --phase3-approved. Gate phải liên kết năm tệp gốc, còn đúng hash và qua kiểm toán lại. Cài các video âm vào đường dẫn mà ValidationGateAuditor kiểm tra. Đầu ra có chi tiết từng video, lưu riêng.

Bundle JSON gồm gate_sha256, protocol_sha256, checkpoint_sha256 và by_imgsz. Mỗi khóa kích thước dạng chuỗi chứa danh sách các bản ghi. Mỗi bản ghi có split val, lighting day hoặc night do người kiểm tra, observation gồm video_id, camera_id, kind positive hoặc negative, duration_sec và danh sách frames. Frame chứa timestamp_sec tăng dần, raw và tracked gồm các phát hiện theo hợp đồng src/week6_event_metrics.py. Giữ frame rỗng. Dùng POS_xx cho video dương và ID từ manifest cho video âm. Dùng cùng thời điểm và cohort cho mọi kích thước, lưu phát hiện trước ngưỡng khảo sát. Theo dõi đã tính trước nên phải giữ cấu hình tracker cố định và xác nhận ngưỡng tiền lọc. Điểm số chẩn đoán không đủ điều kiện chọn OP tự động.

Kiểm chứng 30 test hợp đồng trong EVENTS.log, gồm hai test mới cho K/N, ngày/đêm, split và từ chối chạy thiếu quyền. Chưa kiểm thử đầy đủ nhánh có Gate hợp lệ, thiếu checkpoint chiến lược C và bundle thực.
