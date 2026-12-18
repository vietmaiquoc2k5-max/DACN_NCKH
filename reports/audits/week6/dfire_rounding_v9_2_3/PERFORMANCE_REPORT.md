# Hiệu năng trước và sau trên cùng máy Windows

Đo bằng Python 3.10.11, Streamlit AppTest, đối chiếu mã V9.2.2 từ Git với mã V9.2.3. Các thao tác giao diện và ghi lô chạy trên fixture cô lập giống nhau. Mỗi thao tác UI có một mẫu. Phân tích 95 ảnh thật chỉ đọc các nguồn đã pin, lấy trung vị ba lượt. Lập danh sách từ snapshot dùng trung vị mười lượt với lịch sử trống để tách chi phí phân loại nguồn.

| Thao tác | V9.2.2 (ms) | V9.2.3 (ms) |
| --- | ---: | ---: |
| Mở trang bbox trong AppTest | 972,50 | 741,85 |
| Đổi ảnh | 314,14 | 264,31 |
| Mở lại bản nháp | 305,85 | 249,28 |
| Lập phạm vi duyệt lô hai ảnh | 264,94 | 250,94 |
| Ghi lô hai ảnh trong fixture | 797,97 | 507,67 |
| Phân tích mới 95 ảnh | 641,34 | 759,61 |
| Lập danh sách từ snapshot nguồn | 0,06 | 0,14 |

Các mẫu AppTest đo phần xử lý trên máy chạy Studio. Thứ tự chạy có thể làm nóng cache và mỗi thao tác chỉ đo một lần, nên chưa có căn cứ kết luận tốc độ tương tác đã cải thiện. Lượt quét 95 ảnh của V9.2.3 bao gồm tái tạo đề xuất V9.1 và kiểm tra nhãn đã serialize.

Studio dùng lại snapshot phân tích nguồn trong cùng phiên theo token, phiên bản thuật toán và danh sách SHA-256 ảnh/nhãn. Lịch sử reviewer đọc lại từ SQLite sau mỗi rerun và ghép theo revision hiện tại. Khi ghi lô, nguồn được đọc lại và đối chiếu trong giao dịch, cùng hash của đề xuất và revision đã xác nhận.
