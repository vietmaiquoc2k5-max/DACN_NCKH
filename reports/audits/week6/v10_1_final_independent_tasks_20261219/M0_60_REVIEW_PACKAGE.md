# Nhiệm vụ 2 — Gói Chuẩn bị Kiểm định 60 Ứng viên Lỗi M0

- **Source SHA:** `81e79760f15972d6b1129121cfd2b03bdfcd523f`
- **Trạng thái Nhiệm vụ 2:** `PASS` (kỹ thuật chuẩn bị xong 60/60 ứng viên; chưa tự phê duyệt ledger PTS và chưa tự xác nhận FP/FN: `0/50` verified).

## 1. Cấu trúc 60 ứng viên lỗi hiện có

| Nhóm | Số ca | Trạng thái kỹ thuật | Artifact đối chiếu |
| --- | :---: | --- | --- |
| **Ready (`NO_HOLD`)** | `22` | Khớp SHA-256 ảnh + video, đã có clip ngữ cảnh cục bộ (`firewatch-m0-blind-context-*`) | `reports/audits/week6/v10_parallel_blocker_closure_20261219/ERROR_CATALOG_REVIEW_QUEUE.csv` |
| **PTS Reconciled (`HOLD_PTS`)** | `38` | `100% TECHNICALLY_RECONCILED` (lệch đúng 1 frame stream start, khớp Y-plane FFmpeg & JPEG OpenCV, `verified_distinct_neighbor=True`) | **`M0_PTS_LEDGER_V1_PROPOSAL.json`** (38 dòng, `PENDING_INDEPENDENT_APPROVAL`) |
| **Tổng cộng** | **`60`** | Đủ ngưỡng `≥ 50` lỗi MT6 ngay sau khi phê duyệt ledger PTS + human semantic review | `0/50` human-verified (fail-closed) |

> Lưu ý: `ERR_044` (`VN_NEG_07`, draft rev 3) có timestamp gốc `42.000s` → native PTS đề xuất `42.040s` (`delta = +512 ticks @ 1/12800`); sau khi duyệt ledger cần tác giả kiểm lại ngữ cảnh rev 3 theo luồng bình thường. 19 ca thuộc `test` (`VN_NEG_04`) chỉ dùng để kiểm toán (`TEST_AUDIT_ONLY_NO_TUNING`), tuyệt đối không dùng để tuning ngưỡng.

## 2. Lệnh PowerShell mở Annotation Studio để kiểm định 60 ứng viên lỗi

```powershell
Set-Location D:\DACN_NCKH
.\.venv\Scripts\python.exe -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
```

- Đăng nhập tài khoản reviewer → chọn mục **Error Catalog Review** trên thanh điều hướng bên trái.
- Reviewer blind chỉ nhìn nguồn video, frame và PTS từ hàng đợi (không lộ dự đoán, confidence hay quyết định của reviewer khác).
- Phân loại ngữ nghĩa theo taxonomy chuẩn (`FP` / `FN` / `Localization` / `Classification` / `Temporal` / `Environmental` / `Source or Timestamp`).

## 3. Phiếu phê duyệt Ledger PTS v1 (Dành cho người phê duyệt độc lập)

- [ ] Tôi đã đối chiếu `M0_PTS_LEDGER_V1_PROPOSAL.json` (`38` ca `TECHNICALLY_RECONCILED`) và chấp thuận xuất bản ledger PTS có phiên bản để mở khóa 38 ca vào hàng đợi human review.
- Người phê duyệt: `___________________` · Ngày: `____-__-__`
