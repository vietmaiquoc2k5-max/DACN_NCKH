# Đối chiếu nhánh và hồ sơ

Đầu phiên fetch xác nhận HEAD tích hợp f918eb0e, main cdb403f8. [Ma trận](SOURCE_CHANGE_MATRIX.csv) dùng Git cherry giữa e3a04c7e và bốn nhánh tham chiếu. Dấu trừ biểu thị patch tương đương, dấu cộng biểu thị patch riêng. Danh sách đường dẫn so sánh blob tại hai đầu nhánh cho các tệp Python/YAML của mỗi commit. Không suy ra mọi thay đổi logic tương đương từ tên tệp. Mốc Tuần 6 mở đầu là 2b206a7d, cập nhật tới 67769c2f trong phiên.

- Nhánh human review e1a48f2a nằm trong lịch sử. Không gộp cơ sở dữ liệu hay trạng thái cá nhân.
- Runtime ở 3a7241d6 đã có profiler, ByteTrack và lifecycle tương ứng trên V7. Không chuyển cohort B+ vào nhánh tích hợp. Duyệt huấn luyện vẫn là điều kiện riêng.
- Nhánh EOF 639eb06a có script xuất biên nhận riêng. Dùng đường kiểm tra giải mã độc lập từ nhánh kỹ thuật mới hơn. Đã sao lưu năm tệp sạch và kiểm tra patch trước khi áp dụng. e3a04c7e yêu cầu PTS, hash, log, phiên bản công cụ và kiểm tra EOF. Probe OpenCV đơn lẻ không xác nhận EOF. Chặn thay manifest, xuất worksheet sang thư mục mới.
- Tích hợp guard huấn luyện theo f600d0cf. Không thay Studio bằng giao diện cần schema D-Fire khác hoặc nhập các quy trình ghi dữ liệu cũ. Không đưa thay đổi nới kiểm tra video dương thiếu sự kiện vào scorer.
- [Đối chiếu tệp](ARTIFACT_COMMANDS.md) và [8.924 dòng](ARTIFACT_RECONCILIATION.csv) tách tồn tại, hash và khả năng xác minh nguồn. Hai checkout fix4-clean giữ nguyên chỉ mục.

[Đợt đối chiếu sau soak](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/dc45de4fe175e600ce25c613f561df0e184d0e76/reports/audits/week6/scientific_technical_closure/) bổ sung bb707205 và dc45de4f vào ma trận theo thứ tự thời gian. Các commit trước giữ HEAD tại lần đọc đầu. Nhóm D-Fire đạt 95/95 CONFIRM tại snapshot mới. Đã loại toàn bộ 40 mục từng chờ tại 67769c2f khỏi hàng đợi. Nhóm hình học 149 chỉ mở sau quyết định riêng, 27 Test vẫn khóa.

[Hàng đợi](HUMAN_REVIEW_QUEUE.csv) có 270 dòng điều phối. Năm bản khóa trên AVI cần xác định nguồn chuẩn, không tự quy đổi thời gian sang MP4. Trong 13 video âm có 8 NORMAL_EOF với 1.197,36 giây kỹ thuật, 4 NEEDS_REVIEW và một lỗi giải mã. Chưa có giây đủ điều kiện. Dùng BLIND_VIDEO_ROUTING.csv cho reviewer sau phê duyệt nguồn. Chỉ điều phối viên xem bất đồng và đối chiếu revision trước khi giao phần thiếu. Không dùng Test để điều chỉnh mô hình.
