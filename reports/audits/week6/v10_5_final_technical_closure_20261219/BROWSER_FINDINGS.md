# Browser acceptance trên fixture cô lập

Lượt Chrome chạy đủ 10 ca từng skip, kết quả 5 passed, 5 failed, 26 deselected, exit 1. Các ca đạt gồm Geometry clipping lưu và chuyển ảnh, xác nhận lô rounding, khôi phục draft khi repository cũ, VFR/source switch, và seek/mark/save/restart với cách ly reviewer. Lượt Edge chạy lại đúng 5 ca lỗi, 2 passed, 3 failed, exit 1. Ca xác nhận/chuyển ảnh và ca chặn xuất cặp A/B đạt trên Edge sau khi lỗi trên Chrome. Ba lỗi D-Fire còn lại tái hiện tại cùng assertion ở cả hai lượt. Xem đối chiếu từng node trong `SKIPPED_TEST_DISPOSITION.csv`.

| Ca lỗi trên Chrome | Điểm dừng quan sát được | Phạm vi bằng chứng |
| --- | --- | --- |
| D-Fire fast gallery | Dòng 509 không thấy dòng phân trang kỳ vọng 2 ảnh sau khi chọn gallery | Chưa đi tới kiểm tra quyết định cá nhân hoặc mở ảnh đầy đủ |
| D-Fire manual confirm and next | Dòng 463 vẫn ở `fixture.png` sau nút xác nhận chuyển ảnh. ARIA log có cảnh báo cần ghi lý do và xác nhận đã kiểm tra | Không có bằng chứng đi tới assertion của `CONFIRM` revision hoặc lưu vị trí sau reload ở lượt Chrome |
| D-Fire reopen draft/Test lock | Dòng 659 không đạt assertion hiển thị chú giải YOLO | Ca dừng trước thao tác canvas, khôi phục draft và xác minh UI Test chỉ đọc |
| D-Fire save-next and restart | Dòng 766 chưa thấy trạng thái hàng đợi đã hết | Ca dừng theo assertion UI. Chưa có bằng chứng từ thất bại này rằng draft bị mất |
| Blind A/B competitor export | Dòng 33 không thấy thông báo từ chối đúng chuỗi kỳ vọng | Ca dừng trước assertion xác minh không có thư mục export và không lộ nhãn của đối thủ. Mã `IndependentReview.comparison` tiếp tục yêu cầu vai trò adjudicator. Phép thử browser này chưa xác minh đầy đủ đường UI |

Các traceback trên chỉ ra bước UI cần chẩn đoán. Để phân biệt rerun trước khi form ổn định, thay đổi locator, lỗi ghi fixture hay lỗi hiển thị, cần thu trace ở đúng bước thất bại và đối chiếu revision fixture trước/sau. V10.5 giữ nguyên source, assertions và review thực. Dẫn chiếu traceback gốc trong `raw/BROWSER.log` và `raw/BROWSER_RETRY.log`.
