# HUMAN ACTIONS REMAINING ONLY — ADMIN & ADJUDICATOR PROVISIONING V1.0

1. **Cấp tài khoản `admin` (và `adjudicator` độc lập nếu đã chỉ định người thật):** Chạy Bước 1–4 trong `STUDIO_LOGIN_RUNBOOK.md` (nhập mật khẩu thực ≥ 12 ký tự trực tiếp trên terminal; agent không tự tạo danh tính hay mật khẩu).
2. **Đăng nhập thực tế vào http://127.0.0.1:8514** bằng `admin_owner`, mở **Theo dõi chỉnh lý POS_08** và **Phê duyệt nguồn canonical**.
3. **Ký duyệt 4 nguồn AVI canonical (`POS_07, POS_08, POS_17, POS_18`)** bằng khóa Ed25519 của chủ dự án (`scripts/week6/provision_trust_root.py`), sau đó để `reviewer01` hoàn thiện 4 draft positive blind.
4. **Phân xử 5 video âm tính bất đồng (`VN_NEG_42, 43, 50, 52, 53`)** bởi tài khoản `adjudicator` độc lập sau khi đủ bằng chứng độc lập, hoàn tất draft `VN_NEG_46`, và thu bổ sung đủ `18.000 s` negative exposure sạch.
5. **Ký duyệt độc lập `M0_PTS_APPROVAL_LEDGER.csv`** và xác minh ≥ 50 lỗi FP/FN.
