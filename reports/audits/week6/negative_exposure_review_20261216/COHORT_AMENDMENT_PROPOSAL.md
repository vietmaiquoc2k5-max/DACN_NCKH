# Đề xuất bổ sung cohort âm tính · Chờ phê duyệt

61 ứng viên trong Studio có **24.560,436 giây (6:49:20)** từ các bản ghi Recovery V1 có NORMAL_EOF, FFprobe/FFmpeg exit 0, có frame và mốc PTS, và đã khớp SHA-256 với video local. Đây là đối chiếu bằng chứng full-decode theo byte, chưa phải lượt decode độc lập mới. 13 ứng viên dài nhất có **18.270,377 giây (5:04:30)**. 48 nguồn còn lại dự phòng khi có hazard, uncertainty hoặc thiếu quyền.

| Nhóm trong CSV | Xử lý |
|---|---|
| `EXISTING_COHORT_REVIEW` | Ứng viên đã thuộc cohort trong receipt snapshot và qua đối chiếu bằng chứng kỹ thuật. |
| `AMENDMENT_REVIEW_ONLY` | Có trong Studio để review. Điều phối viên cần phê duyệt phiên bản cohort trước khi tính exposure. `FIRST_5H` và `RESERVE` chỉ là thứ tự làm việc. |
| `TEST_SOURCE_HOLD` | Giữ 16 video từ đường dẫn Test ngoài đề xuất mở rộng. |
| `OUTSIDE_STUDIO_CATALOG` | 25 nguồn mới chưa có đăng ký trong Studio. Giữ riêng để xét sau khi phê duyệt nguồn, split và catalog. |
| `HOLD` | Chưa đạt đối chiếu kỹ thuật. Hai nguồn âm có DECODE_ERROR gồm VN_NEG_10 và VN_NEG_48. |

Nguồn đã chọn có nhãn cảnh lịch sử chung. Dùng các trường ánh sáng và tình huống gây nhiễu do reviewer điền trong cùng lượt xem để kiểm tra độ đa dạng trước khi duyệt. Khi thiếu một nhóm đã được xác minh, bù bằng video dài nhất thuộc nhóm đó trong reserve. Không tính lặp SHA, source overlap hoặc interval chồng nhau.

Phê duyệt cohort/split, quyền dùng nguồn và review độc lập trước khi ký interval ledger. Ledger cần bind source SHA, PTS và timebase với coverage ghép cặp thực sự. Receipt Recovery V1 đang ghi 0 giây admissible và còn thiếu 18.000 giây.
