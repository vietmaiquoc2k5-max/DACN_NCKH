# Hồ sơ ứng viên phát hành — W8V4-20261130-7d6cb0ac

**BLOCKED cho phát hành.** Ứng viên gốc 7d6cb0ac38006d9028e0ce0fdc85c8297f766916. Worktree D:/workspace/DACN_NCKH_week8_rc, nhánh cục bộ week8/rc-7d6cb0ac. Checkout gốc giữ nguyên. [Git provenance](validation/RC_GIT_PROVENANCE.json).

- [Audit ignore](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/GITIGNORE_AUDIT_REPORT.md), tracked review (chỉ lưu trong RC), phạm vi PR (chỉ lưu trong RC), [bảo mật](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/PUBLICATION_SECURITY_REPORT.md).
- [Môi trường](validation/RC_TEST_ENVIRONMENT.md), [targeted](validation/RC_TARGETED_TEST_RESULTS.json), [full gốc](validation/RC_FULL_REGRESSION_RESULTS.json), [bản vá](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/RC_BUG_FIX_REPORT.md), [sau sửa](validation/RC_POST_FIX_RESULTS.json) và [smoke](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/RC_SMOKE_TEST_REPORT.md).
- [Manifest](RELEASE_FILE_MANIFEST.csv), [blockers](RELEASE_BLOCKERS.md).

Đề xuất nhóm commit riêng: hygiene, hai fixture test, tài liệu đã duyệt, bằng chứng khoa học được phép và nhóm hold nội bộ. Cần xử lý khóa lịch sử, phạm vi công khai và quyền dữ liệu trước PR merge. Nếu staging thất bại, dừng tiến trình, chuyển cấu hình sang bản mã đã duyệt trên checkout riêng, phục hồi bản sao DB staging và giữ receipts. Cài đặt theo README và RC_TEST_ENVIRONMENT, bind loopback và dùng fixtures khi xác minh.

Lê Minh Thiên duyệt nguồn mô hình, số liệu, IEEE. Mai Quốc Việt duyệt GT, quyền video và demo. Quản trị viên xử lý TLS và quyền trên GitHub. GVHD xác nhận nghiệm thu. Không commit, push, merge hay untrack trong lần này.

## Kết quả đã chạy

GitHub CI checkout dc8c4f1451907c3128d6835840a85195533c61f8 có tree trùng candidate. 66/66 audit và 387 đạt/3 skip trong 390 discovery. Số không cộng do có thể trùng. Local targeted 210 đạt/4 skip/1 deselect. Local full gốc 740 đạt/1 lỗi/5 skip/4 deselect. Sau bản vá fixture, specific 22 đạt, related 49 đạt/2 skip, full 741 đạt/5 skip/4 deselect. Smoke đã qua lifecycle và refresh với 6 frame fixture.

## V5

PR #4 đã merged, RC e7962431 có cùng patch test V4, môi trường và log được kiểm lại. [Báo cáo V5](SECURITY_AND_RELEASE_CLOSURE_REPORT.md) là trạng thái hiện tại. Không dùng thời điểm V4 để suy ra kết quả triển khai thật.

## V6

[Trạng thái phát hành cập nhật](SECURITY_AND_RELEASE_CLOSURE_REPORT.md) phản ánh archive/restore, tài liệu Office và kết quả staging trên 3643d511. GitHub main đã đổi UI sau snapshot V5. Không áp kết quả V6 cho mã mới trên main.
