# Dataset card — tập ảnh và video FireWatch

| Tập | Vai trò | Điều kiện sử dụng |
|---|---|---|
| D-Fire | Huấn luyện detector gốc, đánh giá trong miền và replay | Xác minh phiên bản/split và giấy phép theo nguồn chính thức trước phát hành. |
| CCTV Việt Nam | Gán bbox thủ công, thích nghi miền và đối chiếu | Chia theo video, kiểm SHA/nguồn trùng qua các split. Làm mờ người và biển số. |
| Video dương tính | Đánh giá event và delay | Cần GT người gán và chấm chéo trên clip đã pin, bao gồm timebase và biên clip. |
| Video âm tính | Mẫu cảnh nhiễu, mẫu số FAR | Chỉ dùng thời lượng đã giải mã, đủ điều kiện và xác nhận membership. |
| FireSmokeLabeler nhãn tự sinh | Hỗ trợ gán nhãn | Cấm dùng như GT nghiệm thu. |

Không đưa ID hoặc metadata nhạy cảm, GPS, đường dẫn camera, video gốc và ảnh nhận diện vào gói công khai. Các counts giữa inventory lịch sử, pilot materialized và cohort gate có ý nghĩa khác nhau. Biên nhận E02 là nguồn trạng thái gate. Đọc [sổ bằng chứng](EVIDENCE_REGISTRY.md) để chọn đúng cohort.

## Checklist quyền phát hành

- Xác nhận điều khoản đúng nguồn và phiên bản D-Fire, cơ sở quyền footage Việt Nam, quyền tạo bản phái sinh và quyền tái phân phối từng mục. Trạng thái hiện tại HOLD.
- Xin duyệt riêng cho ảnh dashboard, frame gắn nhãn, video, checkpoint, dữ liệu nhập cho replay và dữ liệu dẫn xuất. Media từ bên thứ ba ưu tiên dẫn link khi điều khoản chỉ cho phép truy cập nguồn.
- Kiểm che mặt, biển số, camera URI và GPS. Duy trì manifest quyền theo artifact, SHA-256, điều khoản, người duyệt, ngày và phạm vi. Đánh giá license của backend, checkpoint gốc và dependency theo bản pin trước khi đóng gói.
- Kho nội bộ giữ raw evidence theo quyền. Public bundle chỉ đưa bản đã duyệt và số liệu tổng hợp. Chưa có phê duyệt phân phối.

## V8 — fixture kiểm kỹ thuật

Phép đo RTSP dùng bốn clip mẫu H.264 sinh cục bộ ở 15/30 FPS. Kiểm parity sử dụng bốn ảnh USGS gắn nhãn giấy phép Public Domain và một ảnh âm tính tổng hợp. Hash và provenance nằm trong biên nhận V8. Các ảnh chỉ phục vụ đối chiếu backend, tách khỏi Ground Truth, membership và đánh giá khoa học. Quyền phát hành hiện vật trong dataset chính tiếp tục theo manifest xét duyệt. [Ảnh lửa USGS](https://www.usgs.gov/media/images/fire-night), [ảnh khói USGS](https://www.usgs.gov/media/images/dji-s1000-uas-flying-smoke-plume).
