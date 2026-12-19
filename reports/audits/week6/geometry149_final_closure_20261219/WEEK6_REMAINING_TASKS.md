# Phần việc còn lại của Tuần 6

| Phần việc | Trạng thái | Điều kiện để tiếp tục |
| --- | --- | --- |
| Review Geometry149 và Rounding95 | `PASS` trong phạm vi đối soát và xuất nhãn Geometry | Có thể dùng receipt và lớp nhãn Train mới khi chuẩn bị manifest tích hợp |
| Chính sách PA1 cho Test27 | `PASS` ở mức quyết định của chủ dự án | Giữ nguồn Test gốc, công bố hạn chế bbox theo phiếu PA1 |
| Materialize và preflight `dfire_clean_v1` | `BLOCKED` | Phê duyệt manifest phiên bản mới, split/lineage, biên nhận materialize cụ thể và dataset loader preflight |
| Training, checkpoint so sánh MT2 và MT4 | `BLOCKED` | Training permit, binding lineage và execution receipts. Hạn chế của B2 và các seed chưa đủ bằng chứng giữ theo hồ sơ trước |
| GT video và FAR exposure | `BLOCKED` | Canonical mapping, độc lập/phân xử, chữ ký và đủ 18.000 giây âm tính đủ điều kiện |
| Operating Point trên Validation và cấu hình lock | `NOT_RUN` | Gate và permit hợp lệ, chọn trên Validation và khóa trước khi đánh giá Test |
| Ablation image size, confidence, k/N, ngày/đêm | `NOT_RUN` | Các điều kiện trong `scientific_technical_closure/ABLATION_PROTOCOL.md` và guard thực thi đã duyệt |
| FAR, Event Recall, Event F1, Delay, bảng cấu hình và biểu đồ FAR–Delay | `NOT_RUN` | Raw event detections, PTS và exposure hợp lệ. FAR hiện không xác định do chưa có giây exposure đủ điều kiện |
| Tối thiểu 50 lỗi FP/FN được nghiệm thu | `BLOCKED` | Xác nhận ledger PTS, hoàn thành review độc lập và phân xử. Receipt chuẩn công nhận ca ở scope scientific mới được tính |
| Benchmark và regression kỹ thuật | Xem `WEEK6_FINAL_ACCEPTANCE_REPORT.md` | Dùng đúng source/hardware của từng receipt, tách số đo AVI khỏi nghiệm thu RTSP/hệ thống |

Thứ tự quyết định của người dùng và các hồ sơ liên quan nằm trong `HUMAN_ACTION_REQUIRED.md`.
