# Toàn vẹn khoa học V7

**PARTIAL · Scientific Gate BLOCKED · OP PROVISIONAL.** Chỉ kiểm thử kỹ thuật. Không chạy Phase 3, không thay đổi nhãn, tập dữ liệu, checkpoint hoặc quyết định của người duyệt.

## Các đường ghi và lựa chọn đã sửa

- `verify_and_snapshot_gt.py` trước đây ghi lại GT, snapshot và checksum ngay khi import. Nay chỉ tạo phiếu PENDING_HUMAN_REVIEW bằng chế độ tạo mới độc quyền. SHA-256 lấy trên chính chuỗi byte đã đọc. Receipt tùy chọn có source_sha256 và reviews gồm reviewer_id, decision=approved. Kiểm tra cấu trúc và định danh phân biệt không chứng minh chữ ký hay độc lập. Kể cả khi kiểm tra đạt, không cấp quyền duyệt.
- `run_phase3_to_phase8.py` từng gán hai người duyệt từ trạng thái cũ và dựng lại số liệu khi thiếu phơi nhiễm. Đã rút lệnh tổng hợp cũ, chỉ giữ hàm tạo hàng đợi riêng tư. Giao diện mới trả JSON và yêu cầu thư mục đích.
- `run_week4_complete_validation.py` từng dùng số liệu dương cố định và tự nâng OP từ hai chỉ số âm. Lệnh cũ từ chối chạy, hàm cập nhật từ số tổng hợp luôn từ chối ghi. `reconcile_scientific_operating_point.py` cũng chặn CLI thiếu quyền mở Test, bỏ kết luận cố định. Muốn công nhận OP cần Gate hợp lệ, 18.000 giây âm đủ điều kiện, FAR giảm ≥50%, Event Recall giảm ≤5 điểm phần trăm, trễ trung bình ≤10 giây, nguồn checkpoint và dataset, lựa chọn validation, khóa test và đối soát số liệu thô. Chưa có cơ chế cấp quyền tự động.
- Ablation recall cũ xếp hạng cả GT pending. Nay dừng khi chưa hoàn tất kiểm tra chéo, chỉ xét recall và delay trên GT chéo. Không suy ra MT3 từ recall. Các script chẩn đoán FAR dùng số sự kiện, từ chối xuất khi thời lượng không dương hoặc không hữu hạn. Thư mục mới tách khỏi bằng chứng cố định.
- Gate Tuần 6 kiểm tra khóa sự kiện, người duyệt thứ nhất đối chiếu nguồn, thời gian hữu hạn, split, EOF và SHA trên đĩa khi cộng thời lượng. Không làm tròn trước ngưỡng. Trường cũ admissible_far mô tả điều kiện trên manifest, chỉ counted_for_gate mới thể hiện đã tính vào phơi nhiễm. Ingestion giới hạn theo thời lượng giải mã và giữ ngưỡng tối thiểu. Kết quả ingestion chỉ phản ánh cohort.
- Rà soát tĩnh scripts và src theo phase_3_eligible, OFFICIAL, verification_status, only_verified=False, FAR và đường ghi. Chưa chứng minh toàn bộ đường gọi động, đối soát split ngoài hệ thống, chữ ký, phân quyền hay tính tin cậy của từng manifest lịch sử. Không dùng đầu ra chẩn đoán để mở Gate.

## Kiểm chứng

Windows, Python 3.11.9, pytest 9.2.0, HEAD nền 29b99fe556304d62e49a6ec0dd48cac9f95ea872 cộng thay đổi khoa học chưa commit lúc chạy. Ban đầu venv thiếu pytest, Python hệ thống thiếu dotenv nên không thu thập được test. Đã dùng thư mục phụ thuộc v7deps. Từ worktree tích hợp trên máy kiểm thử chạy

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONPATH=(Resolve-Path ../v7deps).Path
../../.venv/Scripts/python.exe -m pytest -q -rs tests/test_final_scientific_guards.py tests/test_negative_video_ingestion_pipeline.py tests/test_validation_gate.py tests/test_scientific_validation_integrity.py --tb=short
```

Exit 0, 89 passed, không có skip hoặc failure trong nhóm này. Xem SCIENCE_PYTEST.log. Fixture chỉ kiểm tra hợp đồng phần mềm. Không chạy lại inference hay thẩm định dữ liệu con người. Phiếu ứng viên chứa metadata riêng tư phải đặt ngoài Git trong thư mục mới.
