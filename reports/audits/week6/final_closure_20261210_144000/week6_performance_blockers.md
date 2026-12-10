# Export và hiệu năng

Các receipt CPU/ORT CUDA V5/V6 dùng cùng checkpoint SHA `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` và input tensor SHA `7a83a3ab97eb22f1a94bad07eb636e64ba7aef980399ee677a0015b10898abb7`. Parity đã xác minh 48/48 frame và 42/42 detection trên ba backend đã chạy, với NMS và class mapping cố định. ONNX input `[1, 3, 640, 640]`, output `[1, 6, 8400]`. ORT CUDA ghi 8352 sự kiện node CUDA với CPU fallback tắt. Ngưỡng số học và IoU lấy từ receipt cũ. Lượt hiện tại xác minh artifact và không chạy lại cùng bài parity.

- OpenVINO GPU `BLOCKED_ENVIRONMENT`. OpenVINO 2024.6.0 chỉ liệt kê CPU trong môi trường đo.
- TensorRT `BLOCKED_ENVIRONMENT`. ORT 1.20.2 liệt kê EP nhưng thiếu native TensorRT libraries khi khởi tạo. Receipt exit 3. CPU fallback bị từ chối. SHA log `61fb9281d322889da17a0f1728f80d1e360c4e1071d53f322ad1a5477dacbf7d`.

Preflight runtime hiện tại:

```
Windows-10-10.0.26300-SP0 3.10.11 5.0.0 2.5.1+cu121 12.1 90100
Default ORT 1.20.1 ['AzureExecutionProvider', 'CPUExecutionProvider']
OpenVINO 2024.6.0-17404-4c0f47d2335-releases/2024/6 ['CPU']
TensorRT Python module False trtexec False
NVIDIA GeForce RTX 4050 Laptop GPU, 617.42
```

## Benchmark

Các dòng CSV phân biệt model-only, stage pipeline local và ứng dụng local end-to-end. Model-only đo suy luận một luồng. Stage pipeline gồm đọc file, preprocessing, model, NMS và gộp tracker/temporal. Application dùng worker thật và SQLite tách biệt, với notification delivery tắt. Bốn luồng dùng batch 1, hai repeat, warmup 8 mỗi luồng và mục tiêu đo 6 giây mỗi repeat. Receipt phần cứng ghi Python 3.10.11, Torch 2.5.1+cu121, CUDA 12.1 và RTX 4050 Laptop.

Luồng chậm nhất trong hai repeat của ứng dụng đạt 5.65 FPS GPU và 1.50 FPS CPU, dưới mục tiêu 15 và 5. FIFO admission và detector dùng chung là điểm nghẽn quan sát được. Bảng giữ số frame thu nhận, xử lý và chênh lệch, cùng queue, p50/p95 và tài nguyên. Số liệu không có trong receipt được để trống. Kết quả và thời gian đo gắn với nguồn file và cấu hình của V6.

Cần phê duyệt nguồn RTSP vật lý và đo lại đủ bốn luồng sau khi có thiết kế giảm nghẽn và kiểm thử bảo toàn accounting. TensorRT cần thư viện runtime/plugin tương thích. OpenVINO GPU cần runtime và thiết bị hỗ trợ. Những mục này còn chặn nghiệm thu MT5.

| Artifact kiểm tra | Đối chiếu SHA |
| --- | --- |
| m0_checkpoint | MATCH |
| onnx | MATCH |
| openvino_xml | MATCH |
| openvino_bin | MATCH |
| v5_raw_parity_tensors | MATCH |
| ort_cuda_node_profile | MATCH |
| ort_cuda_raw_outputs | MATCH |
| tensorrt_init_log | MATCH |
| FireSmokeLabeler/videos/posVideo1.868.avi | MATCH |
| FireSmokeLabeler/videos/posVideo2.871.avi | MATCH |
| FireSmokeLabeler/videos/posVideo3.872.avi | MATCH |
| FireSmokeLabeler/videos/posVideo4.873.avi | MATCH |
| staged_profile_raw | MATCH |
| app_cpu_raw | MATCH |
| app_cuda:0_raw | MATCH |
