# Đề xuất tích hợp chọn lọc Tuần 6

Baseline `7299b3cb385d13e2dcef2536f547f210e6da5bce`, origin/main `cdb403f8a04036c33702c6ac0b8f73de0d707e0b`, merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`, ahead 90 và behind 21. Kế thừa bảng patch equivalence ở [audit tích hợp](../comprehensive_audit_20261216/08_MAIN_INTEGRATION_GAP.md); 7299b3cb bổ sung hồ sơ kiểm toán.

| Nhóm | Quyết định chuẩn bị |
|---|---|
| Guard GT/OP/FAR và test mới | Ưu tiên review patch theo file. Kiểm tra entry point gọi trực tiếp, Test holdout, zero FAR và pending review. |
| Gate/EOF và CI | Review chọn lọc các commit 5ad20f2e, 3e32771a và c4ee801a cùng policy trust. Chạy CI trên host có quyền symlink. |
| Repository review và evaluator | Đối chiếu bản main trước khi áp dụng thay đổi. Blob tương đương chỉ cần một bản. V3 không sửa SQLite review repository. |
| CameraManager / streaming / cảnh báo | Giữ phần Tuần 7–8 ở main. Kiểm tra detector parity, tracker isolation, RTSP reconnect, worker cleanup, Telegram delivery, SQLite, API và Dashboard trên integration candidate. |
| Artifact nghiên cứu và phiên bản legacy | Bàn giao hồ sơ nhẹ có SHA. Giữ snapshot lịch sử tại commit nguồn. Không mang theo bundle, video, checkpoint, model binary hoặc tái bật writer lịch sử. |

Integration candidate chưa được tạo hoặc chạy regression. Cần review thủ công và phê duyệt riêng trước khi tích hợp.
