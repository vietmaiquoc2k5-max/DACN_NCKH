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

## Checklist quay demo 3–5 phút & kiểm tra Telegram thật (`cd404ea4`)

1. **Chuẩn bị môi trường cô lập:**
   - Checkout nhánh `week8/final-integration-closure` tại `cd404ea4` (hoặc chạy `dist/FireWatch/FireWatch.exe` đã kiểm trên `cd404ea4`), dùng `FIREWATCH_DB_PATH` riêng (DB sạch), `YOLO_AUTOINSTALL=false`.
   - Chuẩn bị tối đa 4 nguồn đã duyệt/làm mờ hoặc 4 luồng RTSP giả lập gắn nhãn `SIMULATED_RTSP`; giữ `Gate = BLOCKED` và `OP = PROVISIONAL` trên slide/mở đầu.
2. **Timeline quay 3–5 phút (dự kiến 4:00):**
   - `0:00–0:20`: Hiện SHA `cd404ea4`, nhánh `week8/final-integration-closure`, trạng thái `PARTIAL` / `Gate BLOCKED`.
   - `0:20–0:55`: Mở dashboard ở trạng thái chưa kết nối (`MANUAL START`), chọn nguồn video đã làm mờ / `SIMULATED_RTSP`, bấm **Bắt đầu giám sát**.
   - `0:55–1:45`: Chuyển lưới `1 / 4 / 9`, cho thấy bounding box frame-level và sự kiện sau `TemporalVerifier` (`SUSPECT` → `FIRE`), nhấn ACK/Dismiss trên lịch sử SQLite.
   - `1:45–2:30`: Thử ngắt kết nối 1 nguồn (`cam1`) → hiển thị `RECONNECTING` → khôi phục `CONNECTED` (không sinh cảnh báo giả sau `Disconnect`).
   - `2:30–3:20`: Trình bày cảnh báo ảnh + vị trí (mặc định gắn nhãn `MOCK` nếu chưa cấp quyền gửi thật).
   - `3:20–4:00`: Đối chiếu số liệu thực đo từ `CLOSURE_INTEGRATION_RECEIPT.json` (`21.036 FPS` chậm nhất trong soak `7200.384s`, `0` lỗi H.264, `20.74–20.97 FPS` GPU, `10.65–10.86 FPS` ONNX CPU) và nêu rõ các blocker còn lại.
3. **Checklist kiểm tra nhận ảnh Telegram thật (chỉ thực hiện khi người dùng cấp quyền & token/chat_id):**
   - Nạp `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` qua biến môi trường (tuyệt đối không lưu vào file/repo hoặc quay lộ màn hình).
   - Kích hoạt 1 sự kiện xác nhận trong môi trường staging, ghi lại 2 mốc thời gian độc lập: `t_confirmed_utc` (trên log hệ thống) và `t_phone_received_utc` (ảnh chụp màn hình điện thoại nhận được ảnh kèm bbox), tính độ trễ $\Delta t = t_{\text{phone}} - t_{\text{confirmed}} \le 5\text{s}$.
   - Che thông tin cá nhân/chat_id trước khi đính kèm ảnh chụp màn hình vào hồ sơ.
4. **Hậu kiểm sau quay:** Chạy `ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 <demo.mp4>` (bảo đảm 180–300 giây) và tính `Get-FileHash <demo.mp4> -Algorithm SHA256`.
