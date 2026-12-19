# Nhiệm vụ 3 — Gói Phê duyệt Nguồn AVI Canonical & Đơn giản hóa GT Còn thiếu

- **Source SHA:** `81e79760f15972d6b1129121cfd2b03bdfcd523f`
- **Nguồn đối chiếu:** `reports/audits/week6/v10_parallel_blocker_closure_20261219/HUMAN_REVIEW_REMAINING.csv` (`18` dòng).
- **Nguyên tắc:** Tái sử dụng toàn bộ phiên `SUBMITTED` hiện có, **không** yêu cầu kiểm định lại toàn bộ video, **không** tự tạo chữ ký/attestation hay Ground Truth.

## 1. Phiếu phê duyệt nguồn AVI Canonical (4 video dương tính Validation)

| Video ID | Event IDs | Đường dẫn AVI (`NORMAL_EOF`) | SHA-256 AVI | Thời lượng AVI vs. MP4 | Bản khóa B tái sử dụng |
| --- | --- | --- | --- | --- | --- |
| `POS_07` | `VAL_POS_07_FIRE` (`0.1–80.28s`) | `datasets/test_videos/pos/posVideo5.874.avi` | `dd0461b4fc585efa27c7dd632b642a93cfbddced1acb25a6c3462618aa188454` | AVI `80.2802s` vs. MP4 `73.88s` | Rev 2 `SUBMITTED` (current head, PTS khớp) |
| `POS_08` | `VAL_POS_08_FIRE` (`0.4–25.8s`), `VAL_POS_08_SMOKE` (`8.8–25.8s`) | `datasets/test_videos/pos/posVideo6.875.avi` | `94bd37ea4a952fab0d76028c199607d0f42c2b58df312ab53bea5954599e7912` | AVI `25.80s` vs. MP4 `10.71s` | Xem hồ sơ riêng `POS_08_AMENDMENT_BRIEF.md` |
| `POS_17` | `VAL_POS_17_SMOKE` (`0.4–20.1s`) | `datasets/test_videos/pos/testpos06.822.avi` | `fb28263a6215465aaa617ddc52e4f08d498f37dcbc7a80687282f0722fa4975b` | AVI `20.10s` vs. MP4 `1500.44s` | Rev 2 `SUBMITTED` (current head, PTS khớp) |
| `POS_18` | `VAL_POS_18_SMOKE` (`11.2–70.1s`) | `datasets/test_videos/pos/testpos07.823.avi` | `f6d26e5c3a9552819590ece4e9acd1c7d160e6ab66ec3985d8999390b7d41c4f` | AVI `70.10s` vs. MP4 `4425.00s` | Rev 2 `SUBMITTED` (current head, PTS khớp) |

- [ ] **Chủ dự án phê duyệt:** Chọn 4 tệp **AVI** trên làm nguồn canonical Validation Positive và xác nhận quyền sử dụng.
- Người phê duyệt: `___________________` · Ngày: `____-__-__`

## 2. Thao tác tối thiểu trên Annotation Studio (Không review lại từ đầu)

```powershell
Set-Location D:\DACN_NCKH
.\.venv\Scripts\python.exe -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
```

1. **Positive (4 video):** Sau khi chủ dự án ký duyệt AVI canonical, chỉ **Reviewer A** mở trang **Positive Review** để hoàn tất & Submit 4 video `POS_07/08/17/18` (tái sử dụng bản khóa Reviewer B).
2. **Negative `NORMAL_EOF` đã đồng thuận (2 video: `VN_NEG_03`, `VN_NEG_51` — `102,58s`):** **Không cần review lại**; chỉ tích hợp trust root & chữ ký attestation.
3. **Negative `NORMAL_EOF` bất đồng A vs. B (5 video: `VN_NEG_42`, `VN_NEG_43`, `VN_NEG_50`, `VN_NEG_52`, `VN_NEG_53` — `662,42s`):** Chỉ **Adjudicator** mở trang **Adjudication** để phân xử 2 bản `SUBMITTED` có sẵn (không review lại).
4. **Negative `VN_NEG_46` (`432,36s`):** Chỉ **Reviewer B** mở trang **Negative Review** chốt/Submit bản `DRAFT` (rev 0) rồi chuyển Adjudicator nếu còn lệch.
5. **5 video lỗi kỹ thuật (`VN_NEG_44/45/47/48/49`):** Chủ dự án quyết định thay nguồn sạch qua trang **Tiếp nhận video âm tính** hoặc cách ly (quarantine).
