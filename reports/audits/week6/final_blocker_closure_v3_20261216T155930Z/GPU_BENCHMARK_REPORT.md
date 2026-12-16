# GPU benchmark

`NOT_RUN` trong lượt V3. Điều kiện để chạy replay strict là B1 và B4 vượt qua parity với tolerance hiện hành. Cả hai khớp 48/48 frame sau NMS nhưng max diff tọa độ 0,010009765625 vượt 0,01. [Receipt](raw/native_cuda_verified.json)

Kết quả V6 trước đó khoảng 20,795–25,483 FPS ở luồng chậm nhất của AVI replay ngắn. Kết quả đó thuộc cấu hình lịch sử. FPS strict của V3 và FPS camera vật lý chưa đo.
