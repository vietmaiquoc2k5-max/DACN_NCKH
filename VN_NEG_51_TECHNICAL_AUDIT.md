# BÁO CÁO KIỂM TOÁN KỸ THUẬT: VN_NEG_51
## Dự Án Nghiên Cứu Computer Vision Phát Hiện Cháy FireWatch

- **Thời điểm kiểm toán:** 2026-11-28T00:30:00+07:00
- **Mã định danh video:** `VN_NEG_51`
- **Tệp ứng viên chính thức:** `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_51.mp4`
- **Tệp đối chứng dataset:** `datasets/negative_videos/VN_NEG_51.mp4`
- **Trạng thái kiểm toán kỹ thuật:** **PASS / ELIGIBLE FOR HUMAN REVIEW PREVIEW**

---

## 1. Kết Quả Đối Soát Thuộc Tính Kỹ Thuật

| Hạng mục kiểm tra | Giá trị thực tế đo lường | Giá trị Manifest / Kỳ vọng | Kết quả đối soát |
|:---|:---|:---|:---:|
| **Tồn tại tệp vật lý** | Tồn tại tại `01_Candidates_12\` | Bắt buộc tồn tại | **PASS** |
| **Dung lượng tệp** | 11,846,562 bytes | 11,846,562 bytes | **PASS (Khớp 100%)** |
| **Mã băm SHA-256** | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | **PASS (Khớp 100%)** |
| **Độ phân giải** | 1920x1080 | 1920x1080 | **PASS** |
| **Tốc độ khung hình (FPS)** | 25.00 fps | 25.00 fps | **PASS** |
| **Số frame container khai báo** | 1,690 frames | 1,690 frames | **PASS (Khớp container)** |
| **Số frame giải mã bitstream** | 1,687 frames | 1,687 frames | **PASS (Khớp bitstream)** |
| **Độ lệch container padding** | 3 frames (0.18%, 0.12s) | 3 frames | **PASS (Đã ghi nhận trong Manifest)** |
| **Thời lượng container** | 67.60 giây (01:07.60) | 67.60 giây | **PASS** |
| **Thời lượng bitstream thực tế** | 67.48 giây (01:07.48) | 67.48 giây | **PASS** |
| **Khả năng giải mã video** | Giải mã hoàn tất không lỗi bitstream | Không lỗi giải mã | **PASS** |

---

## 2. Phân Tích Kỹ Thuật Chi Tiết

1. **Khớp mã băm SHA-256:**
   Mã băm SHA-256 của tệp `VN_NEG_51.mp4` trùng khớp tuyệt đối $100\%$ với manifest chính thức `data/negative_videos_manifest.json`.
2. **Độ lệch container padding:**
   - Container MP4 khai báo 1,690 frames (67.60s).
   - Bitstream giải mã thực tế 1,687 frames (67.48s).
   - Độ lệch 3 frame (0.12s) là hiện tượng container timescale padding tiêu chuẩn khi kết thúc luồng dữ liệu (EOF). Báo cáo kỹ thuật xác nhận trung thực số khung hình giải mã thực tế, không đánh đồng là "toàn vẹn 100%".
3. **Tính sẵn sàng:** Tệp video giải mã bình thường, hình ảnh rõ ràng, đủ điều kiện chuyển giao cho con người thẩm định.
