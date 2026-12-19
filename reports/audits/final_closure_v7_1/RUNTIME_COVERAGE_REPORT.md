# Phạm vi xử lý và độ trễ

## Đối chiếu V7

[V7_COUNTERS.csv](V7_COUNTERS.csv) tổng hợp từng camera từ CPU.json, SOAK.json và telemetry V7. CPU ONNX 416 đạt coverage trung bình 40,46%. GPU PyTorch FP16 640 đạt 78,55%. Khác kích thước và cửa sổ đo nên không tính hệ số tăng tốc.

Coverage = processed_frames / captured_frames trong cùng kỳ. CameraManager trì hoãn một frame khi giới hạn nhịp rồi có thể thay frame đang chờ bằng frame mới hơn. Xem xử lý skips_rate_limit và skips_queue_overwrite trong src/camera_manager.py. Hai biến đếm sự kiện có thể cùng phản ánh một frame. Các snapshot còn có frame đang xử lý và sai khác biên cửa sổ. Không lấy tổng làm số frame mất hay lấy phần vượt làm số trùng chính xác.

CAM-10 CPU có 1.807 thu, 731 xử lý, chênh 1.076 nhưng rate 132 và overwrite 1.077 vượt chênh 133. CAM-10 GPU có 216.005 thu, 169.760 xử lý, chênh 46.245 nhưng rate 38.941 và overwrite 46.230 vượt chênh 38.926. Chênh không bao gồm mất tín hiệu trước capture.

## V7.1 · PASS_STAGING_2H

[Receipt](SOAK_V71.json) và [1.440 mẫu](SOAK_V71.jsonl) tại 231d26a8, tiến trình thoát 0. Chạy MediaMTX tổng hợp 4 × 640×360, 30 FPS mỗi nguồn, PyTorch CUDA FP16 640, batch tối đa 4. Trong 7.200,140 s đạt tổng 92,248 FPS, chậm nhất 22,876 FPS và coverage trung bình 76,88%. Không có inference failure hay timeout. Các thay đổi sau trên API và công cụ offline không nằm trên đường đo headless. Docker, parity và các test khác dùng chung máy trong phần đầu nên không quy thay đổi tốc độ cho riêng bản sửa.

|Camera|Thu|Xử lý|Chênh|Rate|Overwrite|FPS|Coverage|Latency p50/p95 ms|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|CAM-10|216004|166572|49432|42114|49391|23.135|77.12%|47.0/63.0|
|CAM-11|216004|166489|49515|42053|49476|23.123|77.08%|47.0/63.75|
|CAM-12|216003|166424|49579|42415|49548|23.114|77.05%|47.0/63.0|
|CAM-13|216003|164713|51290|44066|51209|22.876|76.25%|47.0/63.0|

Trong telemetry, độ trễ capture tới inference lấy mẫu ở cả bốn luồng có trung vị 16 ms, p95 32 ms. Thời gian đợi GPU lấy mẫu có trung vị 7,371 ms, p95 17,098 ms. Đây là snapshot, khác thống kê latency của profiler trong bảng. Không cộng các phân vị. Phép dừng và mở CAM-10 trong ứng dụng được tách khỏi [gián đoạn hạ tầng](RTSP_RECOVERY_REPORT.md).

Trung vị private memory mỗi 15 phút lần lượt là 2670,88 / 2671,55 / 2672,97 / 2672,98 / 2673,64 / 2673,64 / 2673,64 / 2673,64 MiB. Trong 15 phút cuối trung vị RSS 400,33 MiB, VRAM toàn thiết bị 743,5 MiB và GPU 20%. [CPU](CPU_SAMPLES.csv) bắt đầu muộn, chỉ có 639 mẫu với trung vị tiến trình chuẩn hóa 6,96% và toàn máy 24,2%. Không ngoại suy vận hành dài ngày.

V7 ghi 317.735 dòng cảnh báo half. Bản sửa kiểm tra cấu hình Ultralytics, dùng quantize=16 khi hỗ trợ và giữ half cho phiên bản cũ. Không chặn warning toàn cục. Số dòng deprecated half ở lượt mới bằng 0.

## Các phép đo riêng

- [Video tệp](VIDEO_BENCHMARK.json) đồng bộ có backpressure, chạy cùng thời gian soak. Bốn nguồn × 189 frame có 134 / 189 / 0 / 0 frame có box, khoảng 9,416 FPS mỗi nguồn. Box chưa phải sự kiện.
- [Chrome và Compose](DOCKER_E2E_REPORT.md) đo client thử riêng, 5,50–5,75 FPS hiển thị. p95 từ nhận tin đến callback thứ hai 37,30 ms. Không đo thời gian photon tới màn hình.
- Các kết quả kỹ thuật không chứng minh MT3, độ chính xác hay hiệu năng trên camera vật lý.
