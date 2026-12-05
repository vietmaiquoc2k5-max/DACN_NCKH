# MediaMTX Old Key Retirement — Human Confirmation Form

- **Source SHA:** `1fb3ce73b31b7e07bb74cf6663431b2718498f78`
- **Historical Exposed Certificate SHA-256:** `49033b7da0365d4c726520f1895a2b76cacb451e579f027f52395ed0cf97cad6` (`cfb69aac`)
- **Local Workstation Verdict:** `NOT_FOUND_LOCALLY` (see [MEDIAMTX_DEPLOYMENT_INVENTORY.json](MEDIAMTX_DEPLOYMENT_INVENTORY.json))

---

## 1. Scope & Deployment Confirmation (Team / Administrator)

1. **Production / External MediaMTX Hosts:**
   - ☐ `PRODUCTION_NOT_APPLICABLE` — Dự án FireWatch chỉ chạy MediaMTX cục bộ (loopback benchmark/staging), chưa từng triển khai MediaMTX lên máy chủ production hoặc mạng ngoài.
   - ☐ `EXTERNAL_HOSTS_VERIFIED` — Đã kiểm kê toàn bộ máy chủ/container MediaMTX và reverse proxy ngoài máy local; không có máy nào còn dùng khóa/chứng thư `49033b7da0365d4c726520f1895a2b76cacb451e579f027f52395ed0cf97cad6`.

2. **Client Trust & Certificate Pinning:**
   - ☐ Đã xác nhận không có trình duyệt, FFmpeg client, camera relay hoặc dịch vụ nào còn pin/trust chứng thư `49033b7da0365d4c726520f1895a2b76cacb451e579f027f52395ed0cf97cad6`.

3. **Git History Remediation (`cfb69aac`) & Local Untracked `auto.key`/`auto.crt`:**
   - ☐ Giữ nguyên lịch sử Git (chấp nhận rủi ro còn lại sau khi khóa cũ ngừng sử dụng) / ☐ Lên lịch làm sạch lịch sử Git có kiểm soát.
   - ☐ Cho phép xóa các file `auto.key`/`auto.crt` chưa tracked ở local worktrees.

---

## 2. Sign-Off (Do Not Auto-Fill)

- **Reviewer Name & Role:** ___________________________
- **Date (UTC):** ___________________________
- **Final Decision:** ☐ `OLD_KEY_USAGE_DISABLED` ☐ `PRODUCTION_NOT_APPLICABLE` ☐ `ACTION_REQUIRED`
- **Notes / External Evidence Path:** ___________________________

