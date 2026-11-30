# Checklist nghiệm thu vận hành MT5

**BLOCKED/NOT_RUN.** Chưa có bốn nguồn staging được phép, MediaMTX/cấu hình HTTPS/RTSPS đã duyệt, GPU/export runtime và đích Telegram thật. Các lần smoke fixture và benchmark PyTorch local là bằng chứng phạm vi riêng. Chỉ chạy các bước dưới sau duyệt endpoint, giờ vận hành và quyền footage.

| Bước | Cách chạy sau khi có điều kiện | Biên nhận và ngưỡng |
|---|---|---|
| Preflight | Pin SHA, video/model hash, MediaMTX version/digest, GPU driver, CUDA, ONNX/OpenVINO version. Cấp bốn nguồn ID riêng và secret qua môi trường. Xác minh IP/port loopback hoặc VLAN staging, CA/SAN và clock đồng bộ. | Manifest không chứa credentials hay URI thật. Ghi source type và codec. |
| MediaMTX | Kiểm cấu hình bằng version được pin. Với harness loopback, chuẩn bị cấu hình/FFmpeg/fixture được phép như scripts/verify_week7_mediamtx_security.py; chạy với --output-root trỏ run staging. Harness scripts/verify_week7_rtsp_metrics.py tạo 4 luồng RTSP mô phỏng; dùng --duration-seconds và --output-root riêng. Nguồn thực chạy theo cấu hình staging riêng. | Ghi listener, publish/read 4 nguồn, không dùng tệp local làm bằng chứng RTSP thật. |
| Lifecycle | Khởi động dashboard/api, xác nhận không có worker khi chưa Connect. Mở 4 camera, gây mất một nguồn có kiểm soát, ghi trạng thái và recovery. Refresh, Disconnect theo từng ID và kiểm thread/capture được giải phóng. | Worker/tracker khác giữ nguyên, không lẫn track và event. Ghi timeout/reconnect và SQLite event IDs. |
| GPU và CPU export | Dùng cùng bốn nguồn, checkpoint và ngưỡng. Trước đo CPU, lưu export hash và parity CPU ONNX/OpenVINO theo lớp, boxes và event. Đo FPS inference hoàn tất theo từng stream, p95, drops, RAM/VRAM. | GPU ≥15 FPS/luồng, CPU ≥5 FPS/luồng sau export hỗ trợ. Ghi rõ cửa sổ đo và luồng chậm nhất. |
| Telegram/SQLite | Dùng dest đã duyệt và ảnh thử đã khử định danh. Ghi event ID, mốc xác nhận, queue, provider ack và thời điểm **thực thấy ảnh trên điện thoại**. Restart staging và kiểm lịch sử vẫn có event; ACK/dismiss. | Ảnh đúng event/camera, đến điện thoại ≤5 s. API ack tách khỏi phone receipt. |
| Soak | Chạy staging ≥7.200 giây với 4 nguồn và kịch bản mất một nguồn. scripts/benchmark_week7_stability.py hỗ trợ --duration-seconds 7200 và --source lặp; dùng env:VARIABLE_NAME qua argv để giữ URI/credential ngoài log. Tách fixture, RTSP mô phỏng và camera được phép trong receipt. | Start/end UTC, log per-stream, phục hồi, memory, drops và sự kiện. Không ghi đè run cũ. |
| Demo | Dùng kịch bản 4 phút sẵn có, ghi đúng chế độ file/mock/RTSP và nhãn PARTIAL. Đo thời lượng bằng ffprobe rồi băm và duyệt footage trước chia sẻ. | PENDING_RECORDING cho tới khi có video thật 3–5 phút. |

Không thay OP khoa học để phục vụ smoke. Chưa có số đo live V5.

Lệnh soak mẫu để người vận hành điền secret qua môi trường và chạy sau duyệt nguồn:

~~~powershell
.venv-test/Scripts/python.exe scripts/benchmark_week7_stability.py --duration-seconds 7200 --source env:CAMERA_RTSP_CAM01 --source env:CAMERA_RTSP_CAM02 --source env:CAMERA_RTSP_CAM03 --source env:CAMERA_RTSP_CAM04 --output-dir <APPROVED_NEW_RUN_DIR>
~~~

Người vận hành thiết lập FIREWATCH_RTSP_HOSTS theo host được duyệt. Kiểm đường dẫn runtime/checkpoint và chính sách Telegram trước khi khởi chạy. Chưa chạy lệnh mẫu này.
