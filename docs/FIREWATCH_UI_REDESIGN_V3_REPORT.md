# Báo cáo triển khai FireWatch UI/UX Redesign V3

**Trạng thái nghiệm thu: PARTIAL**  
**Branch:** `main`  
**HEAD:** `59ad331b9a47c14cb59d4f1b8736e0c6304eac8b`  
**Kết quả Git:** Không commit, push hoặc merge. Thay đổi `web_app.py` chưa commit có từ trước phiên này được giữ nguyên.

## Nguyên nhân giao diện rối và cảm giác trễ

- `web_app.py` gom nhiều khu vực vận hành và các màn hình cũ trong cùng một script Streamlit; các trang cũ có nhiều bảng, thông số và nút thao tác kỹ thuật.
- `st.tabs` trong Streamlit 1.50 tính nội dung của mọi tab khi rerun; trước khi đổi, trang sự kiện truy vấn cả hai danh sách và trang cài đặt dựng cả phần chẩn đoán/bản đồ dù đang ẩn.
- Các rerun nhanh có thể lặp lại truy vấn tổng hợp sự kiện, đọc/encode ảnh và cập nhật trạng thái camera. Những phần này không cần tải lại với cùng tần suất.
- Khởi tạo trung tâm hiện vẫn nạp và warmup YOLO đồng bộ trước lần render đầu. Đây là độ trễ khởi động lạnh sẵn có ở `MultiCameraManager`/`SharedFireSmokeDetector`; không thay đổi ở V3 để giữ nguyên hành vi khởi động model.

Đây là kết luận từ đọc luồng mã. Môi trường không có camera đang chạy nên không thể quy đổi thành mức giảm latency hoặc FPS.

## Thay đổi đã triển khai

- Thu gọn điều hướng còn sáu mục: Tổng quan, Giám sát camera, Cảnh báo & lịch sử, Quản lý camera, Kết nối Telegram, Cài đặt hệ thống. Web Push chuyển vào Thông báo.
- Dùng màu nền/chữ/border theo bảng V3; giảm trang trí, bóng và hiệu ứng. Sidebar giữ một khối trạng thái ngắn gọn.
- Tổng quan có bốn thẻ lấy dữ liệu backend thật; FPS hiện `—` khi không có camera kết nối. Bắt đầu/Dừng và trạng thái camera dựa trên trạng thái worker; mở hoặc chuyển trang không tự kết nối camera.
- Bố cục xem 1/4/9 chỉ lấy danh sách preview cần hiển thị qua helper thuần `visible_preview_ids`; không truyền manager vào helper, không tạo hoặc dừng worker. Màn Giám sát có thao tác từng camera và toàn bộ camera.
- Cảnh báo gần đây hiển thị ảnh, loại sự kiện, độ tin cậy, trạng thái xử lý, trạng thái Telegram và vị trí từ snapshot đã lưu. Trang Cảnh báo & lịch sử có bộ lọc, chi tiết, xác nhận/bỏ qua và xuất CSV; chỉ truy vấn danh sách đang chọn. Mở chi tiết không tự xác nhận.
- Quản lý camera dùng danh sách gọn và bộ chọn ba phần chỉnh sửa; chỉ dựng phần đang mở nên bản đồ không tải cùng form cơ bản. GPS cần xác nhận tường minh, không thay tọa độ đã xác minh âm thầm; vị trí thiết bị duyệt web được ghi rõ không phải vị trí camera RTSP. Sự kiện dùng snapshot vị trí bất biến; VIDEO_TEST có chú thích riêng.
- Telegram giữ cấu hình/API hiện tại, che token và giữ luồng gửi bất đồng bộ. Web Push độc lập trong phần Thông báo. Cài đặt dùng bộ chọn Chung, AI, Hiệu năng, Thông báo và Chẩn đoán; chỉ nội dung mục đang chọn được dựng. Ngưỡng và tham số temporal nằm trong mục nâng cao mặc định đóng.
- Giảm công việc lặp bằng cache tổng hợp sự kiện 1 giây, cache ảnh theo phiên bản file, cache quét webcam, fragment giới hạn nhịp cập nhật và chỉ đọc snapshot của camera đang chọn. Tải video lên chỉ ghi file khi bấm gán/kết nối, tên file có hash để tránh ghi đè tệp khác.

Không sửa ngưỡng phát hiện, temporal verification, model/checkpoint, dữ liệu khoa học, schema sự kiện hoặc backend gửi Telegram.

## Tệp thay đổi

- `web_app.py` — điều hướng, CSS và các trang V3; cache/fragment UI.
- `src/ui_state.py` — helper tách lựa chọn preview khỏi vòng đời worker.
- `tests/test_ui_state.py` — kiểm thử bố cục preview 1/4/9 và đầu vào không hợp lệ.
- `tests/test_web_app_ui_v3.py` — AppTest cho sáu trang, bố cục 1/4/9, identity worker/manager và không tự start camera.
- `requirements.txt` — nâng mức Streamlit tối thiểu lên 1.37 để tương thích với `st.fragment`.

## Kiểm thử và bằng chứng

