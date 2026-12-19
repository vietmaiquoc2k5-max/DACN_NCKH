# Nguyên nhân và cách sửa serialize bbox

Trước hotfix, xác nhận đề xuất bbox D-Fire gọi `validate_boxes` để làm tròn tâm, chiều rộng và chiều cao độc lập tới 9 chữ số thập phân. Hàm `label_counts` sau đó tính hai cạnh của mỗi trục bằng Fraction. Một box sát biên có thể đi ra ngoài khi tâm và nửa kích thước bị làm tròn theo hai hướng khiến sai số cộng lại. Lỗi xuất hiện trong bước biểu diễn, dù dữ liệu đã lưu có box nằm trong biên.

- `WEB04188.jpg`, revision 1, box 2 lớp Lửa. Vượt cạnh dưới 2,195 × 10⁻⁷ px sau serialize 9 chữ số.
- `WEB05110.jpg`, revision 1, box 6 lớp Khói. Vượt cạnh trên 1,8 × 10⁻⁷ px sau serialize 9 chữ số.

Trong nhóm đề xuất làm tròn, `serialize_review_boxes` ưu tiên biểu diễn thập phân ngắn nhất đọc lại thành đúng giá trị đã lưu. Nếu biểu diễn đó vượt biên, dùng biểu diễn thập phân chính xác của giá trị binary64 và kiểm tra lại. Cả hai nhánh đều qua `label_counts` với kiểm tra biên chính xác và kiểm tra round-trip giữ từng tọa độ. Nếu cả hai biểu diễn không hợp lệ, yêu cầu xác nhận bị từ chối. Hàm giữ nguyên lớp, thứ tự, số box và tọa độ đã lưu. Không áp dụng dung sai hay dịch/clamp box.

Hai ca thật được tái hiện và kiểm tra V9.2.4 trên bản sao SQLite. Bài kiểm thử fixture bao phủ cả bốn cạnh, nhiều bbox khác lớp, trường hợp cần biểu diễn binary64 chính xác và trường hợp thật sự vượt biên vẫn bị từ chối. Xem `SERIALIZATION_BEFORE_AFTER.csv` và `TEST_RECEIPT.json`.

Thống kê nhãn gốc đọc từ chuỗi tọa độ trong nhãn YOLO đã pin. Thống kê lớp phủ đang chỉnh lấy danh sách bbox của canvas sau khi thêm, đổi lớp hoặc xóa. Hai lớp phủ được đếm riêng. Số vi phạm là số bbox có hình học không hợp lệ, còn mức vượt biên là độ dịch lớn nhất qua bốn cạnh theo kích thước ảnh.

Ví dụ `WEB04008.jpg` có 2 Khói và 6 Lửa, tổng 8 bbox. Dòng nhãn gốc báo 2 vi phạm, còn bản nháp revision 1 có cùng số lượng đối tượng và qua kiểm tra hình học. Các số này lấy từ bản đọc lại của ảnh và revision, độc lập với chú giải mã lớp.
