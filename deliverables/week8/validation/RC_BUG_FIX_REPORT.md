# Báo cáo lỗi RC — W8V4-20261130-7d6cb0ac

Không đổi mã ứng dụng. Hai lỗi fixture mức trung bình đã được xử lý trên nhánh week8/rc-7d6cb0ac.

- ModelInputs thất bại vì conftest đặt tempfile dưới repo, va guard cấm output trong vùng nghiên cứu. Test dùng protected root tổng hợp riêng, kiểm guard từ chối bên trong và quy trình Train/Val thành công bên ngoài. Giữ guard và assertion cũ.
- Test RTSP gọi benchmark với PROJECT_ROOT thật và ghi timestamp vào báo cáo tracked dù không có camera. Đổi PROJECT_ROOT trong test sang fixture temp, thêm assertion file nằm đó và phục hồi báo cáo đúng blob HEAD. Giữ bản test sinh trong temp ignored.
- Pip check thất bại ban đầu do setuptools cũ; đã sửa riêng trong venv test.

[Suite gốc](RC_FULL_REGRESSION_RESULTS.json) thất bại 1 test. [Hậu kiểm](RC_POST_FIX_RESULTS.json) ghi 22 specific đạt, 49 related đạt với 2 skip, full 741 đạt, 5 skip, 4 deselect.
