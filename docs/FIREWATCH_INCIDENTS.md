# Xử lý sự cố trong FireWatch

## Cách sử dụng

- Mở **Tổng quan** để xem số hồ sơ đang chờ xử lý trong lịch sử gần đây. Cảnh báo đang diễn ra và cảnh báo kỹ thuật được hiển thị riêng.
- Trong **Cảnh báo & lịch sử**, danh sách chờ gom các lần ghi nhận liên tiếp theo camera, loại và cấp cảnh báo. **Lịch sử sự kiện** vẫn giữ từng bản ghi. Số lần trên thẻ chỉ tính trong tập dữ liệu đã lọc. Bản ghi trước khi nâng cấp được giữ độc lập.
- Khoảng cách tối đa giữa hai lần ghi nhận cùng hồ sơ là 120 giây. Khi camera bắt đầu phiên mới, AI trở về SAFE, người trực đánh dấu báo giả hoặc loại cảnh báo thay đổi, lần ghi nhận tiếp theo mở hồ sơ mới. Cơ chế xác minh qua nhiều khung hình và thời gian chống lặp của bộ phát hiện vẫn được áp dụng.
- Các sự kiện VIDEO_TEST xuất hiện ở **Cảnh báo & lịch sử → Video kiểm thử**. Hệ thống không gửi Web Push hay chuyển tiếp các sự kiện này.
- Admin có thể vào **Cài đặt hệ thống → Thông báo** để bật riêng Telegram và còi cho mọi video thử trên trạm. Cả hai mặc định tắt và tự tắt khi khởi động lại máy chủ. Mỗi kênh chỉ kích hoạt tối đa một lần mỗi 60 giây trên từng camera khi AI xác nhận sự kiện mới. Còi thử kéo dài 5 giây và tuân theo cài đặt tắt âm thanh chung.
- Tin **[KIỂM THỬ]** gửi đến cùng đích với cảnh báo thật. Cần kiểm tra kết nối Telegram thành công và bật gửi trên camera tương ứng. Tắt công tắc sẽ ngăn các tin thử còn chờ gửi. Tin đã chuyển tới Telegram không thể thu hồi bằng công tắc này.

## Còi và phản hồi trên web

- Khi AI có **nghi vấn**, web hiển thị cảnh báo màu vàng. Nếu đã kiểm tra và bật Telegram cho trạm cùng camera, FireWatch xếp hàng tin nghi vấn tối đa một lần mỗi phút cho mỗi camera. Tin hết hạn sau 15 giây và được kiểm tra lại trước khi gửi. Chưa phát còi ở mức này.
- Khi AI đủ điều kiện phát cảnh báo, FireWatch yêu cầu phát còi phần mềm trên máy chạy trạm ngay, trừ khi đang tắt âm thanh trong cài đặt. Trang web hiển thị cảnh báo và cho phép tắt riêng từng còi ngay cả khi chưa có mã hồ sơ. Hệ thống không điều khiển còi tòa nhà.
- Việc vẽ ảnh, ghi hồ sơ, lập lịch video và đưa thông báo vào hàng đợi chạy nền. Telegram và Web Push sử dụng các luồng gửi riêng. Cả hai cần lưu thành công bản ghi trước khi gửi cảnh báo đã xác minh. Khi gặp lỗi ghi dữ liệu, kiểm tra cảnh báo kỹ thuật và nhật ký. Lệnh phát còi cục bộ độc lập với việc lưu hồ sơ.
- Vào **Cài đặt hệ thống → Chẩn đoán hệ thống** để xem độ trễ từ khung hình đủ điều kiện tới lúc yêu cầu phát còi. Chỉ số này chưa tính thời gian xác minh trước khung hình đó, độ trễ loa hoặc thời gian chuyển tin đến điện thoại.

| Nút trên web | Phạm vi và kết quả |
|---|---|
| Đã tiếp nhận | Lưu tài khoản và thời điểm, dừng chuyển tiếp, giữ còi và hồ sơ ở danh sách đang xử lý. |
| Tắt còi | Tắt âm thanh của đúng hồ sơ đã chọn. Không tiếp nhận, đóng hồ sơ hay ngăn chuyển tiếp. |
| Xác nhận cháy | Ghi nhận cháy thật và dừng chuyển tiếp. Nếu còi còn hoạt động, chọn Tắt còi riêng khi cần. |
| Báo giả | Đóng hồ sơ báo giả, dừng chuyển tiếp và tắt còi của hồ sơ đó. |

Các thao tác áp dụng cho cả hồ sơ, kể cả các bản ghi cùng hồ sơ ngoài bộ lọc. Khi nhiều camera cùng cảnh báo, còi vẫn phát cho đến khi hết sự cố đang yêu cầu âm thanh. Chức năng này dùng chung cho Admin và Quản lý. API cũ vẫn có cơ chế xác nhận riêng.

## Cảnh báo kỹ thuật

FireWatch hiển thị cảnh báo trong web và ghi nhật ký khi đang vận hành. Thời gian chờ tính từ khi phát hiện dấu hiệu liên tục, không phải cam kết về độ trễ.

| Dấu hiệu | Thời gian chờ mặc định |
|---|---|
| Luồng hình không còn cập nhật | 5 giây |
| AI không trả kết quả ổn định | 8 giây |
| Hình gần như đồng màu, quá tối hoặc quá sáng | 10 giây |
| Ít chi tiết, nghi mờ | 15 giây |
| Hình thu nhỏ không đổi | 30 giây |

Cảnh tĩnh và phòng tối có thể tạo cảnh báo nhầm. Kiểm tra hình trực tiếp trước khi kết luận. Chức năng chạy chung tiến trình với ứng dụng nên không phát hiện được chính máy chủ mất điện hoặc ứng dụng ngừng chạy.

