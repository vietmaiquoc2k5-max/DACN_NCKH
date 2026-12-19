# Đo thao tác và thời gian trên fixture

So sánh V9.2.4 từ Git và V9.2.5 trên Windows, Python 3.10.11, cùng bốn ảnh và bốn bản nháp fixture. Dùng Streamlit AppTest trong cùng tiến trình. Một mẫu cho mỗi thao tác, gồm xử lý phía Studio, đọc ảnh và ghi SQLite fixture. Số đo chưa bao gồm mạng, thời gian render trình duyệt hoặc thời gian reviewer xem ảnh.

| Thao tác | V9.2.4 (ms) | V9.2.5 (ms) |
| --- | ---: | ---: |
| Mở trang bbox | 955,84 | 748,67 |
| Chuyển ảnh trong chi tiết | 280,88 | 282,37 |
| Xem tổng quan đủ bốn ảnh | 763,29 | 406,32 |
| Mở ảnh đầy đủ từ hàng đợi hoặc thư viện | 280,52 | 249,86 |
| Khôi phục cùng ảnh từ vị trí đã lưu trong URL | 814,00 | 733,82 |
| Lưu quyết định và chuyển ảnh | 573,28 | 546,83 |

Từ vị trí đã thấy ảnh đầu tiên, V9.2.4 dùng ba thao tác chuyển ảnh để xem đủ bốn ảnh. V9.2.5 dùng một thao tác mở **Thư viện ảnh**. Mỗi lần vào thư viện đọc tối đa bốn ảnh và hash nguồn, rồi thu nhỏ bản xem trước ở cạnh dài tối đa 720 pixel. Chế độ chi tiết dùng độ phân giải ảnh gốc. Khi lưu, dịch vụ kiểm tra lại hash và revision.

Lượt đo đầu tiên không phục hồi được vị trí do harness AppTest chưa cung cấp giá trị query params đã định dạng. Lượt đo bàn giao nạp URL tương đương chế độ và ảnh đang xem, rồi kiểm đúng ảnh sau khi khởi tạo lại. Thời gian là phép đo mẫu, chưa đủ để kết luận mọi tác vụ sẽ nhanh hơn trong Studio thật.
