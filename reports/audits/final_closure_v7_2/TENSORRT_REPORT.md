# TensorRT native

**Nhánh tích hợp tại máy hiện tại · BLOCKED_ENVIRONMENT.** RTX 3060 Laptop, compute capability 8.6, driver 621.24, torch CUDA 12.6 hoạt động. Không có binding tensorrt trong môi trường chạy. Kiểm tra V7.1 thiếu cả trtexec và nvinfer. Chưa build hoặc benchmark engine cục bộ. Không đổi driver. Phần backend native thuộc nhánh Tuần 6.

[Biên nhận native của Tuần 6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/fa705cf668b3f19a3c9e6c6eac4bf6a4c7787153/reports/audits/week6/v10_4_codex_handoff_20261219/raw/parity_retry/V10_4_NATIVE_TENSORRT_PARITY_AND_STREAM_SAFETY.json) ghi nguồn d4f1626b, Windows Python 3.10.11, RTX 4050 Laptop 8.9, torch 2.5.1+cu121, TensorRT 11.2.1.2, M0 f3631798…, parity_and_cuda_safety.all_pass=true. FP32 static B4 ddb347407f7ee79932b5d24d12cd79baa4f74d343e393a6e843ec1d240a19881, FP32 dynamic ef6caced3e997ac1deb0fd5c47b16441efc4517f8ce536996b5063b83682fbd3, FP16 B4 5b2456a4342af22595c38a53855a41f246aa43131194036da582861544b4132b. Chỉ xác minh nội dung receipt, chưa có byte engine tại máy này.

[Bảng đo](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/fa705cf668b3f19a3c9e6c6eac4bf6a4c7787153/reports/audits/week6/v11_2_blocker_closure/FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md) dùng 4 AVI, detector và scheduler, 3 × 60 s. Trung bình luồng chậm nhất OpenVINO CPU FP32 7,704, TRT FP32 21,873, TRT FP16 strongly typed 42,394 FPS. Không quy ra RTSP E2E hay nghiệm thu RTX 3060.

Khi tích hợp được duyệt, tạo môi trường riêng và kiểm tra availability trước khi cài. Lệnh dự kiến cho môi trường CUDA 12, chưa chạy trên máy này.

```powershell
py -3.11 -m venv ..\trt-check
..\trt-check\Scripts\python -m pip index versions tensorrt-cu12
..\trt-check\Scripts\python -m pip install tensorrt-cu12
..\trt-check\Scripts\python -c "import tensorrt as t; print(t.__version__); assert t.Builder(t.Logger())"
```

Nếu không có wheel phù hợp, cần SDK Windows tương thích và thư mục bin chứa nvinfer cùng trtexec trên PATH của phiên riêng. Build lại trên GPU đích, ghim phiên bản và SHA, kiểm tra outputs, stream stress, model-only và RTSP E2E trước triển khai.
