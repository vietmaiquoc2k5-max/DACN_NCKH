# MediaMTX Old Key Retirement — Human Confirmation Form

- **Source SHA (Audit):** `1fb3ce73b31b7e07bb74cf6663431b2718498f78` (`Document Head`: `521d01fd31aff0b028dda9fa3e3cf4365065d1bf`)
- **Historical Exposed Certificate SHA-256:** `49033b7da0365d4c726520f1895a2b76cacb451e579f027f52395ed0cf97cad6` (`cfb69aac`)
- **Production Scope:** `PRODUCTION_NOT_APPLICABLE` (`USER_CONFIRMED` by project manager)
- **Local Workstation Verdict:** `NOT_FOUND_LOCALLY` (see [MEDIAMTX_DEPLOYMENT_INVENTORY.json](MEDIAMTX_DEPLOYMENT_INVENTORY.json))
- **Other Team Personal Machines:** `UNVERIFIED_EXTERNAL_LOCAL_MACHINES`

---

## 1. Scope & Deployment Confirmation (Project Manager Confirmed + Teammate Checklist)

1. **Production / External MediaMTX Hosts (`USER_CONFIRMED`):**
   - [x] `PRODUCTION_NOT_APPLICABLE` — Dự án FireWatch chỉ chạy MediaMTX cục bộ (loopback benchmark/staging), chưa từng triển khai MediaMTX lên VPS, server production hoặc hệ thống bên ngoài.

2. **Checklist ngắn cho thành viên còn lại kiểm tra máy cá nhân (nếu từng chạy MediaMTX):**
   ```powershell
   # 1) Kiểm tra tiến trình MediaMTX đang chạy & cổng RTSP/RTSPS
   Get-Process mediamtx -ErrorAction SilentlyContinue
   Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalPort -in @(8554,8322,8888,8889,9997) }
   # 2) Đối chiếu mọi file auto.crt / .crt cục bộ với fingerprint lịch sử 49033b7d...
   Get-ChildItem -Filter "*.crt" -Recurse -ErrorAction SilentlyContinue | ForEach-Object { $c=New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($_.FullName); $s=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($c.RawData)).Replace('-','').ToLower(); "$($_.FullName): $s (match=$($s -eq '49033b7da0365d4c726520f1895a2b76cacb451e579f027f52395ed0cf97cad6'))" }
   # 3) Kiểm tra Windows Certificate Store không có chứng thư cũ
   # 4) Xóa auto.key / auto.crt không dùng hoặc giới hạn ACL nếu giữ lại
   ```

3. **Git History Remediation (`cfb69aac`) & Local Untracked `auto.key`/`auto.crt` (`COMPLETED`):**
   - ☐ Giữ nguyên lịch sử Git (chấp nhận rủi ro còn lại sau khi khóa cũ ngừng sử dụng) / ☐ Lên lịch làm sạch lịch sử Git có kiểm soát.
   - [x] Đã xóa an toàn 6 file `auto.key`/`auto.crt` chưa tracked ở local worktrees (`week8_closure`, `week8_rc`, `week8_final`) theo phê duyệt của người quản lý dự án ([MEDIAMTX_LOCAL_KEY_CLEANUP_RECEIPT.json](MEDIAMTX_LOCAL_KEY_CLEANUP_RECEIPT.json)).

---

## 2. Sign-Off (Do Not Auto-Fill)

- **Reviewer Name & Role:** ___________________________
- **Date (UTC):** ___________________________
- **Final Decision:** ☐ `OLD_KEY_USAGE_DISABLED` ☐ `PRODUCTION_NOT_APPLICABLE` ☐ `ACTION_REQUIRED`
- **Notes / External Evidence Path:** ___________________________

