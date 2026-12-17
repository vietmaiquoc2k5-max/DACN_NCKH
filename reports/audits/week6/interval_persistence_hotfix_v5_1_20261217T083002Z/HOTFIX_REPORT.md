# FireWatch Week 6 · Interval Persistence Hotfix V5.1

Baseline `8d69456a14f462394483365c54363bf150147dd3` trên `week6/technical-closure-20261208`. Không tìm thấy bộ hotfix đã triển khai khi kiểm tra workspace, Git refs và HEAD. V5.1 xử lý trường hợp đã tái hiện trên fixture của baseline.

## Nguyên nhân và phạm vi

**Mark Start** và **Mark End** giữ các mốc trong session state. Chỉ **Add Event** hoặc **Cập nhật interval** đưa chúng vào danh sách trong payload. Trước hotfix, reviewer vẫn có thể bấm **Save Draft** khi còn mốc chưa thêm. Trình tự này tái hiện được revision tăng với danh sách event rỗng. Thao tác cụ thể trong các phiên thực VN_NEG_44 và VN_NEG_45 chưa được xác minh.

Khi có mốc đang chờ, V5.1 hiển thị lý do và khóa hai nút lưu/submit. Thêm hoặc cập nhật thành công sẽ xóa cặp mốc đã dùng. Reviewer cũng có thể bỏ mốc đang chọn. Việc chọn nhãn, tạo interval, lưu và submit đều cần thao tác chủ động. Không đổi schema, service persistence, kiểm tra quyền, revision guard hoặc Gate policy.

## Bằng chứng

- [Kiểm thử và exit code](REGRESSION_EXECUTION.json) · [Log hồi quy](regression.log)
- [Đối chiếu bảo toàn dữ liệu](REVIEW_PRESERVATION.json)
- [Hướng dẫn reviewer](USER_QUICKSTART.md)
- [Manifest](MANIFEST.json)

Các phiên thật VN_NEG_44 và VN_NEG_45 cần reviewer thêm interval và xác nhận theo nguồn. Gate theo receipt đã commit là BLOCKED, `phase_3_eligible=false`.
