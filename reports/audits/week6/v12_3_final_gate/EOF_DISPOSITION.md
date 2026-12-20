# Technical hold của nguồn âm tính

Kế thừa các pass giải mã nguồn gốc đã pin trong `baseline/v11_2_blocker_closure/raw/NEGATIVE_EOF_RESULTS.json`. Các phiên review và source hash được giữ nguyên.

| Video | Chẩn đoán thực tế | Điều kiện để xét lại |
| --- | --- | --- |
| VN_NEG_44, VN_NEG_45, VN_NEG_49 | Counts, timeline và FFmpeg đều exit 0, có cảnh báo H.264 Late SEI. Số frame tương ứng 8.050, 4.695, 1.324. | Kiểm với decoder được phê duyệt có khả năng xác nhận SEI/timeline hoặc nhận lại nguồn gốc sạch. Cần receipt strict trước khi tính exposure. |
| VN_NEG_47 | Counts và timeline timeout. FFmpeg exit 0 nhưng vẫn có Late SEI; OpenCV đọc 98.603 frame. | Receipt phải chứng minh đủ count, timeline và decode trên cùng SHA. Tăng timeout đơn thuần chưa giải quyết được Late SEI. |
| VN_NEG_48 | 2.533 frame được đọc trong probes, stderr có lỗi NAL và full decode trả nonzero. | Yêu cầu bản gốc sạch từ nguồn. Bản mới cần SHA và PTS riêng trước khi xem xét liên kết annotation cũ. |

Các trường hợp này đang đóng góp 0 giây. Không dùng số frame OpenCV hoặc exit 0 riêng lẻ làm căn cứ xác nhận EOF.
