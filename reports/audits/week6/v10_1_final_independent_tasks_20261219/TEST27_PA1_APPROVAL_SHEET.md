# Nhiệm vụ 4 — Phiếu Phê duyệt Chính sách PA1 cho 27 Ảnh Test (`TEST27_PA1_APPROVAL_SHEET.md`)

- **Source SHA:** `81e79760f15972d6b1129121cfd2b03bdfcd523f`
- **Bằng chứng kiểm tra dataloader chỉ đọc:** `raw/TEST27_DATALOADER_CHECK.json` (chạy `ultralytics.data.utils.verify_image_label` trực tiếp trên 27 cặp ảnh/nhãn Test, xác minh `all_label_sha256_unchanged = true`, `0` thay đổi nhãn hay split).

## 1. Kết quả kiểm tra hành vi Dataloader Ultralytics trên 27 ảnh Test

| Chỉ số | Giá trị đo thực tế | Kết luận |
| --- | :---: | --- |
| Số ảnh Test kiểm tra | `27 / 27` | 100% khớp SHA-256 pin |
| Tổng số bbox gốc trong 27 file nhãn | `103` | — |
| Tổng số bbox Ultralytics parse thành công | **`103 / 103`** | **0 bbox bị loại bỏ** |
| Số ảnh bị gắn cờ corrupt (`nc`) | **`0 / 27`** | Không lỗi đọc / không bỏ ảnh |
| Phân nhóm sai số biên | `8` sai số float (`≤ 1.28e-13 px`) + `19` vượt biên `1–11 px` | Đều được dataloader xử lý an toàn không crash |

## 2. Phiếu Phê duyệt PA1 (Khuyến nghị)

- **Nội dung PA1:** Giữ nguyên **100% bất biến 2.153 ảnh và nhãn Test D-Fire gốc** (`TEST_LOCKED_READ_ONLY`), không sửa nhãn, không loại 27 ảnh khỏi Test, không chuyển split, và ghi rõ phụ lục về 27 ảnh vượt biên khi công bố báo cáo/bài báo.
- [ ] **ĐỒNG Ý PA1:** Giữ nguyên 2.153 ảnh Test gốc bất biến.
- [ ] **CHỌN PA2 (tùy chọn):** Giữ Test gốc cho báo cáo chính và cho phép tạo thêm bản song song `dfire_test_clean_v1` cho phân tích độ nhạy sau khi đã khóa model & Operating Point trên Validation.
- Chủ dự án ký duyệt: `___________________` · Ngày: `____-__-__`
