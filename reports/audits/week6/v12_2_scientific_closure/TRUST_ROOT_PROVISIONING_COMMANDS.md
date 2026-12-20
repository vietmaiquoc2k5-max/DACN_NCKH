# HƯỚNG DẪN CẤP PHÁT KHÓA TRUST ROOT SẢN XUẤT (V12.2)

Công cụ CLI chính thức: `scripts/week6/provision_trust_root.py` (sử dụng Ed25519 từ `cryptography`, tự động từ chối ghi private key vào trong thư mục repository `D:\DACN_NCKH`).

**Quy tắc bảo mật bắt buộc:**
- Toàn bộ private key (`.pem`) lưu tại thư mục ngoài repository (ví dụ `D:\FireWatch_Keys\`), **tuyệt đối không** đưa lên Git hoặc đóng gói vào ZIP.
- Chỉ file công khai `production_trust_root.json` (chỉ chứa public key) và các receipt đã ký mới được dùng để chạy Scientific Gate.

## Bước 1 — Khởi tạo Production Trust Root
```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py init-root `
  --output 'D:\FireWatch_Keys\production_trust_root.json' `
  --environment production
```

## Bước 2 — Tạo & Đăng ký Khóa Công khai theo Từng Vai trò Độc lập
```powershell
# 1. Chủ dự án (project_owner) — ký canonical AVI, DFIRE_CLEAN_V1, exposure
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py keygen `
  --trust-root 'D:\FireWatch_Keys\production_trust_root.json' `
  --key-id owner_2026 --role project_owner --actor 'le_minh_thien' `
  --private-out 'D:\FireWatch_Keys\owner_2026.pem'

# 2. Reviewer A độc lập (reviewer_a)
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py keygen `
  --trust-root 'D:\FireWatch_Keys\production_trust_root.json' `
  --key-id rev_a_2026 --role reviewer_a --actor 'le_minh_thien' `
  --private-out 'D:\FireWatch_Keys\rev_a_2026.pem'

# 3. Reviewer B độc lập (reviewer_b — bắt buộc khác actor với Reviewer A)
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py keygen `
  --trust-root 'D:\FireWatch_Keys\production_trust_root.json' `
  --key-id rev_b_2026 --role reviewer_b --actor 'mai_quoc_viet' `
  --private-out 'D:\FireWatch_Keys\rev_b_2026.pem'

# 4. Adjudicator phân xử bất đồng (bắt buộc khác cả Reviewer A và B)
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py keygen `
  --trust-root 'D:\FireWatch_Keys\production_trust_root.json' `
  --key-id adj_2026 --role adjudicator --actor 'gvhd_nguyen_huu_trung' `
  --private-out 'D:\FireWatch_Keys\adj_2026.pem'

# 5. Người cấp Permit (permit_issuer)
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py keygen `
  --trust-root 'D:\FireWatch_Keys\production_trust_root.json' `
  --key-id permit_2026 --role permit_issuer --actor 'le_minh_thien' `
  --private-out 'D:\FireWatch_Keys\permit_2026.pem'
```

## Bước 3 — Ký Receipt / Permit & Chạy Scientific Gate
```powershell
# Ký một receipt (thêm --permit nếu là Training/Phase 3 permit)
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py sign `
  --private-key 'D:\FireWatch_Keys\owner_2026.pem' `
  --key-id owner_2026 --role project_owner --actor 'le_minh_thien' `
  --payload 'D:\FireWatch_Keys\payload.json' `
  --output 'D:\FireWatch_Keys\signed_receipt.json'

# Chạy Scientific Gate với Trust Root đã cấp phát
& '.\.venv\Scripts\python.exe' -B scripts/validate_week6_gate.py `
  --trust-root 'D:\FireWatch_Keys\production_trust_root.json' `
  --signed-bundle 'D:\FireWatch_Keys\signed_gate_bundle.json' `
  --output-dir 'reports/audits/week6/v12_2_scientific_closure/raw'
```
