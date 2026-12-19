# Timeout khi chọn hàng đợi trong Edge

Log `reports/audits/week6/dfire_review_hotfix_v9_2_4/BROWSER_FINAL.log` ghi timeout 30 giây khi Playwright chờ option **Xung đột với bản nháp** sau khi gửi phím ArrowDown vào selectbox `dfire_rounding_view`. Log `BROWSER_RETRY.log` ghi ca đó đạt khi chạy riêng. Điểm lỗi nằm ở bước chọn hàng đợi, trước bước nạp ảnh, xác nhận hay chuyển ảnh. Log cũ không ghi trạng thái DOM của popup tại thời điểm gửi phím nên chưa phân biệt được dropdown chưa mở hoặc bị thay khi Streamlit rerun.

Tái chạy ca baseline V9.2.4 trên Edge với fixture riêng và bộ thu trace, ảnh chụp, DOM khi Locator timeout. Ca đạt trong 36,92 giây nên không phát sinh bộ chẩn đoán lỗi. Nguyên nhân gốc của điều kiện không ổn định trên baseline giữ trạng thái `NOT_RESOLVED`.

V9.2.5 đổi sang nhóm radio hiển thị cố định với cùng key `dfire_rounding_view` và binding query params. Kiểm thử chờ nhãn xuất hiện, click trực tiếp, kiểm radio đã chọn, rồi kiểm ảnh đầu tiên, ảnh kế tiếp và vị trí sau refresh. Thay đổi loại phụ thuộc vào phím mở popup chính tại bước từng timeout. Mức timeout và các assertion nghiệp vụ vẫn áp dụng. Kết quả ba lượt liên tiếp được ghi riêng trong `BROWSER_STABILITY_RECEIPT.json`.

## Lỗi được quan sát tại bước chuyển ảnh

Ở lượt Edge cố định thứ ba, ca `test_browser_manual_confirm_next_and_restore_position` đã đi qua kiểm tra radio và ảnh đầu. Dòng 364 đợi 5 giây nhưng không thấy ảnh `train/images/other.png` sau khi bấm **Xác nhận và chuyển ảnh tiếp theo**. Assertion về revision ở dòng 365 và refresh ở dòng 366 chưa được thực thi. Xem `BROWSER_SEALED_3.log`. Hai lượt đầy đủ trước đó qua cả ba bước.

Thay lựa chọn **Giữ bản nháp** làm Streamlit rerun và đổi key của canvas và form theo lựa chọn. Nút chuyển ảnh chỉ đặt đích điều hướng sau khi repository lưu thành công. Log thất bại chỉ ghi locator của ảnh kế tiếp; còn thiếu DOM, phản hồi của form và trạng thái SQLite fixture ở thời điểm lỗi để phân biệt thao tác gửi form trong lúc rerun, từ chối lưu hay lỗi cập nhật ảnh. Nguyên nhân và độ ổn định chung giữ `NOT_RESOLVED`. Ca chẩn đoán chạy riêng giữ nguyên timeout và assertion, đồng thời đăng ký bắt trace, DOM và ảnh chụp nếu assertion hiển thị lỗi.

Ba lần chạy riêng có bộ thu chẩn đoán đều đạt, lần lượt 40,41 giây, 33,72 giây và 36,30 giây. Không có lần lỗi nào để kích hoạt lưu trace, DOM hoặc ảnh chụp. `BROWSER_DIAGNOSTIC_NATIVE.log` ghi kết quả. Hai lần khởi động harness trước đó thất bại ở thiết lập Playwright và quyền chạy driver, trước khi thao tác trong trình duyệt. Kết quả chạy riêng không thay thế kết quả lượt Edge đầy đủ thứ ba.
