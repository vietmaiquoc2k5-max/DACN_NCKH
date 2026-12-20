# Skip disposition — Tuần 6

- Browser opt-in trong full suite. Ba ca Edge D-Fire đã PASS riêng ở V12.2. V12.3 thay verifier và CLI Gate, source Studio và browser test giữ nguyên. Log Edge V12.2 đi kèm gói bàn giao.
- OpenVINO opt-in trong full suite. Giữ bằng chứng benchmark native V12.1 và parity đã có. Môi trường pytest thông thường không nạp runtime OpenVINO. Không dùng mục skip làm bằng chứng parity mới.
- RTSP và kiểm thử camera thật thuộc Tuần 7. Giữ nguyên test và skip opt-in.
- Danh sách và số skip thực tế của lượt cuối nằm trong `raw/final_attempt/FULL.log`.
