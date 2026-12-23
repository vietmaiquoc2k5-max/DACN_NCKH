# HỒ SƠ CHUẨN BỊ THẨM ĐỊNH CON NGƯỜI (HUMAN REVIEW PREPARATION RECORD)
## Video: VN_NEG_43 | Validation Negative Cohort

- **Dự án:** Nghiên cứu ứng dụng Computer Vision phát hiện và cảnh báo cháy từ camera giám sát
- **Mã video:** `VN_NEG_43`
- **Đường dẫn tệp video:** `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_43.mp4`
- **Tập dữ liệu:** Validation Cohort (12 Candidates)
- **Tệp lưu trữ bằng chứng:** `D:\Validation_Negative_12_Videos\03_Review_Evidence\Human_Review_Worksheet_12_Candidates.csv`
- **Trạng thái Gate hiện tại:** **BLOCKED** (`phase_3_eligible: false`)

---

## 1. Kết Quả Kiểm Tra Kỹ Thuật Độc Lập (Technical Verification)

| Hạng mục kiểm tra | Giá trị thực tế | Đối chiếu Manifest / Chuẩn | Kết luận kỹ thuật |
|:---|:---:|:---:|:---:|
| **Tồn tại tệp vật lý** | Tồn tại | Đường dẫn hợp lệ | **PASS** |
| **Dung lượng tệp** | 9,560,179 bytes | 9,560,179 bytes | **KHỚP 100%** |
| **Mã băm SHA-256** | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | **VERIFIED MATCH** |
| **Độ phân giải** | 1920x1080 (Full HD) | 1920x1080 | **CHUẨN FULL HD** |
| **Tốc độ khung hình (FPS)** | 30.00 fps | 30.0 fps | **CHUẨN NTSC** |
| **Số frame khai báo container** | 1,464 frames | 1,464 frames | **KHỚP** |
| **Số frame giải mã tuần tự** | 1,461 frames | 1,461 - 1,464 frames | **GIẢI MÃ HOÀN TOÀN** |
| **Thời lượng track tính toán** | 48.70 giây | 48.80 giây (1,464 / 30.0) | **HỢP LỆ** |
| **Khả năng giải mã frame** | Đầu: OK | Giữa: OK | Cuối: OK | Không lỗi bitstream | **PASS_DECODE** |

---

## 2. Quan Sát Hỗ Trợ Từ AI / Mô Tả Kỹ Thuật Ban Đầu (AI-Assisted Observations)

> [!NOTE]
> Mục này chỉ là phân tích hỗ trợ thị giác kỹ thuật máy tính, **TUYỆT ĐỐI KHÔNG THAY THẾ CHO QUAN SÁT CỦA CON NGƯỜI**. AI không tự nhận là người đánh giá và không tự kết luận video là Negative.

- **Bối cảnh ghi hình:** Giao lộ đô thị (Urban intersection), ghi nhận luồng xe máy và ô tô lưu thông bình thường.
- **Hiện tượng khói bụi phát hiện bởi thuật toán:**
  - Có bụi đường phát sinh do bánh xe phương tiện chuyển động.
  - Có khói thải từ ống pô xe máy khi tăng tốc, đặc tính tan rất nhanh trong không khí (< 1 giây).
  - Không phát hiện ngọn lửa hở hoặc cột khói bốc cao kéo dài.
- **Mức độ mơ hồ thị giác:** TRUNG BÌNH (do có khói thải xe máy tăng tốc có thể kích hoạt phát hiện giả ở mức khung hình đơn lẻ nếu ngưỡng confidence thấp).

---

## 3. Biểu Mẫu Ghi Nhận Dành Cho Người Thẩm Định (Human Review Intake Form)

Người thẩm định (Human Reviewer) cần xem trực tiếp file video tại `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_43.mp4` và cung cấp đầy đủ các thông tin sau:

```text
================================================================================
BIỂU MẪU THẨM ĐỊNH CON NGƯỜI - VIDEO VN_NEG_43
================================================================================
Video ID: VN_NEG_43
Đường dẫn file: D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_43.mp4
Thời lượng video: 48.80 giây

1. Đã xem hết toàn bộ video? [YES / NO]
   (Xác nhận xem trọn vẹn 48.80 giây)

2. Đã xem liên tục không ngắt quãng / không tua? [YES / NO]
   (Chỉ đánh YES nếu xem liền mạch từ 00:00 đến 00:48.80)

3. Mốc thời gian nghi vấn phát hiện khói/lửa hoặc yếu tố bất thường:
   [Ghi rõ NONE nếu không có, hoặc ghi cụ thể giây: ví dụ '12.5s: khói ống xả']

4. Quan sát yếu tố gây nhiễu môi trường (Visual Clutter):
   [Mô tả chi tiết: bụi đường, khói xe máy, ánh sáng phản chiếu, bóng râm...]

5. Nhận định tổng quan của người thẩm định:
   [Mô tả những gì thực tế nhìn thấy và đánh giá bản chất hiện tượng trong video]

6. Mã số người đánh giá (Reviewer ID):
   [Ví dụ: REVIEWER_01]

7. Thời gian thực hiện đánh giá:
   [Ví dụ: 2026-11-26T14:00:00+07:00]
================================================================================
```

---

## 4. Hướng Dẫn Dành Cho Người Thẩm Định

1. **Mở video trực tiếp:** Sử dụng phần mềm phát video chuẩn (VLC, Windows Media Player) để mở video tại `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_43.mp4`.
2. **Xem ở tốc độ thực (1.0x):** Không tua nhanh hoặc nhảy cóc timeline để bảo đảm tính hợp lệ của trường `continuous_view_verified`.
3. **Quan sát kỹ vùng ống xả xe máy và bụi mặt đường:** Ghi lại chính xác mốc giây nếu có hiện tượng xả khói đột ngột gây nghi vấn.
4. **Không kết luận vội vàng:** Nếu có bất kỳ nghi ngờ nào về khói cháy thật, ghi chú rõ để hội đồng xem xét.
