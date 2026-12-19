# Công việc cần chủ dự án và reviewer

1. Nhóm 95 đã đạt 95/95 CONFIRM ở snapshot gần nhất. Chủ dự án quyết định có mở nhóm 149 hay chưa. Khi được phê duyệt, dùng preview biên đỏ để tập trung xem phần vượt biên. 27 Test giữ khóa theo chính sách Final Closure.
2. Chốt quyền sử dụng và nguồn canonical của POS_07/08/17/18. Giữ năm bản khóa có sẵn và làm rõ amendment POS_08 FIRE/SMOKE trên đúng AVI. Chỉ phân bổ lượt độc lập thực sự còn thiếu sau khi xác định canonical. Dùng hàng đợi mù cho Reviewer A/B.
3. Yêu cầu nguồn gốc đúng bytes hoặc nộp nguồn thay thế có quyền sử dụng cho VN_NEG_44/45/47/48/49. Hoàn tất bằng chứng độc lập, xử lý head DRAFT của VN_NEG_46 theo tài khoản có thẩm quyền. Người điều phối dùng `ADJUDICATION_ROUTING.csv`; reviewer mù chỉ nhận `BLIND_VIDEO_ROUTING.csv` sau phê duyệt.
4. Xác nhận địa điểm và quyền thu/tiếp nhận video âm tính held-out, tránh cả Train/Test và trùng nguồn. Phê duyệt mục tiêu 390 phút thô, chỉ tính exposure đã giải mã, dedup, duyệt A/B và ký theo protocol. Cấp trust root qua quy trình sản xuất đã được duyệt.
5. Phê duyệt manifest D-Fire sạch, chính sách Test, replay lineage và quyền huấn luyện riêng. Chỉ sau khi Gate nghiệm thu, phê duyệt ablation Validation và khóa OP.
6. Giao 22 ca M0 đã sẵn ngữ cảnh cho các reviewer độc lập, ưu tiên xác minh source/PTS cho 38 ca HOLD trước khi gán verdict. Bố trí môi trường TensorRT được hỗ trợ và 4 camera RTSP để kiểm nghiệm triển khai. Không dùng chứng cứ Test để tuning.
