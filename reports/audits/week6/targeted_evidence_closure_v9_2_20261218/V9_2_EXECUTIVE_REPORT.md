# FireWatch V9.2 · Xử lý blocker có trọng tâm

Baseline 6be02cc69cdd96e7e27d06b229049caa041a82b1. Nhánh week6/technical-closure-20261208. Đã được phê duyệt xuất bản riêng bằng chứng V9.2.

1. Năm mismatch V9.1 được tái hiện đúng: CRLF của working copy là byte đã kiểm thử, còn Git index/blob là LF. Toàn bộ nội dung khớp sau chuẩn hóa. Giữ checksum lịch sử và ghi riêng hai dạng.
2. Studio có trang Kiểm định bbox D-Fire: 95 đề xuất làm tròn, 149 cần kiểm định hình học, 27 Test chỉ xem. Kiểm SHA ảnh/nhãn, lớp Khói/Lửa, overlay gốc và proposal, thu phóng, sửa box, nháp, tiếp tục, quyết định, audit theo reviewer và giao diện tối. Lưu riêng trong SQLite đề xuất D-Fire. Test bị chặn ở UI và service.
3. Đo lại đại diện theo lớp, box, số đối tượng và nhóm tiền tố nguồn trên 17.221/4.700/2.153 cũ so với 9.037/1.793/2.153. AoF suy giảm mạnh. Không có metadata cảnh hoặc ngày/đêm. Có 82 đầu mối trong 76 nhóm chỉ còn liên kết qua chuỗi pHash đối với split đối diện; không tự khôi phục. Không dùng Test để chọn mẫu Train.
4. Admin nhìn được đường dẫn intake theo cấu hình, trạng thái trùng và receipt đã lưu ngay trong Studio. Quickstart mô tả chính xác vai trò, tiếp nhận, và bước operator cần duyệt/publish catalog mới để đưa nguồn vào queue A/B. Không tạo exposure.
5. Targeted: 64 passed, 1 skipped, 6 subtests passed in 81.64s (0:01:21), exit 0. Edge: 1 passed, 2 deselected in 43.05s, exit 0. Full Windows nâng quyền: 1260 passed, 9 skipped, 1 warning, 83 subtests passed in 354.43s (0:05:54), exit 0. Kiểm thử fixture cô lập; không đổi cài đặt bảo mật. Browser kiểm thao tác vẽ, lưu, tiếp tục, xác nhận và khóa Test.
6. Xác minh 2.153 ảnh/nhãn Test, hash checkpoint và đầu vào Gate. So với snapshot cũ, 32 submission cùng 227 dòng audit giữ nguyên; SQLite Studio có đúng một audit LOGIN bổ sung. Kho đề xuất bbox riêng đã có revision khi đối chiếu cuối. Chỉ đọc hash và số dòng, không ghi quyết định hoặc export từ kho này.
7. Gate exit 0, BLOCKED, phase_3_eligible=false. Thiếu 18.000 giây hợp lệ. Dataset ứng viên chưa materialize, không huấn luyện.

Việc còn lại: duyệt cách xử lý 95 đề xuất làm tròn và kiểm định 149 box trực tiếp trong Studio. 27 Test chờ chính sách riêng. Xác thực bằng chứng nguồn cho các nhóm muốn khôi phục, đánh giá độ bao phủ Train/Val và phê duyệt fingerprint trước materialization. Đưa video mới vào A/B chỉ qua catalog/queue được phê duyệt.