- `\.venv\Scripts\python.exe -m py_compile web_app.py src/ui_state.py tests/test_ui_state.py tests/test_web_app_ui_v3.py` — PASS.
- `\.venv\Scripts\python.exe -m pytest tests/test_week7_dashboard.py tests/test_dashboard_system.py tests/test_week7_camera.py tests/test_dynamic_camera_selection.py tests/test_camera_tracker_isolation.py tests/test_telegram_location_alerts.py tests/test_telegram_reconnect.py tests/test_notifications.py -q --disable-warnings` — **73 passed, 15 warnings**.
- `\.venv\Scripts\python.exe -m pytest tests/test_web_app_ui_v3.py tests/test_ui_state.py -q --disable-warnings` — **5 passed, 17 warnings**.
- `\.venv\Scripts\python.exe -m pytest -q --disable-warnings` — **313 passed, 4 skipped, 17 warnings in 78.79s**. Log cuối cùng nằm trong thư mục bằng chứng.
- AppTest xác nhận sáu trang và các phần cấu hình render không exception; các bộ lọc cảnh báo chỉ chạy truy vấn của danh sách đang chọn; chuyển trang/bố cục giữ nguyên identity manager và worker; không gọi `start_monitoring`; toàn bộ camera vẫn dừng sau khi mở trang.

Log lệnh và kết quả nằm trong [`runs/ui_redesign_v3/20261130_004818_972f6f0e`](../runs/ui_redesign_v3/20261130_004818_972f6f0e/): `targeted_pytest.log`, `conditional_render_tests.log`, `full_pytest_final.log` và `apptest_six_pages.log`.

## Ảnh và hiệu năng

Ảnh before/after, sáu trang và các viewport 1366×768, 1920×1080, 900×768 **chưa tạo được**. Edge và Chrome trong môi trường Windows này đều làm renderer/GPU process dừng với `exit_code=-1073741790` / `GPU process isn't usable` trước khi chụp. Không lưu ảnh mô phỏng thay cho ảnh của ứng dụng. Có thể xem log Edge trong thư mục bằng chứng nêu trên.

Không đo so sánh inference, FPS, latency, RAM hoặc VRAM: không có nguồn camera được ủy quyền đang chạy và browser renderer không hoạt động. Số đo AppTest có kèm khởi tạo/warmup model nên không dùng làm số đo tốc độ giao diện. Telegram thật, Chat ID nhóm thật, RTSP, webcam và Push trên thiết bị thật cũng **NOT VERIFIED**; không có credentials/nguồn được cấp cho phiên kiểm thử.

## Đối chiếu TC01–TC18

| Test | Trạng thái | Kết quả thực tế |
|---|---|---|
| TC01 Khởi động không mở camera | PASS | AppTest; mọi worker dừng sau render đầu. |
| TC02 Chuyển trang không restart inference | PASS | Identity manager/worker giữ nguyên; không gọi hàm start. |
| TC03 Đổi layout 1/4/9 không tạo worker | PASS | AppTest và test helper; identity worker không đổi. |
| TC04 Camera ẩn vẫn tiếp tục inference | NOT VERIFIED | Không có nguồn đang chạy; UI chỉ giới hạn danh sách preview. |
| TC05 Connect/Disconnect riêng camera | NOT VERIFIED | Trang và nút đã có; không có webcam/RTSP được cấp để kết nối thật. |
| TC06 Lưu cấu hình camera sau restart | PARTIAL | Regression suite hiện hữu PASS; chưa chạy vòng lưu qua UI rồi restart ứng dụng trong phiên này. |
| TC07 GPS lưu đúng camera | PASS (regression) | Bộ test vị trí/thông báo hiện hữu PASS; không kiểm tra GPS trình duyệt thật. |
| TC08 Snapshot vị trí sự kiện không đổi | PASS (regression) | Test vị trí/thông báo hiện hữu PASS; UI chỉ đọc snapshot sự kiện đã lưu. |
| TC09 Telegram gửi alert thật kèm ảnh/vị trí | NOT VERIFIED | Thiếu credentials và đích nhận được ủy quyền. |
| TC10 Chat ID nhóm thật | NOT VERIFIED | Không gửi đến group thật; regression suite backend PASS. |
| TC11 Telegram/Web Push độc lập | PARTIAL | Hai cài đặt được tách độc lập; không có thiết bị Push/Telegram thật để giao nhận. |
| TC12 Xác nhận và bỏ qua sự kiện qua UI | PARTIAL | Hành động dùng handler/database hiện hữu; chưa mô phỏng click UI trên sự kiện thật. |
| TC13 Empty/disconnected/error state | PARTIAL | Trạng thái rỗng/dừng render trong AppTest; chưa tạo lỗi nguồn camera thật. |
| TC14 Điều hướng lặp không rò worker | PASS (AppTest) | Manager/worker identity ổn định qua sáu trang và ba layout; không phát hiện worker mới. |
| TC15 ROI/FPS cũ còn hoạt động | PASS (regression) | Full pytest PASS; cài đặt vẫn gọi API manager hiện hữu. |
| TC16 Desktop và viewport hẹp | BLOCKED | Không chụp/kiểm tra pixel do renderer/GPU của browser bị môi trường từ chối. |
| TC17 Regression và full pytest | PASS | 313 passed, 4 skipped. |
| TC18 So sánh hiệu năng cùng workload | NOT VERIFIED | Không có camera đang chạy; không có số đo trước/sau tương đương. |

## Kết luận nghiệm thu

**PARTIAL.** Giao diện sáu trang và đường đi UI được kiểm tra tự động; full pytest và AppTest đều qua, không có camera tự khởi động. Chưa thể nghiệm thu phần screenshot/viewport và hiệu năng thực tế, cũng như giao nhận Telegram/RTSP/GPS phần cứng vì giới hạn browser và thiếu nguồn ngoài được ủy quyền. Độ trễ warmup model khi khởi động lạnh vẫn còn; model được cache và không nạp lại khi chuyển trang hoặc đổi layout.
