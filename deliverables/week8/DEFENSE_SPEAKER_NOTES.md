# Ghi chú thuyết trình FireWatch

| Slide | Ý chính trình bày | Bằng chứng |
|---|---|---|
| 1 | Giới thiệu bài toán và lý do cần hỗ trợ người trực. Nêu PARTIAL từ đầu. | E01 |
| 2 | Đi theo đường từ video đến sự kiện. Giải thích xác nhận đủ chuỗi và tại sao một box chưa thành cảnh báo. | E07 |
| 3 | Trình bày chia theo video, chấm chéo cùng timebase và mẫu số admissible. | E01–E03 |
| 4 | Đọc 57,39% với exposure lịch sử. Giải thích CI, đơn vị recall và lý do FAR chính thức chưa xác định. | E03 |
| 5 | Giải thích hai ràng buộc MT4 phải cùng đạt và giới hạn seed 42. | E04–E05 |
| 6 | Đọc FPS luồng yếu nhất; phân biệt 4 file, RTSP và receipt trên điện thoại. | E04/E06 |
| 7 | Chỉ chiếu footage thật đã được duyệt hoặc để placeholder có nhãn. Nói rõ mock nếu dùng. | Kịch bản demo |
| 8 | Nêu ba cổng: xác nhận dữ liệu, regression đúng SHA, nghiệm thu vận hành. | Review ứng viên và phiếu GVHD |

Câu hỏi dự kiến: “Vì sao FAR gate không bằng 0?” — mẫu số exposure hợp lệ bằng 0 nên không xác định. “Vì sao GPU cũ không tái lập trong venv?” — venv hiện tại có torch CPU. “Có thể dùng pilot làm test cuối?” — cần protocol và tập độc lập đã duyệt.
