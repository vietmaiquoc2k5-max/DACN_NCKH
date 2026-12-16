# TensorRT

`BLOCKED_ENVIRONMENT`. Host báo NVIDIA GeForce RTX 4050 Laptop, driver 617.42, VRAM 6.141 MiB, Python 3.10.11. Kiểm tra module không tìm thấy TensorRT trong môi trường dự án. Receipt export CPU cũng ghi TensorRT không import được. Chưa build engine hay chạy TensorRT native. [Receipt môi trường](raw/native_cpu_export.json)

Để tái lập, cần môi trường riêng đã được phê duyệt, khai báo phiên bản TensorRT/CUDA/driver và Python tương thích, sau đó bind engine vào ONNX graph đã hash và kiểm tra native device, parity rồi mới benchmark. Chưa chọn phiên bản TensorRT khi chưa có môi trường mục tiêu đã duyệt.
