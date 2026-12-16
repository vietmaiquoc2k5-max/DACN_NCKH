# ORT CUDA parity

Đã chạy lại trên RTX 4050 Laptop, ORT 1.20.2, M0 và hai ONNX graph B1/B4 khớp SHA trong receipt V6. Tensor fixture 48 mẫu cũng khớp SHA. CUDA session dùng cấu hình tắt CPU EP fallback. Profile của các node đã chạy chỉ có CUDA. [Raw parity, effective provider options, ảnh hưởng bbox/class/confidence sau NMS](raw/native_cuda_verified.json)

| Batch / chế độ | Mẫu khớp sau NMS | Max diff tọa độ | Max diff score | Kết quả theo tolerance hiện có |
|---|---:|---:|---:|---|
| B1 default TF32 | 47/48 | 1,9746704 | 0,00297035 | FAIL |
| B4 default TF32 | 47/48 | 2,0969543 | 0,00162256 | FAIL |
| B1 strict no-TF32 | 48/48 | 0,010009765625 | 0,000007868 | FAIL |
| B4 strict no-TF32 | 48/48 | 0,010009765625 | 0,000007868 | FAIL |

Ngưỡng đã dùng là max diff tọa độ ≤0,01 và score ≤0,001, đồng thời khớp đầy đủ sau NMS. Mẫu index 19 (zero-based) là mẫu duy nhất vượt ngưỡng trong strict. Lượt đầu dừng do graph có nhiều output. Harness hiện chọn detection head FP32 theo shape và kết thúc profile trong finally để đóng handle Windows. Lượt retry exit 1 vì strict parity vượt ngưỡng. Chưa xác định nguyên nhân số học của phần sai lệch strict.
