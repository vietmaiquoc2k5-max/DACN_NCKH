# BÁO CÁO TỔNG HỢP: CHUẨN BỊ HỒ SƠ HUMAN REVIEW CHO 7 VIDEO COHORT 12
## Dự Án Nghiên Cứu Computer Vision Phát Hiện Cháy FireWatch
### Mã tài liệu: REPORT_7_VIDEOS_PREPARATION_01

- **Thời điểm lập báo cáo:** 2026-11-28T00:35:00+07:00
- **Dự án:** `D:\DACN_NCKH`
- **Thư mục video chính thức:** `D:\Validation_Negative_12_Videos\01_Candidates_12\`
- **Thư mục bằng chứng:** `D:\Validation_Negative_12_Videos\03_Review_Evidence\`
- **Trạng thái thực hiện:** **HOÀN THÀNH CHUẨN BỊ 7/7 HỒ SƠ / SẴN SÀNG CHO CON NGƯỜI ĐÁNH GIÁ**

---

## 1. Danh Sách 7 Video Được Chuẩn Bị Hồ Sơ

| STT | Video ID | Độ phân giải | FPS | Dung lượng | SHA-256 đối soát Manifest | Thời lượng container | Thời lượng bitstream | Khung hình (Khai báo / Giải mã) | Chênh lệch padding | Kết quả decode |
|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **`VN_NEG_46`** | 1920x1080 | 25.00 | 212,990,089 B | **PASS (Khớp 100%)** | 432.48s (07:12.48) | 432.36s (07:12.36) | 10,812 / 10,809 | 3 frames | **PASS (Hoàn tất)** |
| 2 | **`VN_NEG_47`** | 960x720 | 30.00 | 438,220,610 B | **PASS (Khớp 100%)** | 3286.97s (54:46.97) | 3286.77s (54:46.77) | 98,609 / 98,603 | 6 frames | **PASS (Hoàn tất)** |
| 3 | **`VN_NEG_49`** | 1920x1080 | 25.00 | 18,447,363 B | **PASS (Khớp 100%)** | 53.04s (00:53.04) | 52.96s (00:52.96) | 1,326 / 1,324 | 2 frames | **PASS (Hoàn tất)** |
| 4 | **`VN_NEG_50`** | 1280x720 | 25.00 | 21,542,566 B | **PASS (Khớp 100%)** | 132.32s (02:12.32) | 132.20s (02:12.20) | 3,308 / 3,305 | 3 frames | **PASS (Hoàn tất)** |
| 5 | **`VN_NEG_51`** | 1920x1080 | 25.00 | 11,846,562 B | **PASS (Khớp 100%)** | 67.60s (01:07.60) | 67.48s (01:07.48) | 1,690 / 1,687 | 3 frames | **PASS (Hoàn tất)** |
| 6 | **`VN_NEG_52`** | 1920x1080 | 25.00 | 17,710,352 B | **PASS (Khớp 100%)** | 85.04s (01:25.04) | 84.92s (01:24.92) | 2,126 / 2,123 | 3 frames | **PASS (Hoàn tất)** |
| 7 | **`VN_NEG_53`** | 1920x1080 | 25.00 | 15,985,721 B | **PASS (Khớp 100%)** | 75.20s (01:15.20) | 75.08s (01:15.08) | 1,880 / 1,877 | 3 frames | **PASS (Hoàn tất)** |

---

## 2. Tổng Hợp Thời Lượng 7 Video Chưa Xử Lý

- **Tổng thời lượng container 7 video (theo Worksheet):**
  $$432.48 + 3,286.97 + 53.04 + 132.32 + 67.60 + 85.04 + 75.20 = \mathbf{4,132.65	ext{ giây}} \quad (1.14796	ext{ giờ})$$
- **Tổng thời lượng bitstream 7 video (theo Manifest):**
  $$432.36 + 3,286.77 + 52.96 + 132.20 + 67.48 + 84.92 + 75.08 = \mathbf{4,131.77	ext{ giây}} \quad (1.14771	ext{ giờ})$$
- **Tổng thời lượng toàn bộ 12 video cohort:** **`5,048.23 giây`** ($1.4023	ext{ giờ}$).

---

## 3. Đường Dẫn Hồ Sơ Kỹ Thuật Đã Thiết Lập Cho Từng Video

| Video ID | Thư mục Preview & Frames | Contact Sheet | Video Preview | Biểu mẫu Human Review Form | Báo cáo Audit & Preview |
|:---|:---|:---|:---|:---|:---|
| **VN_NEG_46** | `03_Review_Evidence\VN_NEG_46_PREVIEW\` | [contact_sheet.jpg](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_46_PREVIEW/contact_sheet.jpg) | [VN_NEG_46_PREVIEW.mp4](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_46_PREVIEW/VN_NEG_46_PREVIEW.mp4) | [VN_NEG_46_HUMAN_REVIEW_FORM.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_46_HUMAN_REVIEW_FORM.md) | [Audit](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_46_TECHNICAL_AUDIT.md) / [Preview](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_46_PREVIEW_REPORT.md) |
| **VN_NEG_47** | `03_Review_Evidence\VN_NEG_47_PREVIEW\` | [contact_sheet.jpg](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_47_PREVIEW/contact_sheet.jpg) | [VN_NEG_47_PREVIEW.mp4](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_47_PREVIEW/VN_NEG_47_PREVIEW.mp4) | [VN_NEG_47_HUMAN_REVIEW_FORM.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_47_HUMAN_REVIEW_FORM.md) | [Audit](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_47_TECHNICAL_AUDIT.md) / [Preview](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_47_PREVIEW_REPORT.md) |
| **VN_NEG_49** | `03_Review_Evidence\VN_NEG_49_PREVIEW\` | [contact_sheet.jpg](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_49_PREVIEW/contact_sheet.jpg) | [VN_NEG_49_PREVIEW.mp4](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_49_PREVIEW/VN_NEG_49_PREVIEW.mp4) | [VN_NEG_49_HUMAN_REVIEW_FORM.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_49_HUMAN_REVIEW_FORM.md) | [Audit](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_49_TECHNICAL_AUDIT.md) / [Preview](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_49_PREVIEW_REPORT.md) |
| **VN_NEG_50** | `03_Review_Evidence\VN_NEG_50_PREVIEW\` | [contact_sheet.jpg](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_50_PREVIEW/contact_sheet.jpg) | [VN_NEG_50_PREVIEW.mp4](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_50_PREVIEW/VN_NEG_50_PREVIEW.mp4) | [VN_NEG_50_HUMAN_REVIEW_FORM.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_50_HUMAN_REVIEW_FORM.md) | [Audit](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_50_TECHNICAL_AUDIT.md) / [Preview](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_50_PREVIEW_REPORT.md) |
| **VN_NEG_51** | `03_Review_Evidence\VN_NEG_51_PREVIEW\` | [contact_sheet.jpg](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_51_PREVIEW/contact_sheet.jpg) | [VN_NEG_51_PREVIEW.mp4](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_51_PREVIEW/VN_NEG_51_PREVIEW.mp4) | [VN_NEG_51_HUMAN_REVIEW_FORM.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_51_HUMAN_REVIEW_FORM.md) | [Audit](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_51_TECHNICAL_AUDIT.md) / [Preview](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_51_PREVIEW_REPORT.md) |
| **VN_NEG_52** | `03_Review_Evidence\VN_NEG_52_PREVIEW\` | [contact_sheet.jpg](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_52_PREVIEW/contact_sheet.jpg) | [VN_NEG_52_PREVIEW.mp4](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_52_PREVIEW/VN_NEG_52_PREVIEW.mp4) | [VN_NEG_52_HUMAN_REVIEW_FORM.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_52_HUMAN_REVIEW_FORM.md) | [Audit](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_52_TECHNICAL_AUDIT.md) / [Preview](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_52_PREVIEW_REPORT.md) |
| **VN_NEG_53** | `03_Review_Evidence\VN_NEG_53_PREVIEW\` | [contact_sheet.jpg](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_53_PREVIEW/contact_sheet.jpg) | [VN_NEG_53_PREVIEW.mp4](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_53_PREVIEW/VN_NEG_53_PREVIEW.mp4) | [VN_NEG_53_HUMAN_REVIEW_FORM.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_53_HUMAN_REVIEW_FORM.md) | [Audit](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_53_TECHNICAL_AUDIT.md) / [Preview](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_53_PREVIEW_REPORT.md) |

---

## 4. Đánh Giá Tính Đủ Điều Kiện Chuyển Giao Cho Người Đánh Giá

- **Các video đủ điều kiện chuyển giao:** **Toàn bộ 7/7 video** (`VN_NEG_46`, `VN_NEG_47`, `VN_NEG_49`, `VN_NEG_50`, `VN_NEG_51`, `VN_NEG_52`, `VN_NEG_53`).
- **Các video cần xử lý kỹ thuật thêm:** **`0 video`**. Tất cả 7 video đều khớp 100% SHA-256, dung lượng, độ phân giải và giải mã bitstream hoàn toàn sạch.
- **Hiện tượng container timescale padding:** Tất cả 7 video đều có độ lệch nhỏ từ 2 đến 6 frame (0.08s đến 0.20s) giữa container MP4 và bitstream giải mã tại điểm kết thúc luồng dữ liệu (EOF). Hiện tượng này là đặc tính tiêu chuẩn của định dạng MP4 container, đã được ghi nhận đầy đủ trong Manifest và không ảnh hưởng đến chất lượng thẩm định hình ảnh.
- **Biểu mẫu chuẩn hóa:** Cả 7 biểu mẫu đều ở trạng thái **mẫu trắng hoàn toàn ($100\%$ unpopulated)**, yêu cầu người đánh giá mở trực tiếp video gốc tại `01_Candidates_12\` để đánh giá.

---

## 5. Ràng Buộc Bảo Toàn & Validation Gate

| Thuộc tính kiểm soát | Giá trị hiện tại | Đánh giá kiểm toán |
|:---|:---:|:---|
| **Human Review (`reviewer_decision`)** | **`PENDING_REVIEW`** | Khóa cứng trên 100% 12 video |
| **Phân loại (`review_classification`)** | **`PENDING`** | Khóa cứng trên 100% 12 video |
| **FAR hợp lệ nghiệm thu (`admissible_far_sec`)** | **`0.00 giây`** | Không cộng thời lượng FAR |
| **Tổng thời lượng FAR nghiệm thu (12 video)** | **`0.00 / 18,000.00 giây`** | Đạt 0.00 giờ / 5.00 giờ |
| **Validation Gate** | **`BLOCKED`** | `phase_3_eligible = false` |
| **Trạng thái video VN_NEG_44** | **`HOLD`** | Duy trì cờ `SOURCE_IDENTITY_REVIEW_REQUIRED` |
| **Trạng thái video VN_NEG_45** | **`PENDING`** | Chờ Second Review độc lập |
| **Bảo toàn dữ liệu gốc** | **$100\%$ NGUYÊN VẸN** | Không sửa Ground Truth, Manifest, Splits, Cohorts, Video gốc |
| **Trạng thái Git** | **KHÔNG COMMIT / PUSH** | Không phát sinh commit mới trên nhánh `fix-4` |

---

## 6. Kết Luận: DỪNG LẠI CHỜ CON NGƯỜI THỰC HIỆN HUMAN REVIEW

Hệ thống đã hoàn tất chuẩn bị hồ sơ cho toàn bộ 7 video còn lại của Cohort 12 và **CHÍNH THỨC DỪNG LẠI TẠI ĐÂY** để chờ con người mở các video gốc và thực hiện thẩm định.
