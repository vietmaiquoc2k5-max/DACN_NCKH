# BÁO CÁO PROVISIONING ADMIN & ADJUDICATOR — FIREWATCH WEEK 6 (V1.0)

- **Thời điểm tạo (UTC):** `2026-12-20T05:27:08.876562+00:00`
- **Branch:** `week6/technical-closure-20261208` | **Baseline HEAD:** `cad49fbc1573848607e366bf774b6eb0fa46cccd`
- **Database production:** `D:\week4_private_human_review\ground_truth_studio.sqlite3` (`PRAGMA integrity_check = ok`, KHÔNG bị sửa đổi hoặc reset bởi agent)

## Trả lời 10 Câu hỏi Bắt buộc (Mục 15)

1. **Nguyên nhân thực tế của blocker:** Database production `ground_truth_studio.sqlite3` hiện chỉ có 2 tài khoản (`reviewer01` role `annotator_01` và `reviewer02` role `annotator_02`). Cơ chế CLI provisioning (`ground_truth_studio/admin.py`) đã tồn tại nhưng chưa từng được chủ dự án chạy tương tác để tạo tài khoản `admin` và `adjudicator` (không có mật khẩu mặc định hay danh tính giả theo đúng yêu cầu bảo mật).
2. **Đã sửa những file nào:**
   - `ground_truth_studio/remediation_workflows.py`: bổ sung trường truy xuất đầy đủ cho `pending_pos08_amendments()` (`request_id`, `actor`, `ref`, `video_source`, `locked_revisions_detail`, `audit_history`).
   - `ground_truth_studio/app.py`: nâng cấp hiển thị có cấu trúc cho trang **Theo dõi chỉnh lý POS_08** (hiển thị cả hai bản khóa `FIRE`/`SMOKE`, Native PTS, SHA-256, lý do chỉnh lý và lịch sử audit; chỉ đọc, không tự sửa GT).
   - `ground_truth_studio/admin.py`: bổ sung `list-accounts` (chỉ đọc metadata không nhạy cảm) và `backup-db` (sao lưu an toàn SQLite trước khi cấp tài khoản).
   - `tests/test_week6_admin_adjudicator_provisioning.py`: bộ kiểm thử độc lập phủ đủ 22 test bắt buộc (`AUTH-01..09`, `POS08-01..05`, `SOURCE-01..03`, `ADJ-01..02`, `DB-01..02`, `GATE-01`).
3. **Admin đã đăng nhập được chưa:** `IMPLEMENTED & TESTED` trên fixture cách ly (`AUTH-01` PASS); trên production DB là **`HUMAN_ACTION_REQUIRED`** vì cần chủ dự án trực tiếp chạy Bước 1–2 trong `STUDIO_LOGIN_RUNBOOK.md` để nhập mật khẩu thật ≥ 12 ký tự (agent không tự tạo mật khẩu/danh tính).
4. **Adjudicator đã được cấp quyền hợp lệ chưa:** `IMPLEMENTED & TESTED` (`AUTH-02`, `AUTH-09`, `ADJ-01`, `ADJ-02` PASS); trên production DB là **`HUMAN_ACTION_REQUIRED`** (cần người phân xử độc lập có `person_id` riêng chạy Bước 3).
5. **POS_08 amendment đã hiển thị chưa:** **`VERIFIED` trong production DB** (`audit_log.id = 235`, `actor = reviewer02`, `created_at = 2026-12-20T05:01:19.216440+00:00`, bảo toàn nguyên vẹn 2 bản khóa Revision 2 `FIRE` & `SMOKE`) và giao diện **Theo dõi chỉnh lý POS_08** đã được nâng cấp & kiểm chứng (`POS08-01..05` PASS).
6. **Database có được bảo toàn không:** **CÓ 100%** (`12 DRAFT`, `32 SUBMITTED`, `235` dòng `audit_log`, `integrity_check = ok`, `database_modified_by_agent = false`).
7. **Test nào đã chạy và exit code:**
   - Targeted (`AUTH/POS08/SOURCE/ADJ/DB/GATE` + Studio UI + Remediation + V12.6 + Trust Verifier): **`49 passed in 114.34s (0:01:54)`**, `exit = 0` (`TARGETED_TEST.log`).
   - Full Regression: **`1367 passed, 15 skipped, 1 warning, 83 subtests passed in 383.84s (0:06:23)`**, `exit = 0` (`FULL_REGRESSION.log`).
8. **Người dùng cần bấm nút / chạy lệnh nào tiếp theo:** Chạy Bước 1–5 trong `STUDIO_LOGIN_RUNBOOK.md` (sao lưu DB → tạo tài khoản `admin_owner` → mở `http://127.0.0.1:8514` → đăng nhập → mở **Theo dõi chỉnh lý POS_08** và **Phê duyệt nguồn canonical**).
9. **Còn blocker nào cần người thật xử lý:** Cấp tài khoản Admin/Adjudicator thật, ký duyệt 4 AVI canonical & Ed25519 Trust Root, hoàn tất Positive/Negative Review độc lập + Adjudication + thu đủ 18.000s exposure, và ký `M0_PTS_APPROVAL_LEDGER.csv` cho ≥ 50 lỗi FP/FN.
10. **Commit SHA và bằng chứng:** Baseline `cad49fbc1573848607e366bf774b6eb0fa46cccd` (chưa auto-commit thay đổi mới); toàn bộ bằng chứng đóng gói tại `D:\DACN_NCKH\week6_admin_adjudicator_closure_evidence.zip` và `reports/audits/week6/v1_0_admin_adjudicator_provisioning/`.
