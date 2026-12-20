# HƯỚNG DẪN CẤU HÌNH TRUST ROOT, PIN TIMELINE & PHÊ DUYỆT NGUỒN CANONICAL (V1.1)

## 1. Nguyên nhân phát sinh thông báo trên port 8514
Trang **Phê duyệt nguồn canonical** (`ground_truth_studio/canonical_page.py:58-62`) yêu cầu hai biến môi trường do quản trị viên ghim khi khởi động Studio:
- `GT_CANONICAL_REVIEW_POLICY`: đường dẫn tới tệp `canonical_review_policy.json` (liên kết `trust_root_path`, `trust_root_sha256` và 4 tệp native PTS timeline).
- `GT_CANONICAL_REVIEW_POLICY_SHA256`: mã SHA-256 64 ký tự hex của chính tệp policy đó.

## 2. Bằng chứng Native PTS Timeline & AVI SHA-256 Đã Xác minh Sẵn
Cả 4 tệp AVI đã khớp SHA-256 tuyệt đối với `CANONICAL_AVI_DOSSIER.json` và đã trích xuất + kiểm chuẩn Native PTS qua `src.scientific_gate_scope.timeline()`:

| Video ID | Đường dẫn AVI | Số khung / Timebase | AVI SHA-256 | Native Timeline SHA-256 |
|---|---|---:|---|---|
| **POS_07** | `datasets/test_videos/pos/posVideo5.874.avi` | `2406` / `1001/30000` | `dd0461b4fc585efa...` | `c2e87dbb88c93c04...` |
| **POS_08** | `datasets/test_videos/pos/posVideo6.875.avi` | `258` / `1/10` | `94bd37ea4a952fab...` | `f6f945789000614f...` |
| **POS_17** | `datasets/test_videos/pos/testpos06.822.avi` | `201` / `1/10` | `fb28263a6215465a...` | `64256762ac92b359...` |
| **POS_18** | `datasets/test_videos/pos/testpos07.823.avi` | `701` / `1/10` | `f6d26e5c3a955281...` | `02c49c599cfff643...` |

Toàn bộ 4 timeline JSON nằm tại `reports/audits/week6/v1_1_trust_root_canonical_closure/timelines/` và 4 payload chưa ký nằm tại `reports/audits/week6/v1_1_trust_root_canonical_closure/unsigned_payloads/`.

---

## 3. Các Bước Chủ Dự án Thực hiện Trực tiếp (Lưu Khóa Ngoài Repo tại `D:\FireWatch_Keys\`)

### Bước 1 — Khởi tạo Production Trust Root và khóa Ed25519 của Chủ dự án
```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'

# Khởi tạo Trust Root sản xuất (lưu ngoài repo)
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py init-root `
  --output 'D:\FireWatch_Keys\production_trust_root.json' --environment production

# Tạo cặp khóa Ed25519 cho Chủ dự án (private key lưu tại D:\FireWatch_Keys\owner_2026.pem — KHÔNG commit/ZIP)
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py keygen `
  --trust-root 'D:\FireWatch_Keys\production_trust_root.json' `
  --key-id owner_2026 --role project_owner --actor 'le_minh_thien' `
  --private-out 'D:\FireWatch_Keys\owner_2026.pem'
```

### Bước 2 — Tạo Canonical Review Policy và lấy mã pin `GT_CANONICAL_REVIEW_POLICY_SHA256`
```powershell
& '.\.venv\Scripts\python.exe' -B scripts/week6/canonical_policy_tool.py build-policy `
  --trust-root 'D:\FireWatch_Keys\production_trust_root.json' `
  --timelines-dir 'reports/audits/week6/v1_1_trust_root_canonical_closure/timelines' `
  --output 'D:\FireWatch_Keys\canonical_review_policy.json'
```
*(Lệnh trên sẽ in ra `env_GT_CANONICAL_REVIEW_POLICY` và `env_GT_CANONICAL_REVIEW_POLICY_SHA256`.)*

### Bước 3 — Ký Receipt Canonical cho POS_08 (và POS_07, POS_17, POS_18)
```powershell
foreach ($vid in @('POS_07','POS_08','POS_17','POS_18')) {
  & '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py sign `
    --private-key 'D:\FireWatch_Keys\owner_2026.pem' `
    --key-id owner_2026 --role project_owner --actor 'le_minh_thien' `
    --payload "reports/audits/week6/v1_1_trust_root_canonical_closure/unsigned_payloads/${vid}_canonical_receipt_unsigned.json" `
    --output "D:\FireWatch_Keys\${vid}_canonical_receipt_signed.json"
}
```

### Bước 4 — Khởi động lại Studio trên port 8514 với Policy Pin (chỉ thực hiện khi bạn đồng ý restart)
```powershell
$env:GT_CANONICAL_REVIEW_POLICY = 'D:\FireWatch_Keys\canonical_review_policy.json'
$env:GT_CANONICAL_REVIEW_POLICY_SHA256 = (Get-FileHash 'D:\FireWatch_Keys\canonical_review_policy.json' -Algorithm SHA256).Hash.ToLower()
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
```

### Bước 5 — Xác minh Receipt trên Giao diện Web (`http://127.0.0.1:8514`)
1. Đăng nhập bằng `admin_owner`.
2. Vào **Phê duyệt nguồn canonical**, chọn `POS_08` (rồi `POS_07`, `POS_17`, `POS_18`).
3. Thông báo *"Chờ quản trị viên cấu hình pin trust root và timeline..."* sẽ biến mất và hiện khung tải lên **Receipt canonical đã ký**.
4. Tải tệp `D:\FireWatch_Keys\POS_08_canonical_receipt_signed.json` → bấm **Xác minh receipt canonical** → Studio xác nhận *"Receipt hợp lệ cho AVI và timeline đã ghim"*.
5. Sau khi 4 nguồn AVI được xác minh hợp lệ, tiếp tục xử lý chỉnh lý `POS_08 #235` cùng Adjudicator độc lập và cho `reviewer01` hoàn thiện 4 draft positive blind.
