# Kịch bản quay demo FireWatch

**PENDING_RECORDING.** Dự kiến 4 phút. Dùng ứng viên bàn giao trên nhánh `week8/final-integration-closure`. Base `f07ce683` là mốc chuẩn bị. Hiển thị kết quả `git rev-parse HEAD` của commit được nhóm duyệt trước khi quay, cùng SHA-256 model. Benchmark lịch sử quy chiếu `cd404ea4`.

## Chuẩn bị chạy

1. Mở bản checkout nội bộ đã chốt. Cài môi trường và kiểm checkpoint theo [README](../../README.md).
2. Đặt DB riêng và mở dashboard localhost. Ví dụ PowerShell:

   ```powershell
   git rev-parse HEAD
   Get-FileHash .\best.pt -Algorithm SHA256
   $env:FIREWATCH_DB_PATH = Join-Path ([IO.Path]::GetTempPath()) ("firewatch-demo-" + [guid]::NewGuid() + ".db")
   $env:FIREWATCH_MODEL_PATH = (Resolve-Path .\best.pt).Path
   $env:YOLO_AUTOINSTALL = "false"
   .venv\Scripts\python.exe -m streamlit run web_app.py --server.address 127.0.0.1
   ```

3. Chọn clip được phép sử dụng, đã che nhận diện. Nếu dùng MediaMTX replay, ghi nhãn `SIMULATED_RTSP`. Dùng môi trường quay không cấu hình đích gửi cảnh báo thật. Telegram `DEFERRED_BY_USER`.

| Thời gian dự kiến | Nội dung quay |
|---|---|
| 0:00–0:20 | Tiêu đề, SHA, tên backend và trạng thái nghiên cứu `PARTIAL`. |
| 0:20–0:50 | Dashboard chưa kết nối. Gán nguồn đã duyệt rồi bấm **Kết nối**. |
| 0:50–1:30 | Khung hình phát hiện khói/lửa và sự kiện sau Temporal Verifier. Nêu rõ sự khác nhau giữa hộp từng frame và sự kiện. |
| 1:30–2:05 | Bố cục 1/4/9. Cho thấy camera nào đang chạy. Dùng nguồn âm tính để minh họa hành vi, không dùng đoạn này làm exposure đo FAR. |
| 2:05–2:40 | Lịch sử SQLite, cùng mã sự kiện qua refresh, ACK hoặc dismiss. |
| 2:40–3:20 | Disconnect và reconnect một nguồn. Cho thấy các ô còn lại giữ trạng thái. |
| 3:20–4:00 | Kết quả benchmark của cấu hình đã đo, nguồn 30 FPS, GPU 20,74–20,97 FPS và ONNX CPU 10,65–10,72 FPS theo luồng chậm nhất. Soak 7.200,384 giây. Kết thúc với `Gate BLOCKED` và OP `PROVISIONAL`. |

Nếu phiên quay không có sự kiện thực, giữ trạng thái demo tương ứng. Gắn nhãn rõ cho bất kỳ minh họa nào. Rà toàn bộ hình ảnh và âm thanh, che nhận diện, địa chỉ nội bộ, vị trí và thông tin truy cập. Lưu SHA-256 và xác nhận thời lượng 180–300 giây:

```powershell
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height -of json "<demo.mp4>"
Get-FileHash "<demo.mp4>" -Algorithm SHA256
```
