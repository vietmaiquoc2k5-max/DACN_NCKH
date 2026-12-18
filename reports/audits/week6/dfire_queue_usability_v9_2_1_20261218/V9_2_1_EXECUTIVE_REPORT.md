# V9.2.1 — Hàng đợi kiểm định bbox D-Fire

Nhánh `week6/technical-closure-20261208`, baseline `2c4a3f50fc57a3ee34da22cb993c330a1d627a23`. Thay đổi nằm ở trang kiểm định, cách tính hàng đợi và bài kiểm thử D-Fire.

- Bộ lọc mặc định là **Chưa kiểm định**. Ba nhóm đều hiển thị tổng số, số ảnh chưa kiểm định, số bản nháp và số quyết định, theo revision mới nhất của tài khoản đăng nhập.
- **Lưu nháp và chuyển ảnh tiếp theo** lưu revision trước khi chọn ảnh đang chờ kế tiếp. Khi hết ảnh trong nhóm, giao diện hiện nút chuyển nhóm. **Bản nháp của tôi** mở lại bản nháp của tài khoản hiện tại.
- **Tải danh sách ảnh chưa kiểm định** xuất đường dẫn tương đối và cột chỉ đọc. Nhóm Test tiếp tục chỉ đọc.

SQLite đã được sao lưu trước khi sửa. Bản sao qua `integrity_check`. Đối chiếu từng dòng giữ nguyên 85 revision. Cơ sở dữ liệu gốc và bản sao lưu nằm ngoài gói Git. Kết quả theo tài khoản và danh sách ảnh thực tế được bàn giao riêng. Xem `BACKUP_RECEIPT.json` và `PRESERVATION_RECEIPT.json`.

Hai ca trình duyệt Microsoft Edge dùng dữ liệu cô lập để kiểm tra lưu và đổi ảnh, bỏ qua bản nháp, khởi động lại, cách ly tài khoản và khóa Test. Cả hai đạt, exit 0. Regression mục tiêu có 38 test đạt, hai ca trình duyệt được chạy riêng. Lượt chạy tập tin D-Fire trên source cuối có hai ca Python đạt, exit 0.

Full regression trên source cuối có 1.259 đạt, 10 skip, 83 subtest đạt và một ca thất bại, exit 1. Test camera tại `tests/test_dynamic_camera_selection.py:333` nhận `CONNECTED` thay vì `PAUSED`. Chạy riêng ca đó trên source cuối đạt, exit 0. Lượt full trước đó có 1.260 đạt, 10 skip, exit 0. Kết quả biến động của ca camera được giữ trong bằng chứng. Xem `TEST_RECEIPT.json` và các log kèm theo.

Hotfix chỉ tác động hàng đợi đề xuất bbox. Các thao tác duyệt vẫn thuộc tài khoản người kiểm định. Dataset gốc và Scientific Gate được bảo toàn.
