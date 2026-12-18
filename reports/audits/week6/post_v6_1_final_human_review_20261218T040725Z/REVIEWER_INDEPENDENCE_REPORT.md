# Tính độc lập và quyền truy cập

- Cả 14 hồ sơ Reviewer 2 đã khóa đều được truy vấn theo đúng tài khoản và slot. 13 cặp có hai định danh registry khác nhau và có reference kiểm tra định danh. Chỉ xuất kết quả đối chiếu. Các attestation của hồ sơ khóa được liệt kê trong CSV.
- Registry và attestation chứng minh dữ liệu được ghi nhận dưới hai vai trò. Chưa có xác minh độc lập ai trực tiếp sử dụng tài khoản hoặc bằng chứng reviewer chưa được xem kết quả đối phương ở ngoài Studio. Chủ dự án cần xác nhận điều này theo protocol.
- `ground_truth_studio/independent_review.py:44` yêu cầu hai head SUBMITTED hiện hành, hai người khác nhau, audit lượt độc lập A/B, attestation và cùng SHA nguồn. Kiểm toán ghi nhận 0 cặp đạt hợp đồng này. Các phiên có hai tài khoản nhưng thiếu lượt A/B chỉ dùng để đối chiếu sơ bộ.
- VN_NEG_46 có bản đã khóa từ lượt cũ được giữ lại. Bản này chỉ xuất hiện trong đối chiếu lịch sử. Head hiện hành của Reviewer 2 là DRAFT Revision 0.
- Bảng đối chiếu dùng so sánh chính xác semantic, nhãn, boundary và frame. Runtime có matcher gốc 0,5 s tại `models.py:82`, nhưng kiểm toán không ghi đè mốc hoặc tự tạo đồng thuận. Với VN_NEG_45 và VN_NEG_44, chênh lệch vượt matcher gốc.
- Quyền truy cập owner về Draft có bằng chứng browser fixture của V6.1/V6.1.1. Không quét session xác thực hoặc mở UI sản xuất trong lần này. Chỉ chuyển hàng đợi blind và nguồn cho reviewer còn làm việc.
