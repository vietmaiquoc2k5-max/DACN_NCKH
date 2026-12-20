# ONNX CUDA · chưa phê duyệt production

Đã đối chiếu [batch 1](../final_closure_v7_1/PARITY_REPORT.md) và chạy [batch 4](PARITY_B4.json) trên RTX 3060 Laptop, driver 621.24, ORT 1.20.2, torch 2.7.1+cu126. [Runner](batch4.py) dùng lại bộ so sánh V7.1. M0 và hash tensor 48 frame trùng V7.1. Đầu vào FP32 letterbox 640, pad 114, BGR sang RGB, NCHW /255. Đầu ra 6 × 8.400 mỗi frame, xywh, smoke 0 và fire 1. NMS theo lớp conf 0,35, IoU 0,70, tối đa 25. Giữ nguyên tiêu chuẩn ghép IoU ≥0,99 và giới hạn trên mọi anchor ≤0,01 px, ≤0,001 điểm.

|TF32|cuDNN|B1 max px|B4 max px|B4 max score Δ|B4 IoU thấp nhất|Kết luận B1 / B4|
|---|---|---:|---:|---:|---:|---|
|Bật|EXHAUSTIVE|8,256958|3,126404|0,00255534|0,998343|FAIL / FAIL|
|Tắt|EXHAUSTIVE|0,011353|0,009583|0,00000316|0,999996|FAIL / PASS|
|Tắt|HEURISTIC|0,011353|0,009583|0,00000316|0,999996|FAIL / PASS|
|Tắt|DEFAULT|0,008789|0,008606|0,00000519|0,999996|PASS / PASS|

Cả bốn lượt B4 khớp 48/48 frame và 43/43 detection sau NMS. Sai số trước NMS phụ thuộc thuật toán tích chập và độ chính xác. [Phân tích DFL](../final_closure_v7_1/DFL.json) định vị sai số B1. PyTorch FP16 B1 chẩn đoán chỉ khớp 44/48, chưa có cơ sở dùng FP16 làm chuẩn FP32. Cả bốn profile B4 chỉ có CUDAExecutionProvider, đã tắt fallback CPU. ORT cảnh báo Conv chạy fallback nội bộ CUDA ở DEFAULT. Không áp dụng cấu hình này cho service, chưa có benchmark service với tùy chọn đó. Cảnh báo OpenVINO telemetry không ghi được thư mục hồ sơ người dùng không ảnh hưởng kiểm tra CUDA.

Đồ thị B4 mới có SHA-256 3df732bc2036a55ae5ca84a62f45743b4543a98f9e3dbcc8313da75446ac8d31. Không đồng nhất graph, checkpoint hoặc phần cứng giữa các nhánh nếu chưa đối chiếu. Bộ chẩn đoán kỹ thuật này không thay hai AVI còn thiếu của lần đo V3.
