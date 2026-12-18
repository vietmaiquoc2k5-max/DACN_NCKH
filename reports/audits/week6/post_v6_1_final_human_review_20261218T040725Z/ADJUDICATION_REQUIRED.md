# Các trường hợp cần phân xử

Các mục cần xử lý bởi người có thẩm quyền sau khi xác minh đủ điều kiện độc lập và xác lập đúng head.

- VN_NEG_42, VN_NEG_49, VN_NEG_52, VN_NEG_53: xem các interval UNCERTAIN, đối chiếu semantic và nguồn nhiễu. VN_NEG_49 cùng semantic UNCERTAIN với Reviewer 1 nhưng danh sách vùng chưa chắc chắn khác.
- VN_NEG_43, VN_NEG_44, VN_NEG_45, VN_NEG_50: có bất đồng semantic hoặc boundary. VN_NEG_45 có cùng SMOKE nhưng Reviewer 1 đánh dấu 36.000–45.960 s còn Reviewer 2 đánh dấu 35.320–49.960 s. Giữ cả hai.
- VN_NEG_47: reviewer xác nhận cụ thể có thiếu cảnh khói nào ngoài hai đoạn đã khóa hay không. Hai đoạn đã có khớp bản đối chiếu trước, PTS mới đối chiếu không đổi provenance ESTIMATED_FRAME_INDEX_OVER_FPS.
- VN_NEG_50: cả ba interval đã khóa vẫn khớp bản đối chiếu trước. Kiểm tra onset theo khung hình/PTS và yêu cầu reviewer xác nhận hiện tượng bắt đầu, đặc biệt mốc 6.960 s frame 174. Hai đoạn đầu dùng chung ranh giới 19.960 s, không tự gộp hay đổi mốc.
- VN_NEG_46: bản khóa cũ có SMOKE 164.960–166.960 s, khác review âm tính của Reviewer 1. Cần lượt B hiện hành hợp lệ hoặc quyết định chính thức về cách xử lý lượt cũ.
- VN_NEG_21: thiếu Reviewer 1, ngoài cohort chính thức. Chỉ giao lượt độc lập nếu chủ dự án phê duyệt phạm vi.
