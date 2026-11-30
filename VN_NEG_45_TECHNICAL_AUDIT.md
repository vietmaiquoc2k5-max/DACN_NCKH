# BÁO CÁO KIỂM TOÁN KỸ THUẬT: VN_NEG_45
## Dự Án Nghiên Cứu Computer Vision Phát Hiện Cháy FireWatch

- **Thời điểm kiểm toán:** 2026-11-26T15:15:00+07:00
- **Mã định danh video:** `VN_NEG_45`
- **Tệp ứng viên chính thức:** `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_45.mp4`
- **Tệp đối chứng dataset:** `datasets/negative_videos/VN_NEG_45.mp4`
- **Trạng thái kiểm toán kỹ thuật:** **PASS / ELIGIBLE FOR HUMAN REVIEW PREVIEW**

---

## 1. Kết Quả Đối Soát Thuộc Tính Kỹ Thuật

| Hạng mục kiểm tra | Giá trị thực tế đo lường | Giá trị Manifest / Kỳ vọng | Kết quả đối soát |
|:---|:---|:---|:---:|
| **Tồn tại tệp vật lý** | Tồn tại tại `01_Candidates_12\` | Bắt buộc tồn tại | **PASS** |
| **Dung lượng tệp** | 45,808,826 bytes | 45,808,826 bytes | **PASS (Khớp 100%)** |
| **Mã băm SHA-256** | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | **PASS (Khớp 100%)** |
| **Tính toàn vẹn với Dataset** | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | **PASS (Trùng khớp từng byte)** |
| **Độ phân giải** | 1920x1080 (Full HD 1080p) | 1920x1080 | **PASS** |
| **Tốc độ khung hình (FPS)** | 25.00 fps | 25.00 fps | **PASS** |
| **Số frame container khai báo** | 4,698 frames | 4,698 frames | **PASS (Khớp container)** |
| **Số frame giải mã tuần tự** | 4,695 frames | 4,695 frames | **PASS (Khớp bitstream)** |
| **Độ lệch container padding** | 3 frames (0.06%, 0.12s) | 3 frames (`missing_frames: 3`) | **PASS (Đã ghi nhận trong Manifest)** |
| **Thời lượng container** | 187.92 giây (00:03:07.92) | 187.92 giây | **PASS** |
| **Thời lượng bitstream thực tế** | 187.80 giây (00:03:07.80) | 187.80 giây (`duration_seconds: 187.8`) | **PASS** |
| **Khả năng giải mã tuần tự** | Giải mã hoàn tất 4,695 frames không lỗi | Không lỗi giải mã | **PASS** |

---

## 2. Phân Tích Kỹ Thuật Chi Tiết

1. **Khớp mã băm SHA-256:**
   Mã băm SHA-256 của tệp `VN_NEG_45.mp4` trong thư mục ứng viên `01_Candidates_12` là `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28`, trùng khớp tuyệt đối $100\%$ với manifest chính thức và tệp gốc trong `datasets/negative_videos/VN_NEG_45.mp4`.
2. **Hiện tượng chênh lệch 3 frame container padding:**
   - Container MP4 khai báo thời lượng $187.92\text{ s}$ (4,698 frames ở $25.0\text{ fps}$).
   - Bitstream tuần tự giải mã được 4,695 frames sạch ($187.80\text{ s}$) trước khi kết thúc luồng dữ liệu (EOF).
   - Chênh lệch 3 frame ($0.12\text{ s}$, $0.06\%$) là hiện tượng container padding tiêu chuẩn của định dạng MP4 container khi nén stream kết thúc. Trạng thái này đã được ghi nhận rõ ràng trong Manifest (`missing_frames: 3, full_decoded_frames: 4695`).
   - Báo cáo kỹ thuật xác nhận không đánh đồng hai con số này là "toàn vẹn $100\%$" mà ghi nhận trung thực $4,695\text{ frames}$ giải mã thực tế.
3. **Tính sẵn sàng cho Human Review:**
   Tệp video hoàn toàn sạch về mặt giải mã, hình ảnh hiển thị rõ ràng, không có hiện tượng nát hình hay lỗi bitstream, đủ điều kiện để chuyển sang bước chuẩn bị hồ sơ Human Review.
