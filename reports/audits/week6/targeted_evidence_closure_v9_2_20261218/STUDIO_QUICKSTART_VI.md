# Thao tác trong Ground Truth Studio

Từ PowerShell tại D:\DACN_NCKH, chạy bằng Python của dự án.

    & '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --theme.base dark

## Kiểm định bbox D-Fire

1. Đăng nhập tài khoản annotator_01, annotator_02 hoặc adjudicator đã được cấp. Mở **Kiểm định bbox D-Fire**.
2. Chọn **Đề xuất làm tròn** (95), **Kiểm định hình học** (149) hoặc **Test · chờ chính sách** (27). Bộ đếm hiển thị tiến độ của tài khoản hiện tại.
3. Chọn ảnh. Nét đứt trắng là box gốc, nét liền là box đề xuất hoặc đang chỉnh. Dùng thanh thu phóng, chọn class Khói/Lửa và vẽ. Để chỉnh hình học một box, bấm vào box, chọn **Vẽ lại box chọn**, rồi kéo từ góc đầu đến góc cuối. Có thể xóa box chọn hoặc đổi class.
4. Chọn **Lưu nháp** để tiếp tục sau. Để quyết định, nhập lý do, tích xác nhận đã xem ảnh rồi chọn **Xác nhận**, **Từ chối** hoặc **Chưa chắc chắn**. Lịch sử các revision nằm dưới ảnh.
5. Nhóm Test chỉ hiển thị ảnh và box. Kho đề xuất SQLite riêng nằm trong thư mục private của Studio. Các quyết định trong Studio chưa đổi dataset hay nhãn gốc.

## Tiếp nhận video âm tính

1. Dùng tài khoản **admin** thật do người vận hành cấp và đăng nhập qua chính trang Studio. Không dùng tài khoản reviewer hoặc tài khoản thử cho việc cấp nguồn. Nếu chưa có tài khoản, operator xác minh danh tính rồi cấp role admin bằng lệnh bên dưới; mật khẩu được nhập tương tác.

       & '.\.venv\Scripts\python.exe' -B -m ground_truth_studio.admin create-account --reviewer-id $AdminId --person-id $VerifiedPersonId --role admin --identity-evidence $Reference

2. Mở **Tiếp nhận video âm tính** và sao chép đúng thư mục hiển thị trên trang. Với cấu hình hiện tại thư mục là D:\week4_private_human_review\heldout_validation_incoming. Tạo thư mục này nếu chưa tồn tại và đặt video gốc vào đó. Nếu dự án dùng GT_STUDIO_PRIVATE_DIR hoặc GT_STUDIO_CONFIG khác, dùng đường dẫn hiển thị theo cấu hình đó.
3. Nhập tên tệp, tham chiếu nguồn/quyền, nhóm camera/nguồn và ngày thu thập. Bấm **Kiểm tra nguồn**. Studio so SHA-256 và nhóm nguồn với catalog/receipt đã có, rồi chạy kiểm tra EOF. Báo trùng hoặc HOLD thì giữ nguồn ngoài queue; xem hồ sơ cũ trước khi làm lại.
4. Bật **Xem receipt đã lưu** và chọn SHA-256. Trạng thái, EOF và blocker có sẵn sau khi đăng nhập lại. File receipt gốc nằm tại private_dir\heldout_intake_receipts\<source-sha256>\intake_receipt.json. Không cần mở file để xem trong Studio.
5. Sau khi operator duyệt quyền, source SHA, nguồn độc lập với Train/Test và kỹ thuật EOF, chuyển receipt qua quy trình xuất bản catalog/queue riêng đã được phê duyệt. Admin intake hiện chưa có thao tác tự đưa ứng viên vào catalog hoặc A/B. Hàng đợi chỉ nhận mã có trong catalog với đường dẫn/SHA khớp và trạng thái REVIEWABLE trong negative_exposure.candidate_queue. Không chỉnh thủ công CSV để bỏ kiểm tra.
6. Sau khi nguồn đã xuất hiện trong catalog/queue hợp lệ, giao hai người khác nhau bằng annotator_01 và annotator_02. Mỗi người tự mở **Negative Review → Ứng viên kỹ thuật**, chọn cùng mã nguồn và bấm **Mở / tiếp tục phiên review**. Trong **Đánh giá độc lập A/B — giữ nguyên nhãn chung cũ**, bấm **Mở lượt độc lập trắng A/B** bằng tài khoản của mình. Không chia sẻ kết quả trước khi cả hai khóa bài. Intake và review chưa tạo exposure chính thức; Gate vẫn đánh giá theo protocol.
