# Điều kiện còn chặn phát hành

## Điều kiện bàn giao hiện tại

Có benchmark bốn luồng RTSP qua MediaMTX, CPU ONNX, GPU FP16 và soak 7.200,384 giây trên runtime closure lịch sử. Dùng [receipt closure](validation/CLOSURE_INTEGRATION_RECEIPT.json) cho các phép đo đó. Các mục V5/V6 bên dưới ghi tình trạng tại thời điểm tương ứng.

- **Bàn giao nội bộ:** Ghép bản source đã duyệt (`week8/final-release-candidate` từ `main@a829ced6`, tích hợp `aff9439b`, `3aacd2ed`, `b6b34856`) với báo cáo, IEEE, slide, kịch bản demo và các receipt được liệt kê. Docker staging ONNX đã đạt `PASS_STAGING_SYNTHETIC_RTSP` (`b6b34856`, [DOCKER_ONNX_STAGING_RECEIPT.json](validation/DOCKER_ONNX_STAGING_RECEIPT.json)) và benchmark 4 RTSP CPU cap 12 FPS đạt `9.727–10.044 FPS` chậm nhất ([DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json](validation/DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json)). Máy nhận ngoài vẫn cần xác minh chéo binary ONNX qua kênh nội bộ đã duyệt.
- **Phát hành công khai — BLOCKED:** Cần quyết định về quyền footage, dataset, checkpoint, attribution, dữ liệu nhạy cảm và lịch sử Git có khóa MediaMTX cũ. Rotation staging đã có biên nhận. Máy thành viên khác vẫn chờ xác nhận.
- **Khoa học — BLOCKED:** `phase_3_eligible=false`, OP `PROVISIONAL`, FAR chính thức chưa xác định.
- **Nghiệm thu:** Video 3–5 phút chờ quay hoặc thu hồi bản hợp lệ. Chữ ký GVHD chờ xác nhận.
- **Telegram — DEFERRED_BY_USER:** Loại bộ hồ sơ Telegram ra khỏi gói bàn giao hiện tại. Trạng thái tiêu chí ảnh tới điện thoại ≤5 giây chưa được nghiệm thu.

## Ghi nhận lịch sử trước closure

1. **CRITICAL:** Private key MediaMTX từng xuất hiện trong lịch sử công khai. Quản trị viên cần thay khóa và chứng thư, thu hồi khi áp dụng, xác nhận không tái sử dụng. [Bằng chứng đã che](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/PUBLICATION_SECURITY_REPORT.md).
2. Video, DB, log công khai cần kiểm quyền/PII. Model và dữ liệu chưa có duyệt tái phân phối.
3. Chưa có live RTSP, soak, đo GPU hoặc CPU export và receipt ảnh điện thoại.
4. Gate BLOCKED, Phase 3 bị chặn, OP PROVISIONAL. FAR chính thức undefined. MT1 BLOCKED/PARTIAL, MT2 PARTIAL, MT3 BLOCKED, MT4 pilot không đạt, MT5 PARTIAL.
5. Demo PENDING_RECORDING. Affiliation và chữ ký GVHD chờ xác nhận.

## V5

Rotation pending, tình trạng dùng khóa cũ chưa xác minh. 0/6 tệp có kho hạn chế được duyệt và restore receipt. Xem [báo cáo sự cố](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/SECURITY_INCIDENT_CLOSURE_REPORT.md) và [quyết định công bố](validation/PUBLICATION_DECISION_MATRIX.csv). CI và pytest không thay thế các quyết định này.

## V6

Staging TLS và local restore 6/6 đã có bằng chứng. Quản trị viên vẫn phải xác nhận thu hồi/thay khóa và client trust ngoài staging. Chủ dữ liệu chưa duyệt công bố hoặc untrack. GPU theo luồng dưới mục tiêu trong phép đo RTSP mô phỏng. Soak chưa kết thúc tại snapshot, phone receipt chưa được phép. Xem [receipt V6](validation/V6_STAGING_EXECUTION_RECEIPT.json).

## Final Integration Closure (`521d01fd`)

1. **MediaMTX:** `PRODUCTION_NOT_APPLICABLE` (`USER_CONFIRMED`), `local_unused_key_cleanup = COMPLETED` (6 file `auto.key`/`auto.crt` không dùng đã xóa an toàn theo [MEDIAMTX_LOCAL_KEY_CLEANUP_RECEIPT.json](validation/MEDIAMTX_LOCAL_KEY_CLEANUP_RECEIPT.json)), máy local `NOT_FOUND_LOCALLY`; còn chờ thành viên khác kiểm tra máy cá nhân (`external_member_devices = NOT_VERIFIED`) và quyết định `history_remediation = PENDING_DECISION`.
2. **ONNX nội bộ:** Đã tạo gói ZIP phân phối nội bộ (`D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1.zip`, SHA-256 `ccfd2c3f19d9c1ff70554406578dda09785904ac51e231500594f2ece664fa25`, `drive_uploaded = false`, `cross_machine_verified = false`, không commit Git).
3. **Môi trường & Nghiệm thu:** `Docker = PASS_STAGING_SYNTHETIC_RTSP` (`b6b34856`, benchmark 4-RTSP ONNX CPU `9.727–10.044 FPS` slowest), `Demo = PENDING_RECORDING`, `Telegram = DEFERRED_BY_USER`, `Gate = BLOCKED`, `phase_3_eligible = false`, `OP = PROVISIONAL`, `MT5 = PARTIAL`, và chữ ký GVHD đang chờ.
