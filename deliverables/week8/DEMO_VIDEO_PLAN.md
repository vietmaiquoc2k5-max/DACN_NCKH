# Kịch bản quay demo FireWatch

**PENDING_RECORDING.** Dự kiến 4:00. Ghi SHA và bối cảnh ở cảnh mở đầu.

| Thời gian dự kiến | Hình | Lời thuyết minh |
|---|---|---|
| 0:00–0:20 | Màn hình tiêu đề và SHA rút gọn | FireWatch phát hiện khói/lửa theo frame và xác nhận theo thời gian. |
| 0:20–0:50 | Dashboard chưa kết nối, gán file đã làm mờ, bấm kết nối | Nguồn được chủ động mở từ giao diện. |
| 0:50–1:30 | Clip được phép có khói/lửa, hộp phát hiện và lịch sử | Hộp frame và sự kiện là hai cấp kết quả. Chỉ minh họa cảnh báo nếu phiên quay thực sự tạo được. |
| 1:30–2:05 | Clip âm tính và bố cục 1/4/9, có thể dùng dữ liệu mock ghi nhãn | Một demo âm tính không đủ để tính FAR. Ô trống không phải luồng camera đang chạy. |
| 2:05–2:40 | Lịch sử SQLite và ACK/dismiss | Đọc cùng event ID và camera, xác nhận trạng thái sau refresh. |
| 2:40–3:20 | Ảnh và vị trí trong notifier mock. Cảnh điện thoại chỉ khi được phép | Gắn nhãn mock. Với điện thoại thật, ghi thời điểm xác nhận và thời điểm nhận, che thông tin cá nhân. |
| 3:20–4:00 | FPS từng luồng, dừng và slide giới hạn | Ghi số thực đo cùng backend. Đánh dấu rõ file replay, RTSP giả lập hay camera thật. Nêu gate BLOCKED và OP PROVISIONAL. |

Checklist trước ghi hình: checkout cô lập, video được duyệt, DB riêng, chặn đường gửi thật, che URI/token/GPS, đóng app ngoài. Checklist sau ghi hình: rà từng cảnh và âm thanh, ghi SHA video/checkpoint và thông số quay, xuất MP4 theo quy định trường. Dùng nhãn “minh họa” ở các cảnh mock. Kịch bản đã soạn, chưa có bản ghi hoặc biên nhận diễn tập.

## Chuẩn bị ghi V6

Demo vẫn PENDING_RECORDING. Dùng bốn nguồn tổng hợp từ staging, hiển thị nhãn SIMULATED_RTSP. Quay startup rồi Connect, chọn lưới 4, ngắt và reconnect một nguồn, ACK/lịch sử SQLite, Disconnect. Nếu cần sự kiện minh họa, dùng event fixture và ghi rõ synthetic/mock; không minh họa như detector đã nhận ra cháy thật. Chèn số đo luồng chậm nhất cùng backend và cảnh báo ngưỡng GPU chưa đạt. Ảnh điện thoại chờ đích và giờ được duyệt; trong bản quay demo nội bộ có thể trình bày mock với nhãn rõ. Không chụp credentials, host riêng, tọa độ hoặc nhãn GT. Khi có các clip đã duyệt, dựng 3–5 phút theo timeline trên rồi dùng ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 và SHA-256. Chưa có file demo đã quay.

## V8 — chuẩn bị quay

Giữ timeline 4 phút và trạng thái PENDING_RECORDING. EXE đã chạy dashboard loopback với DB riêng. Khi quay, hiển thị bản ứng viên ecd122bb7845 và phân biệt RTSP tổng hợp, ảnh Public Domain dùng kiểm parity và clip sự kiện được duyệt. Chứng thư staging V6 hết hạn 07/12/2026 lúc 18:44:48 giờ Việt Nam. Xác minh môi trường và chứng thư trước khi quay TLS. Kết quả GPU và soak lấy từ [biên nhận V8](validation/FINAL_DEPLOYMENT_RECEIPT.json). Chỉ thêm cảnh điện thoại khi đã có quyền gửi và biên nhận thực tế.
