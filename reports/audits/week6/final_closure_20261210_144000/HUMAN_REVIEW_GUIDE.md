# Hướng dẫn review độc lập

Có 46/60 ca đủ tài liệu để bắt đầu review và 14 ca cần đối chiếu frame/PTS. Trạng thái review hiện tại là 0 ca được người duyệt xác minh.

1. Điều phối viên kiểm tra SHA của video và ảnh theo manifest local và ghi lại nguồn. Mở `human_review_60_remaining.csv` để lấy ID. Cung cấp riêng clip theo đúng SHA và phiếu trống cho mỗi reviewer.
2. Hai reviewer xem độc lập, xác nhận đã xem đủ ngữ cảnh và ghi nhãn, mốc thời gian, SHA và bằng chứng theo SOP. Người điều phối giữ riêng kết quả lượt trước và dự đoán mô hình để tránh ảnh hưởng đến review.
3. Với `HOLD_FRAME_MAPPING`, đối chiếu ảnh chứng cứ với frame ở PTS nguyên bản trước khi gửi ca đi nghiệm thu. Với positive `HOLD_TIMESTAMP`, lấy export annotation gốc và tài liệu ánh xạ timebase đã phê duyệt. POS_07 có một offset vượt duration, POS_08 có hai.
4. Người phân xử độc lập xử lý bất đồng, giữ liên kết với hai bản ghi gốc và chính sách ký được phê duyệt. Chưa có căn cứ ghi `VERIFIED` cho các ca chờ review.
5. Với negative, giữ loại `VN_NEG_48`. Đối chiếu bằng chứng EOF cho 11 video `UNKNOWN_EOF`. `VN_NEG_03` có 35,1 giây kỹ thuật và vẫn chờ xác nhận nội dung.

[Cụm phiếu review và adjudication đã ghim](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/469992308dae646d37ae2036fb9741ec5338d02e/runs/week6_human_review_audit_20261206_ebf22804).
