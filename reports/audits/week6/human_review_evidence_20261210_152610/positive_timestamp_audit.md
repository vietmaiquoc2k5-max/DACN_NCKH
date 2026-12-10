# Đối chiếu timestamp POS_07/POS_08

- VAL_POS_07_FIRE · offset 80.28 s, span 73.880000000 s, timebase 1/12800, overrun 6.400000000 s.
- VAL_POS_08_FIRE · offset 25.8 s, span 10.706088889 s, timebase 1/90000, overrun 15.093911111 s.
- VAL_POS_08_SMOKE · offset 25.8 s, span 10.706088889 s, timebase 1/90000, overrun 15.093911111 s.

Thời lượng luồng quan sát được tính theo (PTS cuối + duration frame cuối − PTS đầu) × timebase, tính bằng giây. Container duration được ghi riêng trong CSV. FFprobe trả stream timescale, FFmpeg ghi native ticks từ showinfo. Timeline dùng frame đã giải mã và continuity được kiểm tra. So sánh offset nguyên gốc với thời lượng xác định \`NEEDS_HUMAN_INVESTIGATION\`; ánh xạ giữa đồng hồ annotation và media còn thiếu.

Các alias được xác nhận bằng SHA-256, gồm bản upload POS_07 trùng byte khi hiện diện. Điều tra lịch sử trong `pos08_investigation/temporal_match.py` so sánh POS_08 với VN_POS_62. VN_POS_62 có SHA `b6d2ad884e5a922e38735482d519442093b30f054d5325438ce51b4801303b73` và là nguồn khác byte; chưa tìm thấy hồ sơ ánh xạ annotation có thẩm quyền sang nguồn đó.

JSONL và worksheet hiện lưu annotation sơ bộ và trạng thái reviewer. Cần bản export annotation gốc, SHA media lúc gán nhãn, frame index nếu có, lịch sử trim/retime và chuyển đổi timebase. Giá trị gốc được sao lại nguyên trạng trong CSV.
