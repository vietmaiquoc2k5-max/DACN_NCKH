# FireWatch V7.1

## 1. Phát hiện sớm lửa và khói từ camera

Từ dự đoán trên ảnh đến cảnh báo có thể kiểm tra Lê Minh Thiên  ·  Mai Quốc Việt GVHD ThS. Nguyễn Hữu Trung

Nghiên cứu khoa học sinh viên  /  V7.1  /  19.12.2026

## 2. Khi nào một hộp trở thành cảnh báo?

YOLO phát hiện khói hoặc lửa trên từng frame. ByteTrack gắn định danh trong phạm vi một camera. Bộ xác minh theo thời gian kiểm tra chuỗi quan sát trước khi tạo sự kiện và lưu vào SQLite.

src/detector.py   /   src/camera_manager.py   /   src/temporal_verifier.py

## 3. Chưa đủ căn cứ tính FAR

0/5 sự kiện dương có đồng thuận. 0/13 video âm đủ điều kiện. Cần ít nhất 18.000 giây âm hợp lệ. 192 ảnh được đề xuất kiểm tra chéo từ 1.919 ảnh đã duyệt. Chưa phân công reviewer.

GATE.json (V7)   /   HUMAN_REVIEW_QUEUE.csv   /   SCIENCE_READINESS.md

## 4. So sánh detector trên cùng điều kiện

B1 dùng màu và chuyển động. B2 dùng MobileNetV3 để phân loại ảnh. Cần ít nhất bốn mô hình, ba seed và cùng giao thức. Chưa có bộ RT-DETR-R18 đã xác minh. Chưa chạy huấn luyện chính thức. RT-DETR-L được tách riêng.

TRAINING_EXECUTION_MATRIX.csv

## 5. Khóa ngưỡng trước khi mở Test

Chọn ngưỡng trên validation. So sánh trên cùng checkpoint, video và thời điểm lấy mẫu. Đích giảm FAR ít nhất 50%, giảm Event Recall tối đa 5 điểm phần trăm và trễ trung bình tối đa 10 giây. OP vẫn PROVISIONAL. Không có FAR chính thức khi mẫu số bằng 0.

Đề cương   /   scripts/replay_v7_events.py   /   GATE.json (V7)

## 6. Ba chiến lược thích nghi miền

Fine-tune toàn bộ, khóa backbone và khóa backbone kèm replay 20% D-Fire Train. Giữ cùng điểm khởi đầu M0. Cần đo riêng thay đổi trên Việt Nam và D-Fire. Pilot một seed chưa đủ xác nhận. Cần kiểm tra lineage và cấp quyền trước lần chạy mới.

SCIENCE_READINESS.md   /   TRAINING_EXECUTION_MATRIX.csv

## 7. Hộp sau NMS có thể che sai số

48 mẫu mới, batch 1. Giữ ngưỡng sai số tọa độ tối đa 0,01 px. OpenVINO FP32 đạt 0,00555 px. CUDA tắt TF32 dùng DEFAULT đạt 0,00879 px. EXHAUSTIVE vẫn vượt ngưỡng ở 0,01135 px dù 48/48 mẫu khớp sau NMS.

PARITY.json   /   DFL.json   /   PARITY_REPORT.md

## 8. Thông lượng và tỷ lệ xử lý

V7 CPU ONNX 416 đạt tối thiểu 12,139 FPS, xử lý 40,46% frame. V7 GPU FP16 640 đạt tối thiểu 23,516 FPS, xử lý 78,55% frame. Khác kích thước đầu vào và thời gian đo. Không cộng hai bộ đếm hoãn và ghi đè.

V7_COUNTERS.csv   /   CPU.json và SOAK.json (V7)

## 9. Bốn luồng trong 7200,14 giây

GPU FP16 640 đạt 92,248 FPS tổng, thấp nhất 22,876 FPS. Tỷ lệ frame được xử lý trung bình 76,88%. Nguồn H.264 tổng hợp 30 FPS. Chỉ đánh giá vận hành trong điều kiện thử.

SOAK_V71.json   /   RUNTIME_COVERAGE_REPORT.md

## 10. Bốn tệp video đạt 9,416 FPS mỗi luồng

Hai luồng có hộp trên 134 và 189 frame. Hai luồng còn lại không có hộp. Mỗi luồng chờ suy luận xong mới đọc tiếp. Cùng lúc có soak trên GPU. Kết quả thấp hơn mốc 15 FPS. Không dùng số hộp để suy ra số sự kiện hoặc FAR.

VIDEO_BENCHMARK.json   /   VIDEO_FRAMES.csv

## 11. Khi một nguồn mất tín hiệu

Ba ca tự phục hồi khi dừng hoặc treo publisher và dừng broker riêng. Các luồng khác tiếp tục. Chrome vẽ 5,50–5,75 FPS trên bốn ô thử. p95 từ nhận tin đến callback thứ hai là 37,30 ms. Compose khôi phục bốn camera ở trạng thái dừng sau restart và tạo lại container.

RTSP_RECOVERY.json   /   COMPOSE_FINAL.json

## 12. Còn thiếu gì để nghiệm thu?

Duyệt độc lập dữ liệu và PTS, giữ nguyên các quyết định hợp lệ. Bổ sung nguồn gốc mô hình, phê duyệt giao thức, khóa OP và đánh giá trên Test. Xác nhận GPS camera và thời gian tới điện thoại. Chưa có video demo được duyệt.

PARTIAL   /   Scientific Gate BLOCKED   /   FINAL_V7_1_REPORT.md
