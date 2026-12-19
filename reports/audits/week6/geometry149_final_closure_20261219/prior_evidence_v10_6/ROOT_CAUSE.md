# V10.6 — Chẩn đoán ba ca browser D-Fire

Baseline `839105c01a8157c08ae184101e27518354742e02`. Lượt Edge qua Playwright trên checkout riêng tái hiện cả ba ca, **3 failed, exit 1**. Mỗi ca có browser trace, DOM, ảnh chụp, chuỗi sự kiện client và bản ghi session/revision từ SQLite fixture. `raw/baseline-edge/` chứa log và chẩn đoán trích xuất, còn gói ZIP chứa Playwright trace nguyên bản.

| Ca | Quan sát client và server | Kết luận |
| --- | --- | --- |
| Fast gallery | Lựa chọn thư viện được gửi khi client `running`. Tại capture `1797691022.083`, DOM chưa có phân trang. Server kết thúc lượt dựng gallery tại `1797691024.422` với `dfire_fast_mode=Thư viện ảnh`, `dfire_gallery_page=1`. Hai draft/uncertain revision 1 giữ nguyên | Giới hạn 5 giây của assertion hết trước khi lượt dựng gallery hoàn tất. Lựa chọn đến server và trạng thái phân trang hợp lệ |
| Reopen draft và Test chỉ đọc | Sau click điều hướng, server chọn `train/images/fixture.png`, revision chưa có. DOM tại capture `1797691078.686` vẫn báo `running`. Assertion chú giải YOLO dừng trước thao tác canvas hoặc lưu | Heading được render sớm hơn canvas và chú giải. Trace chưa chỉ ra lỗi lưu hoặc lỗi chính sách Test |
| Save Next qua restart | Process fixture đầu lưu `fixture.png` và `other.png` revision 1, giữ draft `next.png` revision 1 rồi đi tới nhóm geometry. Process mới đọc đủ ba draft. Assertion Chrome/Edge V10.5 dừng quanh việc chờ queue; lượt V10.6 baseline dừng ở `Bản nháp 3`. DOM ngay sau failure đã có `Đã quyết định 0/3 · Bản nháp 3` và hàng đợi rỗng | Bằng chứng SQLite loại trừ mất draft trong fixture. Sau restart, thời điểm client nhận đủ nội dung có thể trễ hơn assertion |

Thay đổi khoanh ở `tests/test_dfire_v9_2_review.py`. Sau mỗi thao tác cần rerun, ba ca chờ locator nghiệp vụ có mặt và `stApp` về `notRunning`, với thời hạn hữu hạn 30 giây cho mỗi điều kiện. Các yêu cầu về text và hành vi cũ vẫn được kiểm tra. Bổ sung xác nhận hai nút phân trang bị vô hiệu trên fixture một trang, cặp revision `DRAFT`/`CONFIRM`, ba draft sau restart, hash ảnh và nhãn Test, và không có revision Test. Mã runtime và assertion của bảy ca browser còn lại giữ nguyên.

Checkout thử nghiệm dùng cổng loopback do hệ điều hành cấp và một SQLite fixture riêng cho mỗi ca. Harness từ chối cổng 8514 và chỉ chạy entry point chẩn đoán với cấu hình fixture trong thư mục V10.6. Bản ghi chẩn đoán chứa trạng thái D-Fire cùng các cột case/reviewer/revision/decision. Quyết định trong test chỉ áp dụng cho ảnh tổng hợp. Studio thật và dữ liệu Geometry149, Rounding95, Test27 giữ nguyên.

Benchmark CPU/GPU tiếp tục `NOT_RUN_ACTIVE_REVIEW_SESSION`. Scientific Gate theo bằng chứng đã commit vẫn `BLOCKED`, `phase_3_eligible=false`. Các bài CUDA, native backend parity và trainer freeze dựa trên evidence trước vì source các phần đó giữ nguyên.

## Blocker ngoài phạm vi

`test_browser_manual_confirm_next_and_restore_position` đã từng lỗi trên Chrome ở V10.5 và từng đạt khi chạy lại riêng trên Edge. Lượt Edge V10.6 đầu lỗi tại locator ảnh tiếp theo. DOM vẫn ở ảnh hiện hành và hiện cảnh báo cần ghi lý do, xác nhận đã xem trước khi lưu. Lượt Edge lặp lại lỗi ở cùng locator. V10.6 để nguyên ca thứ tư và các điều kiện xác nhận của sản phẩm. Kết quả của ca này được tính thẳng vào exit code và verdict của đủ 10 ca.

Trong lượt Edge thứ hai, ca blind A/B V7 báo `WinError 32` khi teardown xóa `fixture_streamlit.log`, tiếp theo là `WinError 267` trong cơ chế dọn thư mục tạm. Ca V7 đã đạt ở lượt Edge đầu. Traceback lượt hai xác định lỗi ở cleanup fixture, ngoài ba ca D-Fire mục tiêu. Kết quả lượt hai vẫn được ghi là failed cho ca này.

Cả hai lượt regression D-Fire phi-browser ghi nhận 25 passed, một lỗi AppTest tại `.run()` khởi tạo với hạn mặc định 3 giây. Các lượt dừng trước bước xác nhận revision. `RESULTS.md` ghi kết quả của từng lượt và phân biệt timeout AppTest với lỗi browser đã xử lý.
