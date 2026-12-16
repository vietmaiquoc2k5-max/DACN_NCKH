# Blocker còn lại và phần cần người dùng bàn giao

| Mức | Blocker | Việc cần bàn giao |
|---|---|---|
| P0 | Positive draft thiếu event boundary và submission | Dùng lại mốc đã xác định cho bốn AVI được pin. Bổ sung onset/offset và PTS cho năm event, hai submission độc lập và adjudication nếu vênh. Nếu đã có export ở nơi khác, cung cấp gói receipt, không thực hiện lại review. |
| P0 | Negative admissible 0/18.000 giây và trust chưa tích hợp | Làm theo Negative Quickstart. Coordinator duyệt cohort/split và cung cấp source rights, signed interval ledger cùng coverage ghép cặp. Trust root và chính sách ký cần được phê duyệt riêng. |
| P0 | OP và official experiments | Trust verifier và approved Val/Test lock chưa có. Chạy measured chỉ sau Gate và quyền người dùng. |
| P1 | CUDA strict parity | Mẫu 19 vượt sai số tọa độ 0,01 ở B1/B4. Đối chiếu kernel và reference numerics, giữ tolerance hiện tại. GPU strict replay và camera vật lý chưa đo. |
| P1 | CPU throughput | Inference chiếm khoảng 58,4 giây mỗi lượt. 11 threads nhanh hơn 8 threads nhưng chưa đạt. Giữ workload; cần thử cấu hình có căn cứ hoặc host mục tiêu. |
| P1 | TensorRT | Cần runtime phù hợp đã được phê duyệt và native validation. |
| P1 | Catalog 0/50 và 38 HOLD | Đối chiếu 14 mismatch ưu tiên trong nhóm HOLD, rồi review độc lập và adjudicate theo SOP. |
| P1 | Regression symlink | Windows hiện thiếu quyền tạo symlink. Xác nhận lại trên runner có capability trước khi đóng. |
| P2 | Tích hợp và Git | Review diff, receipt và chọn patch trước khi phê duyệt commit/push. |
