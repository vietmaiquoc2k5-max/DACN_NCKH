# Checklist nghiệm thu vận hành MT5

**Nghiệm thu production BLOCKED.** Checklist ban đầu và kết quả staging V6 được tách riêng bên dưới. Chưa có nguồn camera thật và đích Telegram được phép. Các lần smoke fixture và benchmark PyTorch local là bằng chứng phạm vi riêng. Chỉ chạy các bước dưới sau duyệt endpoint, giờ vận hành và quyền footage.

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

## V6 • Kết quả đã chạy

- 4/4 nguồn H.264 320×240/15 FPS tổng hợp publish/read. Runtime CPU PyTorch giữ worker qua refresh, tracker/verifier riêng, một nguồn reconnect 4.52 s, ba nguồn còn lại tiếp tục, Disconnect và cleanup đạt. SQLite lưu event bơm thử. Luồng chậm nhất CPU PyTorch 2.00 FPS trong 15.03 s.
- ONNX CPU adapter trên RTSP mô phỏng: luồng chậm nhất 8.06–8.15 FPS, vượt 5 FPS trong **hai cửa sổ thử ngắn**, chưa xác nhận deployment. CUDA FP16 worker chuẩn: 4.82–5.57 FPS, **dưới 15 FPS**. Queue giới hạn 1; có frame drop và GPU utilization mẫu thấp. Chưa profile để quy nguyên nhân duy nhất cho decode, lịch chạy worker hoặc dùng chung detector. Hai phép đo RTSP dùng chung publisher với soak đang chạy. Không so với tensor-only như cùng hệ thống.
- ONNX parity 4 tensor cố định, max |Δ| 0.00125122; NMS cùng output rỗng trên 4 tensor, probe dương synthetic riêng đạt. ORT CPU được pin, không fallback. OpenVINO không chạy.
- Mock sendPhoto: FIRE/SMOKE, event/camera, confidence, ảnh bytes và thời điểm đã kiểm. Location fixture không GPS, chưa xác minh, không có link Maps trong caption theo hợp đồng. Một assertion lúc đầu giả định link cho địa chỉ-only và định dạng 92%; chạy lại theo hợp đồng, exit 0. Không thực hiện phone receipt.
- Soak 7.200 giây **RUNNING tại snapshot**, chương trình thu số mẫu đang tiếp diễn. Đã ghi ngắt và phục hồi publisher. Chưa có thời lượng cuối hoặc chứng nhận đủ 2 giờ. Theo dõi supervisor receipt và stability_summary trong output ignored. [Receipt và lệnh](V6_STAGING_EXECUTION_RECEIPT.json).
