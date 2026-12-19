# Bàn giao backend cho Tuần 7

Source kỹ thuật được kiểm chứng ở `c144fe52e77b1a5a15c632a528cab17dcc218738` trên `week6/technical-closure-20261208`. Hai tệp mã và regression thay đổi trong commit V10.4 là `src/detector_backends.py` và `tests/test_week6_detector_backends.py`. Phạm vi V10.5 bổ sung bằng chứng và hướng dẫn bàn giao. Việc tích hợp vào CameraManager hoặc `main` cần phê duyệt riêng.

## Interface và cấu hình đã dùng

- `BatchInferenceBackend.infer_batch` nhận các frame BGR theo thứ tự lô và trả detection theo từng slot. `MicroBatchBackendScheduler.submit_async(BatchRequest)` trả `BatchFuture`. Dùng `camera_id` và generation tương ứng khi kết nối lại. Tăng generation khi reconnect, kiểm tra trạng thái kết quả trước khi cập nhật tracker, và gọi `shutdown()` để đóng worker cùng backend đúng vòng đời.
- Với mỗi camera, giữ riêng state của tracker, verifier và thứ tự frame. Chỉ cập nhật state từ `BackendStatus.OK` thuộc generation hiện hành. Công bố số timeout, cancellation và drop cùng throughput. Một camera bị ngắt không được đưa kết quả vào state camera khác.
- Profile đo chuẩn dùng input 640, batch tối đa 4, bốn nguồn AVI cố định trong `BENCH_VIDEOS_REL`, OpenCV/FFmpeg đọc tuần tự và quay lại đầu khi hết nguồn. Cả ba backend dùng queue 32, `drop_oldest_per_camera`, preprocessing bên gọi và `fast_letterbox=True`, confidence 0,35, IoU 0,70, timeout 5 giây.
- OpenVINO CPU FP32 dùng 12 inference threads, 4 streams, 4 scheduler workers, đợi lô tối đa 25 ms và tối đa 5 yêu cầu đang chờ theo camera. Hai TensorRT GPU dùng engine B4 tĩnh, một worker, đợi 3 ms và tối đa 2 yêu cầu đang chờ theo camera. Dynamic FP32 B1–4 có bằng chứng parity riêng, ngoài profile benchmark tĩnh.

## Runtime và binding

Native parity V10.4 dùng Windows, Python 3.10.11, PyTorch `2.5.1+cu121`, TensorRT `11.2.1.2`, OpenVINO `2024.6.0` và GeForce RTX 4050 Laptop GPU, compute capability `8.9`. Khóa checkpoint SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`. Các SHA-256 của ONNX, OpenVINO XML/BIN và ba engine lấy từ `BACKEND_BINDINGS.json`, được đối chiếu với native parity trên source V10.4.

TensorRT triển khai chính thức phải truyền `expected_checkpoint_sha256` với `require_checkpoint_binding=True`. Đối chiếu metadata, engine SHA, thiết bị, runtime/compute capability và profile trước khi phục vụ request. Khi đổi checkpoint, engine, thiết bị hoặc phiên bản runtime, đánh giá tương thích và thu lại parity cho đường chạy bị ảnh hưởng. OpenVINO cần kiểm tra XML/BIN cùng checkpoint theo provenance trước khi nạp. Không có binary/model trong gói kiểm toán.

## Nghiệm thu theo thứ tự

1. Chọn lọc source đã được owner duyệt và chạy `tests/test_week6_detector_backends.py`, `tests/test_week7_camera.py`, `tests/test_week7_api.py` cùng `tests/test_inference_admission.py`, `tests/test_detector_accounting.py` trên source sau tích hợp. Giữ ca reconnect, bỏ request giữa lô, overload, timeout, shutdown và camera chạy đồng thời trong phạm vi regression.
2. Chạy native parity nếu thay inference path, runtime, artifact hoặc profile. Ở đúng source benchmark V10.4, giữ protocol dưới đây và thu một gói bằng chứng mới sau khi reviewer xác nhận máy rảnh.
3. Chạy `tests/test_week7_integration.py` với bốn RTSP được cấp phép, cùng DB thử nghiệm, model path và biến runtime riêng. Chạy `tests/test_week7_performance.py` trên host triển khai cho 1, 4 và 9 camera. Báo cáo FPS/latency/drop trên hệ thống thật, cùng reconnect, tracker/verifier state và tách dữ liệu lưu trữ. Kết quả backend AVI chưa nghiệm thu RTSP hoặc hiệu năng hệ thống.

## Benchmark snapshot cuối đang hoãn

Người dùng xác nhận vẫn đang kiểm định Ground Truth Studio. Trạng thái V10.5 là `NOT_RUN_ACTIVE_REVIEW_SESSION` cho cả ba backend. `BENCHMARK_SUMMARY.csv` và `BENCHMARK_STATUS.json` phân biệt trạng thái này với số đo lịch sử tại `d4f1626b12104dd942b473c6f33fcdcede7054f4`.

Khi có khoảng chạy được xác nhận, ghi tình trạng cấp nguồn, power plan, tải nền, xung CPU/GPU và nhiệt độ bằng telemetry sẵn có, kèm trường không đo được. Kiểm tra hash checkpoint, engine và danh tính bốn video. Tái sử dụng `_benchmark_4stream_scheduler` trong `scripts/week6/verify_and_benchmark_v10_4_backends.py` với cấu hình cố định phía trên, 25 batch warm-up, ba lượt 60 giây, tuần tự từng backend và cùng protocol. Tách OpenVINO CPU vào tiến trình riêng. Tránh entry point `main()` khi mục đích chỉ là benchmark vì nó chạy lại parity trước. Không giảm tải bằng cách bỏ frame chủ động. Lưu số frame hoàn thành, FPS theo luồng/tổng/chậm nhất, latency p50/p95, high-water mark, drop, lỗi, tải, RAM/VRAM, source SHA và checkpoint SHA-256. Mục tiêu là 5 FPS cho mọi luồng CPU và 15 FPS cho mọi luồng GPU. Nếu CPU hụt, profile giới hạn các pha decode, letterbox, wait, infer và NMS trước khi quyết định sửa. Mọi thay đổi source cần targeted regression, parity và benchmark lại trên phần bị ảnh hưởng.
