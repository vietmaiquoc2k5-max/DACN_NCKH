# Native backends

Đã xác minh byte của checkpoint M0 và ba artifact ONNX/XML/BIN với receipt export V3 commit `8f43d7cd001491039668b2ff0a9d93d1f73f852b`. M0 là YOLOv8n, class `0=smoke`, `1=fire`. Graph FP32 opset 17 nhận `1×3×640×640` từ letterbox BGR→RGB, NCHW, chia 255. Tensor detection là `1×6×8400`; OpenVINO IR còn có output phụ và probe chọn đúng cổng detection theo shape. Cấu hình NMS là confidence 0,35 và IoU 0,70.

| Backend thực thi | Kết quả fixture FP32 | Sai số tọa độ cực đại |
| --- | --- | ---: |
| ONNX Runtime 1.20.1, `CPUExecutionProvider` | PASS, 6/6 | 0,0014953613 |
| OpenVINO 2024.6, thiết bị `CPU` | PASS, 6/6 | 0,0018920898 |

Fixture mới có 0 detection sau NMS ở cả reference và backend, nên kiểm tra mới chủ yếu chứng minh cấu trúc và parity tensor. Đối chiếu detection không rỗng chỉ có trong receipt V3 lịch sử. Không bật fallback. Log giữ cả hai lần probe ban đầu thất bại do đọc nhầm trường tên BIN và giả định OpenVINO chỉ có một output.

**TensorRT `BLOCKED_ENVIRONMENT`.** `nvidia-smi` nhận RTX 4050 Laptop GPU, driver 617.42, 6.141 MiB. PyTorch 2.5.1+cu121 nhìn thấy CUDA; Python 3.10.11 và ONNX Runtime hiện có chỉ công bố CPU/Azure provider. Không tìm thấy module TensorRT hoặc `trtexec`. Strict CUDA lịch sử vẫn có max tọa độ `0.010009765625` vượt bound `0.01`; không đổi tolerance. Khi có runtime được phê duyệt, kiểm tra `python -c "import tensorrt as trt; print(trt.__version__)"`, `trtexec --help`, phiên bản driver và CUDA. Sau đó build engine FP16 từ đúng ONNX có hash, khóa shape rồi chạy flat/NMS parity trên fixture kỹ thuật độc lập trước benchmark. Lưu phiên bản, profile, engine hash, dtype, device/provider, output và exit code.