## Video minh chứng

Chọn **Xem chi tiết**. Video có thể cần hơn 20 giây để xuất hiện. Mở lại chi tiết sau khi ghi xong. Hệ thống lấy mẫu tối đa 4 khung hình/giây, rộng tối đa 640 px, không thu âm. Mỗi hồ sơ có một clip WebM quanh lần ghi nhận đầu tiên. Luồng mới khởi động hoặc mất kết nối có thể cho clip ngắn hơn. Khoảng trống hơn một giây giữa các mẫu được đánh dấu NO SIGNAL.

Video lưu ở `alerts/clips/<tên tệp SQLite>/<mã hồ sơ>.webm`. Cần theo dõi dung lượng đĩa, giới hạn quyền đọc và đặt lịch lưu trữ phù hợp. Mặc định giữ toàn bộ clip. Xem [tùy chọn dọn video đã xử lý](FIREWATCH_OPERATIONS.md). Nếu OpenCV thiếu bộ mã hóa VP8 hoặc không ghi được tệp, kiểm tra nhật ký và ảnh minh chứng.

## Chuyển tiếp Telegram

Mặc định tắt. Dùng biến môi trường của tiến trình khởi chạy. Ví dụ PowerShell dưới đây dùng thời gian chờ minh họa 60 giây. Thay giá trị mẫu bằng ID nhóm trực dự phòng đã được phép nhận ảnh sự cố.

```powershell
$env:FIREWATCH_ESCALATION_CHAT_ID = '<ID nhóm dự phòng>'
$env:FIREWATCH_ESCALATE_SECONDS = '60'
.\chay_giao_dien_web.bat
```

Khởi động lại ứng dụng sau khi đổi cấu hình. Kiểm tra kết nối bằng tài khoản bot của dịch vụ và bật Telegram cho hệ thống cùng camera cần dùng. Thử với môi trường riêng trước khi vận hành. Kiểm tra kết nối tới nhóm chính không xác minh quyền gửi vào nhóm dự phòng.

Mỗi hồ sơ mới đủ điều kiện có một lịch chuyển tiếp, tính từ lần ghi nhận đầu. Cùng bot gửi sang nhóm dự phòng nếu trạng thái còn UNREAD. Tin gửi thành công tới nhóm chính không thay thế xác nhận của người trực. Lịch chờ có thể tiếp tục khi khởi động lại và bật lại Telegram. Hệ thống kiểm tra trạng thái trước mỗi lần gửi, không thể thu hồi yêu cầu đã chuyển sang Telegram. Đặt thời gian chờ bằng 0 và bỏ ID dự phòng để tắt. Hai nhóm dùng chung bot và đường truyền nên cùng chịu ảnh hưởng khi mất Internet.

## Hướng dẫn thoát nạn theo tầng

Trong **Quản lý camera → Phân tầng tòa nhà**, gán tầng cho từng camera. Dùng tên camera để ghi tên phòng hoặc khu vực. Không suy ra số tầng từ mã camera. Với nhiều tòa, dùng tên tầng có cả mã tòa để tránh trùng phương án.

Trong **Sơ đồ thoát nạn theo tầng**, chọn đúng tên tầng, nhập hướng thoát, lối thay thế và điểm tập kết, đối chiếu phương án đã duyệt rồi chọn **Lưu hướng thoát**. Có thể lưu hướng dẫn chữ độc lập với ảnh. Khi phương án thay đổi cần cập nhật cả hai phần. Gỡ ảnh không tự gỡ hướng dẫn chữ.

Mỗi cảnh báo mới lưu tầng và khu vực camera tại thời điểm phát hiện. Telegram dùng hướng dẫn còn hiệu lực lúc gửi, kể cả khi chuyển tiếp. Người nhận cần đối chiếu tầng mình đang đứng và tình trạng thực tế của lối đi. Vị trí camera không xác định chính xác điểm bắt lửa.

Trong **Quản lý camera → Sơ đồ thoát nạn theo tầng**, Admin chọn hoặc nhập tên tầng, tải ảnh PNG/JPEG (tối đa 8 MB, 16 triệu điểm ảnh) và đối chiếu ảnh với phương án đã duyệt trước khi đăng. Dùng tên tầng phân biệt được cả tòa nhà nếu trạm quản lý nhiều tòa. Gỡ hoặc thay ảnh khi mặt bằng thay đổi. Ảnh được lưu trong SQLite và có thể xem bởi cả Admin lẫn Quản lý.

Trên **Tổng quan → Hướng dẫn thoát nạn và sơ đồ tầng**, chọn tầng người xem đang đứng. Khi AI báo cháy hoặc còi đang hoạt động, hướng dẫn cũng xuất hiện ở đầu trang. Có thể xem lại trong phần chi tiết sự kiện. Sơ đồ là ảnh tĩnh, không xác định vị trí người xem hoặc tình trạng từng lối thoát. Nếu thiếu ảnh, xem chỉ dẫn niêm yết tại chỗ.

Thông báo Telegram có hướng dẫn ngắn. Hệ thống không tự gọi 114 hay phát thông báo qua loa tòa nhà. Video thử có nhãn diễn tập. Khi cùng xảy ra cảnh báo thật và diễn tập, hướng dẫn cho sự cố thật được ưu tiên.

Tham khảo [khuyến cáo của Cục Cảnh sát PCCC và CNCH](https://hocvienpccc.bocongan.gov.vn/blog/an-toan-phong-chay-chua-chay-va-thoat-nan-doi-voi-nha-chung-cu_7654).
