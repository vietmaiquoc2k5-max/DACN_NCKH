# BÁO CÁO KIỂM TOÁN KỸ THUẬT: VN_NEG_52
## Dự Án Nghiên Cứu Computer Vision Phát Hiện Cháy FireWatch

- **Thời điểm kiểm toán:** 2026-11-28T00:30:00+07:00
- **Mã định danh video:** `VN_NEG_52`
- **Tệp ứng viên chính thức:** `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_52.mp4`
- **Tệp đối chứng dataset:** `datasets/negative_videos/VN_NEG_52.mp4`
- **Trạng thái kiểm toán kỹ thuật:** **PASS / ELIGIBLE FOR HUMAN REVIEW PREVIEW**

---

## 1. Kết Quả Đối Soát Thuộc Tính Kỹ Thuật

| Hạng mục kiểm tra | Giá trị thực tế đo lường | Giá trị Manifest / Kỳ vọng | Kết quả đối soát |
|:---|:---|:---|:---:|
| **Tồn tại tệp vật lý** | Tồn tại tại `01_Candidates_12\` | Bắt buộc tồn tại | **PASS** |
| **Dung lượng tệp** | 17,710,352 bytes | 17,710,352 bytes | **PASS (Khớp 100%)** |
| **Mã băm SHA-256** | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | **PASS (Khớp 100%)** |
| **Độ phân giải** | 1920x1080 | 1920x1080 | **PASS** |
| **Tốc độ khung hình (FPS)** | 25.00 fps | 25.00 fps | **PASS** |
| **Số frame container khai báo** | 2,126 frames | 2,126 frames | **PASS (Khớp container)** |
| **Số frame giải mã bitstream** | 2,123 frames | 2,123 frames | **PASS (Khớp bitstream)** |
| **Độ lệch container padding** | 3 frames (0.14%, 0.12s) | 3 frames | **PASS (Đã ghi nhận trong Manifest)** |
| **Thời lượng container** | 85.04 giây (01:25.04) | 85.04 giây | **PASS** |
| **Thời lượng bitstream thực tế** | 84.92 giây (01:24.92) | 84.92 giây | **PASS** |
| **Khả năng giải mã video** | Giải mã hoàn tất không lỗi bitstream | Không lỗi giải mã | **PASS** |

---

## 2. Phân Tích Kỹ Thuật Chi Tiết

1. **Khớp mã băm SHA-256:**
   Mã băm SHA-256 của tệp `VN_NEG_52.mp4` trùng khớp tuyệt đối $100\%$ với manifest chính thức `data/negative_videos_manifest.json`.
2. **Độ lệch container padding:**
   - Container MP4 khai báo 2,126 frames (85.04s).
   - Bitstream giải mã thực tế 2,123 frames (84.92s).
   - Độ lệch 3 frame (0.12s) là hiện tượng container timescale padding tiêu chuẩn khi kết thúc luồng dữ liệu (EOF). Báo cáo kỹ thuật xác nhận trung thực số khung hình giải mã thực tế, không đánh đồng là "toàn vẹn 100%".
3. **Tính sẵn sàng:** Tệp video giải mã bình thường, hình ảnh rõ ràng, đủ điều kiện chuyển giao cho con người thẩm định.
