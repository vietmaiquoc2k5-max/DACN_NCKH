# Điều kiện còn chặn phát hành

1. **CRITICAL:** Private key MediaMTX từng xuất hiện trong lịch sử công khai. Quản trị viên cần thay khóa và chứng thư, thu hồi khi áp dụng, xác nhận không tái sử dụng. [Bằng chứng đã che](validation/PUBLICATION_SECURITY_REPORT.md).
2. Video, DB, log công khai cần kiểm quyền/PII. Model và dữ liệu chưa có duyệt tái phân phối.
3. Chưa có live RTSP, soak, đo GPU hoặc CPU export và receipt ảnh điện thoại.
4. Gate BLOCKED, Phase 3 bị chặn, OP PROVISIONAL. FAR chính thức undefined. MT1 BLOCKED/PARTIAL, MT2 PARTIAL, MT3 BLOCKED, MT4 pilot không đạt, MT5 PARTIAL.
5. Demo PENDING_RECORDING. Affiliation và chữ ký GVHD chờ xác nhận.

## V5

Rotation pending, tình trạng dùng khóa cũ chưa xác minh. 0/6 tệp có kho hạn chế được duyệt và restore receipt. Xem [báo cáo sự cố](validation/SECURITY_INCIDENT_CLOSURE_REPORT.md) và [quyết định công bố](validation/PUBLICATION_DECISION_MATRIX.csv). CI và pytest không thay thế các quyết định này.

## V6

Staging TLS và local restore 6/6 đã có bằng chứng. Quản trị viên vẫn phải xác nhận thu hồi/thay khóa và client trust ngoài staging. Chủ dữ liệu chưa duyệt công bố hoặc untrack. GPU theo luồng dưới mục tiêu trong phép đo RTSP mô phỏng. Soak chưa kết thúc tại snapshot, phone receipt chưa được phép. Xem [receipt V6](validation/V6_STAGING_EXECUTION_RECEIPT.json).
