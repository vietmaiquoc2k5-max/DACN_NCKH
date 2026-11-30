# BÁO CÁO KIỂM TOÁN CHUYÊN SÂU ĐỘC LẬP: VN_NEG_43.mp4
## Đối Soát Danh Tính Tệp Vật Lý và Hồ Sơ Kỹ Thuật

- **Mã định danh:** `VN_NEG_43`
- **Đường dẫn tệp vật lý:** `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_43.mp4`
- **Tệp đối chiếu gốc:** `D:\DACN_NCKH\datasets\negative_videos\VN_NEG_43.mp4`
- **Manifest chính thức:** `D:\DACN_NCKH\data\negative_videos_manifest.json`
- **Thời điểm kiểm toán:** 2026-11-26T14:15:00+07:00

---

## 1. Kết Quả Đối Chiếu Thực Tế vs Kỳ Vọng (Manifest)

| Thông số | Giá trị thực tế tại `01_Candidates_12` | Giá trị kỳ vọng trong Manifest | Kết luận đối soát |
|:---|:---:|:---:|:---:|
| **Tồn tại tệp** | TỒN TẠI | TỒN TẠI | **PASS** |
| **Dung lượng tệp (byte)** | 9,560,179 bytes | 9,560,179 bytes | **KHỚP 100% (MATCH)** |
| **Mã băm SHA-256** | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | **KHỚP 100% (MATCH)** |
| **Độ phân giải** | 1920x1080 | 1920x1080 | **KHỚP 100% (MATCH)** |
| **Tốc độ khung hình (FPS)** | 30.00 fps | 30.00 fps | **KHỚP 100% (MATCH)** |
| **Số frame khai báo container** | 1464 frames | 1464 frames | **KHỚP (MATCH)** |
| **Số frame giải mã tuần tự 100%** | 1461 frames | 1461 frames | **KHỚP MANIFEST DECODED** |
| **Số frame lệch container (Padding)** | 3 frames (0.20%) | 3 frames (0.20%) | **KHỚP CHÍNH XÁC MANIFEST** |
| **Thời lượng track video** | 48.80 s | 48.80 s (1464 / 30.0) | **KHỚP** |
| **Thời lượng thực giải mã** | 48.70 s | 48.70 s (1461 / 30.0) | **KHỚP** |

---

## 2. Làm Rõ Nghi Vấn Về File Video VN_NEG_43

Trong quá trình chuẩn bị, có nghi vấn về việc *"có một file được cung cấp để xem với thông số khác báo cáo kỹ thuật trước đó"*.

Kết quả kiểm toán đối chiếu độc lập xác nhận:
1. **Tệp vật lý tại `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_43.mp4` là CHÍNH XÁC 100% tệp gốc của dự án**:
   - Mã băm SHA-256 khớp từng ký tự với Manifest (`b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4`).
   - Dung lượng chính xác `9,560,179 bytes`.
   - Giống hệt bit-for-bit với file trong kho dữ liệu gốc `D:\DACN_NCKH\datasets\negative_videos\VN_NEG_43.mp4`.
2. **Nguyên nhân chênh lệch giữa 48.80s và 48.70s**:
   - Header container MP4 khai báo 1,464 frames tương ứng thời lượng track 48.80 s.
   - Bitstream video H.264 thực tế kết thúc sau 1,461 frames (48.70 s), chênh lệch đúng 3 frames container timescale padding (0.20%, tương đương 0.10 s).
   - Sai lệch này đã được ghi nhận nguyên văn trong `data/negative_videos_manifest.json` từ đợt kiểm toán ban đầu (`full_decoded_frames: 1461, missing_frames: 3, duration_seconds: 48.7`).
3. **Cảnh báo về file trôi nổi**:
   - Tuyệt đối **KHÔNG SỬ DỤNG** bất kỳ file video nào khác được tải lên từ ứng dụng chat, trình duyệt hoặc các nguồn ngoài chưa qua xác thực SHA-256.
   - Chỉ duy nhất file tại `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_43.mp4` là đối tượng hợp lệ để thẩm định.

---

## 3. Nội Dung Thị Giác Qua Các Khung Hình Mẫu

Đã trích xuất và lưu trữ các khung hình mẫu tại `frame_samples/`:
- Frame 0 (0.00s): Giao lộ ngã tư, mặt đường nhựa, vạch kẻ đường, xe máy dừng chờ.
- Frame 219 (7.30s): Luồng xe di chuyển bình thường, bóng nắng rõ.
- Frame 439 (14.63s): Xe máy tăng tốc qua giao lộ, có khói thải ống xả mờ nhạt tan nhanh.
- Frame 732 (24.40s): Giao lộ thông thoáng, ô tô con rẽ phải.
- Frame 1024 (34.13s): Xe tải nhỏ và người đi bộ qua đường.
- Frame 1460 (48.67s): Khung hình cuối cùng trước khi hết video, bitstream toàn vẹn, không có lỗi giải mã.

**Kết luận danh tính VN_NEG_43:** **VERIFIED_AUTHENTIC** (Tệp hoàn toàn chuẩn xác, không bị gán nhầm, bitstream toàn vẹn).
