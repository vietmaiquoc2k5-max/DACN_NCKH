# Việc nhóm cần chốt trước bàn giao FireWatch

Trạng thái tại thời điểm chuẩn bị gói nội bộ. Base source là `week8/final-integration-closure@f07ce6838dfe420ce11df3a881add24dbf56e491`. SHA phát hành sẽ điền sau khi commit được duyệt.

| Người phụ trách đề xuất | Việc cần xác nhận | Biên nhận tối thiểu |
|---|---|---|
| Lê Minh Thiên và Mai Quốc Việt | Chốt tên trường, khoa, đơn vị tác giả và thông tin bìa. Quay hoặc thu hồi video demo đã quay. | [Kịch bản](../DEMO_VIDEO_PLAN.md), file 180–300 giây, SHA-256 và xác nhận quyền dùng hình ảnh. |
| Người quản lý máy nhận | Nhận binary ONNX chuẩn qua kênh nội bộ, chạy `--verify-only` và kiểm Docker trên host có Engine. | Hash, `CPUExecutionProvider`, API health, backend thực tế và trạng thái dashboard. Xem [lệnh chạy](../../../README.md#kiểm-checkpoint-và-chạy-docker-staging). |
| Nhóm và chủ dữ liệu | Duyệt quyền chia sẻ video, dataset, GT, checkpoint và attribution theo từng hiện vật. | Quyết định phạm vi nội bộ/công khai rõ ràng trong [hồ sơ quyết định](PUBLICATION_DECISION_MATRIX.csv). |
| Thành viên từng chạy MediaMTX | Xác nhận máy khác đã ngừng dùng khóa/cert cũ. Nhóm quyết định xử lý lịch sử Git trước khi công bố. | [Biên nhận thay khóa staging](MEDIAMTX_KEY_RETIREMENT_RECEIPT.json) đã có, bổ sung xác nhận ngoài máy hiện tại theo [checklist](MEDIAMTX_HUMAN_CONFIRMATION.md). |
| GVHD | Duyệt báo cáo, giấy tờ và phạm vi kết luận ở SHA bàn giao. | [Phiếu nghiệm thu](../SUPERVISOR_ACCEPTANCE.md) có ngày và quyết định thực tế. |

Telegram `DEFERRED_BY_USER`. Scientific Gate `BLOCKED`. Nếu tiếp tục nghiệm thu khoa học sau bàn giao nội bộ, hai thành viên duyệt GT/cohort và chốt eligibility theo quy trình gốc trước Phase 3.
