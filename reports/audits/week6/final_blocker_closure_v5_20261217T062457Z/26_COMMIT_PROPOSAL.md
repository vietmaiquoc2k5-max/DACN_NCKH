# Đề xuất commit V5 · chờ phê duyệt

Current HEAD `c9dddf389309c5630775792d7b8017a90170a4d0` trên `week6/technical-closure-20261208`.

Sửa ba tệp mã nguồn:

- `ground_truth_studio/m0_catalog.py`
- `ground_truth_studio/m0_page.py`
- `ground_truth_studio/m0_reviews.py`

Thêm `tests/test_gt_studio_m0_v5.py` và các tệp evidence có SHA-256 trong [25_RUN_MANIFEST.json](25_RUN_MANIFEST.json), kèm chính manifest. Đây là danh sách được phép commit; đối chiếu Git diff và stage bằng từng đường dẫn cụ thể theo danh sách đó sau khi có phê duyệt. Phạm vi sửa là bind revision của form, báo xung đột/reload, lazy export, đếm trạng thái và lọc next eligible, parse cache theo nội dung đã kiểm tra đủ pin. Có regression độc lập cho tài khoản, PTS HOLD và revision.

Loại trừ `DACN_NCKH.bundle`, `branches.txt`, `commits.txt`, ZIP V4, backup và báo cáo owner-only ngoài Git, SQLite, khóa/credential, ảnh/video nguồn, checkpoint lớn, venv và cache.

Test Studio 62 passed và khoa học 132 passed/1 skipped. Full 1.209 passed, 5 failed, 5 skipped, 0 setup errors. Năm fail do quyền symlink. Scientific Gate còn BLOCKED, 38 PTS HOLD chờ ledger duyệt, chưa có exposure hợp lệ hay 50 lỗi verified.

Commit message đề xuất:

`feat(week6): reconcile PTS evidence and preserve human review catalog v5`
