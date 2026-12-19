# V9.2.4 — Sửa serialize bbox và làm rõ thống kê kiểm định

Baseline `c5928b613a3b1531916a26a64b8b003a0b7f3d53` trên `week6/technical-closure-20261208`. Local và remote HEAD khớp lúc preflight.

| Kết quả | Trước hotfix | Sau hotfix |
| --- | ---: | ---: |
| Ảnh chờ quyết định nội dung hoặc xem lại | 40 | 40 |
| Ảnh qua kiểm tra hình học của form | 38 | 40 |
| Ảnh bị từ chối do serialize ở chín chữ số | 2 | 0 |
| Ảnh có bbox cần chỉnh theo kiểm tra hình học hiện tại | 0 | 0 |
| Ảnh đã xác nhận từ trước | 55 | 55 |
| Revision được bảo toàn | 141 | 141 |

Trong 40 ảnh còn lại có 32 bản nháp, 5 ảnh chưa có revision và 3 ảnh Chưa chắc chắn. Cả 40 có dữ liệu bbox hiện hành qua kiểm tra hình học, gồm đề xuất V9.1 hiển thị mặc định ở 5 ảnh chưa có revision. Người kiểm định vẫn cần xem lại nội dung và quyết định riêng cho từng ảnh. Geometry PASS chỉ phản ánh cấu trúc nhãn và tọa độ trong biên.

Phân loại thao tác tại bàn giao gồm 37 ảnh chỉ cần kiểm định nội dung, 3 ảnh Chưa chắc chắn cần xem lại nội dung, 0 ảnh có lỗi hình học bắt buộc chỉnh và 0 ảnh bị chặn. Đối chiếu read-only trước commit vẫn có đúng 141 revision. Không có revision phát sinh kể từ snapshot đã kiểm toán.

Kiểm tra `WEB04188.jpg` revision 1 box 2 và `WEB05110.jpg` revision 1 box 6 bằng chính tọa độ đọc từ bản sao SQLite. Trình xác thực trước đây từ chối hai bản biểu diễn 9 chữ số. V9.2.4 đọc lại đúng tất cả tọa độ, lớp và số lượng sau serialize, với kiểm tra biên chính xác. Đối chiếu 85 revision ban đầu, 53 quyết định lô và 3 quyết định Chưa chắc chắn. Bản sao đầy đủ khớp kho thật từng dòng và SHA-256 của kho thật được kiểm tra trước/sau.

Trong nhóm 95 ảnh, chú giải mã lớp, số bbox và lỗi hình học được hiển thị riêng. Thống kê lớp phủ chỉnh sử dụng bbox hiện tại do canvas trả về. Các bộ lọc giúp mở đúng bản nháp hợp lệ, ảnh chưa có bản nháp hoặc ảnh cần kiểm tra tọa độ. Chọn **Chưa chắc chắn** để mở lại revision cần xem nội dung.

Targeted regression trên snapshot chốt có 38 ca đạt, 4 skip dành cho Edge, exit 0. Lượt Edge trên snapshot chốt có 3 ca đạt và 1 ca hết thời gian khi tìm tùy chọn nhóm xung đột. Chạy lại riêng ca này sau full regression trên đúng source và test cũ, đạt, exit 0. Các lượt Edge kiểm tra số liệu đổi theo thao tác thêm, đổi lớp hoặc xóa bbox; nhãn gốc đếm riêng; Test chỉ đọc; giữ tiến độ và xác nhận/chuyển ảnh. AppTest bổ sung xác nhận các bộ lọc trực quan và mở lại đúng ghi chú Chưa chắc chắn, exit 0. Full regression Windows đạt 1.279 ca, 12 skip, 83 subtest, exit 0. Lỗi camera PAUSED/CONNECTED không tái hiện. SHA-256 của bốn tệp mã/test khớp trước và sau các lượt trên snapshot chốt.

Phạm vi sửa gồm mã Studio cho hàng đợi làm tròn, các bài test liên quan và bằng chứng bàn giao. Dữ liệu phân tích thực chỉ thuộc nhóm 95. Gate được tham chiếu theo báo cáo đã công bố với trạng thái `BLOCKED`. Chủ dự án đã phê duyệt công bố Git phạm vi V9.2.4.
