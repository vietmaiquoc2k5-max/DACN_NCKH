# Task G — Chính sách đề xuất cho 27 ảnh Test D-Fire (`TEST27_POLICY_DECISION.md`)

- **Source Commit:** `a6d94e4850a2b7b98f7b62ae86b2fe81dfd2e102` (đối chiếu từ `bb707205:reports/audits/week6/v9_2_5_final_closure/TEST_27_SOURCE_INVENTORY.csv`)
- **Trạng thái Task G:** `PASS` (đã hoàn tất kiểm kê provenance, phân loại mức độ lỗi và lập 3 phương án quyết định cho chủ dự án; giữ khóa 100% chỉ đọc, `0` sửa đổi nhãn Test).

## 1. Kiểm kê & Phân loại 27 ảnh Test (`TEST_LOCKED_READ_ONLY`)

- **Phạm vi:** `27 / 27` ảnh thuộc split `test` (`datasets/dfire/test/images/*`), `100%` `PIN_MATCH` cả ảnh và nhãn theo SHA-256 trong `STRICT_CANDIDATE_MANIFEST.csv`.
- **Phân loại lỗi hình học (không có lỗi diện tích ≤ 0, không trùng bbox, không sai class 0/1):**
  - **Nhóm A — Sai số biểu diễn dấu phẩy động (`8` ảnh, `WITHIN_DECIMAL_AND_PIXEL_BOUNDS`):** Vượt biên cực nhỏ `2.56e-16` đến `1.28e-13` px (`AoF07939`, `PublicDataset01322`, `WEB10742`, `WEB10748`, `WEB10858`, `WEB10918`, `WEB10942`, `WEB11802`). Về mặt hình học thực tế bằng 0 px, chỉ là sai số biểu diễn nhị phân.
  - **Nhóm B — Vượt biên hình học thực (`19` ảnh, `OUTSIDE_ROUNDING_BOUND`):** Vượt biên từ `1.0` px đến `11.0` px (`WEB11602`: `11.0 px`, `WEB10778`: `9.0 px`, `WEB10777`: `6.0 px`, `WEB10807`: `5.0 px` trên 3 bbox, `WEB10755`/`WEB11620`: `4.0 px`, v.v.).

## 2. Tác động đến tính độc lập của tập Test

- **Rủi ro:** Nếu sửa nhãn Test cùng người xây mô hình hoặc nhìn kết quả dự đoán mô hình sẽ gây **Test leakage** và mất khả năng so sánh với benchmark lịch sử D-Fire gốc (`2.153` ảnh). Ngược lại, giữ nguyên `19` ảnh vượt biên có thể khiến dataloader cắt/bỏ bbox tùy phiên bản Ultralytics.

## 3. Phương án đề xuất để chủ dự án chọn & ký duyệt

| Phương án | Mô tả | Ưu điểm | Điều kiện bắt buộc |
| --- | --- | --- | --- |
| **PA1 (Khuyến nghị cho báo cáo chuẩn NCKH)** | **Giữ nguyên 100% tập Test gốc bất biến** (`2.153` ảnh) cho mọi báo cáo chính thức; công bố phụ lục ghi rõ 27 ảnh có biên vượt (`8` sai số float + `19` vượt 1–11 px). | Bảo toàn 100% tính so sánh với D-Fire công bố và zero leakage. | Chỉ cần chủ dự án ký xác nhận giữ Test gốc bất biến. |
| **PA2 (Song song có phiên bản)** | Giữ Test gốc cho báo cáo chính **và** tạo phiên bản song song `dfire_test_clean_v1` (chỉ áp dụng clipping độc lập cho 27 ảnh) làm phân tích độ nhạy (sensitivity check) sau khi đã khóa model & Operating Point trên Validation. | Đo được chính xác ảnh hưởng của 27 ảnh tới mAP@0.5 mà không làm hỏng chuẩn gốc. | Phải tách người thẩm định Test độc lập, blind hoàn toàn với model, khóa OP trước khi chạy. |
| **PA3 (Không khuyến nghị)** | Loại bỏ 27 ảnh khỏi Test. | Giảm mẫu Test xuống `2.126` ảnh, lệch chuẩn so sánh D-Fire gốc. | Không đề xuất trừ khi có lỗi bản quyền nguồn. |

**Quyết định cần chủ dự án ký duyệt:** Chọn **PA1** hoặc **PA2** trước khi đánh giá tập Test cuối cùng. Hiện tại toàn bộ 27 ảnh giữ khóa `TEST_LOCKED_READ_ONLY`.
