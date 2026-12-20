# HƯỚNG DẪN CẤP TÀI KHOẢN ADMIN / ADJUDICATOR & ĐĂNG NHẬP STUDIO (V1.0)

Database production hiện tại: `D:\week4_private_human_review\ground_truth_studio.sqlite3`
- Tài khoản hiện có: `reviewer01` (`annotator_01`, `person_id=MAI_PERSON_01`) và `reviewer02` (`annotator_02`, `person_id=123456789012`).
- Chưa có tài khoản `admin` hoặc `adjudicator`. Hệ thống **cấm** dùng trùng `person_id` của reviewer để đảm bảo độc lập và yêu cầu mật khẩu ≥ 12 ký tự (nhập ẩn qua terminal, không hardcode).

## Bước 1 — Sao lưu an toàn database production trước khi tạo tài khoản
```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m ground_truth_studio.admin backup-db
```

## Bước 2 — Tạo tài khoản Admin (nhập mật khẩu trực tiếp >= 12 ký tự)
```powershell
& '.\.venv\Scripts\python.exe' -B -m ground_truth_studio.admin create-account `
  --reviewer-id admin_owner `
  --person-id 'OWNER_ADMIN_2026' `
  --role admin `
  --identity-evidence 'PROJECT_OWNER_VERIFIED_2026'
```

## Bước 3 — Tạo tài khoản Adjudicator (dành cho người phân xử độc lập thực tế, khác person_id với 2 reviewer)
```powershell
& '.\.venv\Scripts\python.exe' -B -m ground_truth_studio.admin create-account `
  --reviewer-id adjudicator_01 `
  --person-id 'INDEPENDENT_ADJUDICATOR_2026' `
  --role adjudicator `
  --identity-evidence 'INDEPENDENT_ADJUDICATOR_VERIFIED_2026'
```

## Bước 4 — Xác nhận danh sách tài khoản (không hiển thị mật khẩu)
```powershell
& '.\.venv\Scripts\python.exe' -B -m ground_truth_studio.admin list-accounts
```

## Bước 5 — Khởi động Ground Truth Studio trên port 8514 & Đăng nhập
```powershell
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
```
1. Mở trình duyệt: **http://127.0.0.1:8514**
2. Đăng nhập bằng tài khoản `admin_owner` vừa tạo.
3. Trong thanh bên **Điều hướng**, chọn **Theo dõi chỉnh lý POS_08** để xem trọn vẹn Yêu cầu `#235` của `reviewer02`, hai bản khóa `FIRE`/`SMOKE` Revision 2, SHA-256 `94bd37ea...`, lý do chỉnh lý và lịch sử audit.
4. Chọn **Phê duyệt nguồn canonical** để đối chiếu 4 AVI (`POS_07, POS_08, POS_17, POS_18`), tải hồ sơ và xác minh receipt Ed25519 đã ký.
