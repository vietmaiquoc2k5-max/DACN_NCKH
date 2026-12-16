# Đề xuất bổ sung cohort âm tính

`PENDING_COORDINATOR_APPROVAL`. [Danh sách ứng viên](NEGATIVE_EXPOSURE_CANDIDATES.csv) gắn path, SHA, FPS, số frame, duration và trạng thái của Recovery V1. Thứ tự ưu tiên đặt cohort có NORMAL_EOF trong Recovery V1 trước. Ưu tiên tiếp theo là sàng lọc ngoài cohort có thể có ích. Candidate có lỗi kỹ thuật nằm cuối danh sách.

Ngay cả khi 5.046,887 giây ứng viên kỹ thuật thuộc cohort đều được duyệt và có coverage, còn thiếu ít nhất 12.953,113 giây trước mốc 18.000. Sàng lọc inventory hiện có trước khi đề xuất thu thập thêm. Giữ nguyên split. Kiểm tra nhóm duplicate, near-duplicate/source overlap, quyền nguồn, thời lượng trùng và PTS coverage trước khi đề xuất danh sách mới. VN_NEG_48 đang hold kỹ thuật.

Điều phối viên duyệt phiên bản cohort và split, phân công hai reviewer độc lập, giải quyết bất đồng rồi bind các interval đã ký với đúng source SHA, PTS/timebase và coverage ghép cặp của run. Candidate duration trong bảng chỉ phục vụ ưu tiên review.
