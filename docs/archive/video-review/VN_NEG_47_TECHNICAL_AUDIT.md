# BÁO CÁO KIỂM TOÁN KỸ THUẬT: VN_NEG_47
## Dự Án Nghiên Cứu Computer Vision Phát Hiện Cháy FireWatch

- **Thời điểm kiểm toán:** 2026-11-28T00:30:00+07:00
- **Mã định danh video:** `VN_NEG_47`
- **Tệp ứng viên chính thức:** `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_47.mp4`
- **Tệp đối chứng dataset:** `datasets/negative_videos/VN_NEG_47.mp4`
- **Trạng thái kiểm toán kỹ thuật:** **PASS / ELIGIBLE FOR HUMAN REVIEW PREVIEW**

---

## 1. Kết Quả Đối Soát Thuộc Tính Kỹ Thuật

| Hạng mục kiểm tra | Giá trị thực tế đo lường | Giá trị Manifest / Kỳ vọng | Kết quả đối soát |
|:---|:---|:---|:---:|
| **Tồn tại tệp vật lý** | Tồn tại tại `01_Candidates_12\` | Bắt buộc tồn tại | **PASS** |
| **Dung lượng tệp** | 438,220,610 bytes | 438,220,610 bytes | **PASS (Khớp 100%)** |
| **Mã băm SHA-256** | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | **PASS (Khớp 100%)** |
| **Độ phân giải** | 960x720 | 960x720 | **PASS** |
| **Tốc độ khung hình (FPS)** | 30.00 fps | 30.00 fps | **PASS** |
| **Số frame container khai báo** | 98,609 frames | 98,609 frames | **PASS (Khớp container)** |
| **Số frame giải mã bitstream** | 98,603 frames | 98,603 frames | **PASS (Khớp bitstream)** |
| **Độ lệch container padding** | 6 frames (0.01%, 0.20s) | 6 frames | **PASS (Đã ghi nhận trong Manifest)** |
| **Thời lượng container** | 3286.97 giây (54:46.97) | 3286.97 giây | **PASS** |
| **Thời lượng bitstream thực tế** | 3286.77 giây (54:46.77) | 3286.77 giây | **PASS** |
| **Khả năng giải mã video** | Giải mã hoàn tất không lỗi bitstream | Không lỗi giải mã | **PASS** |

---

## 2. Phân Tích Kỹ Thuật Chi Tiết

1. **Khớp mã băm SHA-256:**
   Mã băm SHA-256 của tệp `VN_NEG_47.mp4` trùng khớp tuyệt đối $100\%$ với manifest chính thức `data/negative_videos_manifest.json`.
2. **Độ lệch container padding:**
   - Container MP4 khai báo 98,609 frames (3286.97s).
   - Bitstream giải mã thực tế 98,603 frames (3286.77s).
   - Độ lệch 6 frame (0.20s) là hiện tượng container timescale padding tiêu chuẩn khi kết thúc luồng dữ liệu (EOF). Báo cáo kỹ thuật xác nhận trung thực số khung hình giải mã thực tế, không đánh đồng là "toàn vẹn 100%".
3. **Tính sẵn sàng:** Tệp video giải mã bình thường, hình ảnh rõ ràng, đủ điều kiện chuyển giao cho con người thẩm định.
