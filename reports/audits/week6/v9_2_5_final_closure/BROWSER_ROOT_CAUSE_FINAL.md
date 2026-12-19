# Phân tích lỗi chuyển ảnh V9.2.5

Bằng chứng lịch sử nằm ở `BROWSER_SEALED_3.log` của commit `67769c2fdde4038db30f72f709811a21ebafcd2b`. Ca `test_browser_manual_confirm_next_and_restore_position` dừng tại dòng 364 sau nút xác nhận, trước khi assertion đọc SQLite và trước khi refresh. Log này chỉ xác nhận ảnh kế tiếp chưa xuất hiện trong thời gian đợi. Không đủ bằng chứng để xác định SQLite đã ghi hay chưa.

Luồng hiện tại tạo form theo `case:revision:choice` và canvas theo cùng identity. Chuyển **Giữ bản nháp** là một Streamlit rerun; form mới cần attestation riêng. `DFireReview.save` khóa giao dịch, so revision hiện tại theo ảnh và reviewer rồi mới append. Khi lưu thành công, trang đặt thông báo revision và yêu cầu điều hướng bằng `dfire_manual_after`; rerun tiếp đọc lại lịch sử, lọc các ảnh đã quyết định và chọn ảnh theo thứ tự. Selectbox đích gắn query params. Nhánh lỗi save không đặt yêu cầu điều hướng.

Hai ca bổ sung dùng AppTest với SQLite tổng hợp. Một ca ép ảnh tiếp theo trả lỗi I/O sau khi ghi, kiểm tra thông báo lưu, head chính xác, rerun không ghi thêm và yêu cầu gửi lại revision cũ bị từ chối. Ca còn lại đổi lựa chọn tọa độ sau khi đã tương tác với checkbox của form cũ, kiểm tra checkbox mới chưa được xác nhận, lưu bị từ chối và ảnh hiện tại không đổi. Cả hai đối chiếu lịch sử của reviewer còn lại. Xem `SAVE_SAFETY_TEST_RECEIPT.json`.

Nếu ảnh kế tiếp chưa xuất hiện khi dùng Studio, kiểm tra thông báo revision và lịch sử của tài khoản hoặc bộ lọc ảnh đã quyết định. Tải lại trang bằng cùng URL và chỉ thử lưu tiếp nếu chưa có revision tương ứng. Khi giao diện báo xung đột revision, mở lại head hiện tại trước khi thao tác.

Lượt chẩn đoán đầu trên baseline đạt 5/5. Ở lượt 2, ca chuyển ảnh mục tiêu đạt nhưng ca mở lại bản nháp dừng trong bộ thu với `Tracing has been already started` khi mở trang thứ hai của cùng `BrowserContext`. Snapshot SQLite tại điểm lỗi chỉ có bản nháp fixture đã lưu trước đó. Bộ thu được sửa để khởi động trace một lần mỗi context. Log lượt 2 vẫn được giữ với exit `1`; trường hợp này thuộc harness, độc lập với timeout ảnh kế tiếp của V9.2.5.

Lượt 3 quan sát ảnh đầu ở revision 1 DRAFT trước submit, rồi revision 2 CONFIRM sau khi ảnh kế tiếp xuất hiện. Ảnh kế tiếp vẫn ở revision 1 DRAFT. Sau refresh, body hiển thị đúng ảnh kế tiếp và snapshot SQLite giữ nguyên ba hàng. Các mốc `sqlite_before_click`, `sqlite_after_other_visible` và `sqlite_before_browser_close` nằm trong `BROWSER_RUN_3_DIAGNOSTICS.log`. Ca này xác minh luồng khi hoạt động đúng; không giải thích được vì sao lượt lịch sử dừng trước khi đọc SQLite.

Lượt 3, 4 và 5 đạt 5/5 liên tiếp trên snapshot source/test cuối, không thay timeout hay assertion browser. Hết ngân sách năm lượt chẩn đoán. Chấp nhận browser trên snapshot kiểm thử này là `PASS`; nguyên nhân lịch sử của lỗi chuyển ảnh vẫn `NOT_RESOLVED`. Thay đổi của lượt closure giới hạn ở bộ thu chẩn đoán, hai regression test và hồ sơ bằng chứng. Runtime Studio giữ nguyên.
