# Xác minh bàn giao Negative Exposure Review

Hàng đợi được tạo bằng `python -B scripts/week6/prepare_negative_exposure_review.py --output <thư-mục-mới>`. Tool đọc bằng chứng FFmpeg/ffprobe đã lưu và đối chiếu SHA-256 của file media local. [SHA đầu vào và tổng thời lượng](QUEUE_SUMMARY.json)

- Core Studio regression trên fixture cô lập **41 passed**, exit 0. Kiểm tra lưu/tiếp tục draft, submit, xuất receipt có metadata ánh sáng, phân tách tài khoản và xác minh source SHA. Lượt đầu có 2 fail vì render tự thêm trường rỗng vào draft cũ. Đã sửa để giữ nguyên draft khi chưa chọn giá trị. [Lệnh và fingerprint cuối](STUDIO_REGRESSION_FINAL.json) · [Log cuối](STUDIO_REGRESSION_FINAL.log)
- Kiểm tra bổ sung V3 cho Gate, permit, legacy publication và builder **76 passed**, exit 0. [Lệnh](WEEK6_GUARD_REGRESSION.json) · [Log](WEEK6_GUARD_REGRESSION.log)
- Đã đọc tiến độ thực theo quyền đọc của workspace để đối chiếu bản nháp. Quyết định riêng từng video và thông tin nhận dạng không nằm trong gói bàn giao Git.
- Chưa có dữ liệu xác minh độ đa dạng từng tình huống, quyền nguồn, trạng thái split đã duyệt hoặc signed eligible exposure. Receipt Recovery V1 vẫn là snapshot hiển thị trên giao diện.
