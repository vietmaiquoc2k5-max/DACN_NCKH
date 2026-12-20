# HỒ SƠ PHÊ DUYỆT TẬP TRUNG `DFIRE_CLEAN_V1` (V12.2)

- **Manifest SHA-256:** `c246458a7bf274b1c55ba06f578ef2125009e66d688b604e3f384045286ab3c2`
- **Thành viên Strict đã materialize & Loader Preflight PASS (`0 corrupt`):** `12983` ảnh (`{'test': 2153, 'train': 9037, 'val': 1793}`), `19.589` bounding boxes.
- **Bảo toàn tuyệt đối:** 95 quyết định Rounding, 149 quyết định Geometry, 27 ảnh Test khóa bất biến PA1 (không mở lại).

## Đối chiếu Thực tế 9.060 Dòng `HUMAN_REVIEW_REQUIRED` Lịch sử vs Strict Manifest

| Hạng mục đối chiếu | Số lượng thực tế |
|---|---:|
| Tổng số dòng trong `DFIRE_UNRESOLVED_SOURCE_GROUPS.csv` (V9 lịch sử) | **9060** |
| Số dòng thực sự **CÒN NẰM TRONG** Strict Manifest (`12.983` ảnh) | **1743** (`{'test': 991, 'train': 598, 'val': 154}`) |
| Số dòng **ĐÃ BỊ LOẠI / CÁCH LY NGOÀI** Strict Manifest | **7317** |
| Nhóm Near-Duplicate đang giữ Quarantine (`NEAR_QUARANTINE_QUEUE.csv`) | **653 nhóm** (`653` dòng) |

## Nội dung Chủ dự án cần Ký duyệt Tập trung (Theo Nhóm, Không Review Từng Ảnh)
1. **Duy trì Quarantine 653 nhóm near-duplicate:** Giữ nguyên toàn bộ hàng đợi cách ly, không đưa trở lại Train/Val/Test.
2. **Phạm vi nguồn vật lý (`1743` mẫu nằm trong strict):** Xác nhận phê duyệt sử dụng nội bộ trong phạm vi đề tài NCKH (tập D-Fire công bố CC0 cho phần collection, không tái phân phối ảnh nguồn ngoài phạm vi quyền).
3. **Khóa Strict Manifest `c246458a7bf274b1c55ba06f578ef2125009e66d688b604e3f384045286ab3c2`** làm dataset huấn luyện chính thức.
4. **Cấp Training Permit riêng** qua `scripts/week6/provision_trust_root.py sign --permit` sau khi ký mục 1–3.
