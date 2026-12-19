# Hoàn thành nhóm làm tròn bằng Kiểm định nhanh

Nếu Studio chưa chạy, mở từ workspace đang dùng.

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -m streamlit run ground_truth_studio/app.py
```

1. Mở **Kiểm định bbox D-Fire → Đề xuất làm tròn**, bật **Phân tích làm tròn và duyệt theo lô**, rồi bấm **Kiểm định nhanh**. Hàng đợi tại bản kiểm tra có 40 ảnh, gồm 32 bản nháp, 5 ảnh lấy đề xuất V9.1 và 3 ảnh Chưa chắc chắn.
2. Chọn **Thư viện ảnh** để xem tối đa bốn ảnh mỗi trang. Mỗi ảnh xuất hiện cùng lớp phủ bbox hiện tại, số Khói/Lửa, revision và ghi chú đã lưu. Nếu hình hoặc box khó xem, bấm **Mở ảnh đầy đủ** để xem ở độ phân giải gốc, so sánh nét đứt của nhãn nguồn và nét liền của bbox hiện tại, rồi dùng **Thu phóng** khi cần.
3. Chỉ khi đã trực tiếp xem một ảnh, chọn quyết định riêng, dùng lại ghi chú phù hợp, đánh dấu đã kiểm tra rồi bấm **Lưu quyết định ảnh này**. Chưa chọn quyết định hoặc chưa đánh dấu đã xem thì lần lưu bị từ chối.
4. Với luồng đi lần lượt, chọn **Một ảnh**. Bản nháp hiện hành được nạp đúng revision. Dùng **Xác nhận và chuyển ảnh tiếp theo**, **Từ chối và chuyển ảnh tiếp theo** hoặc **Chưa chắc chắn và chuyển ảnh tiếp theo**. Nếu chỉ muốn quay lại sau, dùng **Lưu nháp và chuyển ảnh tiếp theo**. Tab và Enter điều hướng các nút theo cách chuẩn của trình duyệt.
5. Xem lại ba quyết định Chưa chắc chắn trong cùng hàng đợi nhanh hoặc ở mục **Chưa chắc chắn**. Khi quay lại cùng URL sau refresh, mở lại trang bbox để khôi phục bộ lọc, chế độ và vị trí còn hợp lệ. Các ảnh đã xác nhận hoặc từ chối sẽ rời hàng đợi nhanh.

Danh sách từng ảnh và trạng thái có trong `FINAL_HUMAN_REVIEW_QUEUE.csv`. Các bản nháp hiện có và đề xuất mặc định của 5 ảnh chưa lưu đều qua kiểm tra hình học, nên có thể bắt đầu từ các tọa độ đang hiển thị và tập trung kiểm tra nội dung.

Nếu đã bấm xác nhận mà ảnh tiếp theo chưa xuất hiện, tải lại ở cùng URL và kiểm tra **Lịch sử kiểm định của tài khoản** hoặc bộ lọc **Đã quyết định** trước khi thử lưu lại. Ca này xuất hiện một lần trong ba lượt Edge và chưa xác định được nguyên nhân.
