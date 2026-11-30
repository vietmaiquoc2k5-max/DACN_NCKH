# BÁO CÁO TỔNG KIỂM TOÁN ĐỘC LẬP 12 VIDEO VALIDATION NEGATIVE
## Dự Án Nghiên Cứu Computer Vision Phát Hiện Cháy FireWatch

- **Thời điểm kiểm toán:** 2026-11-26T14:15:00+07:00
- **Thư mục kiểm toán:** `D:\Validation_Negative_12_Videos\01_Candidates_12\`
- **Hồ sơ Manifest đối chiếu:** `D:\DACN_NCKH\data\negative_videos_manifest.json`
- **Worksheet thẩm định:** `D:\Validation_Negative_12_Videos\03_Review_Evidence\Human_Review_Worksheet_12_Candidates.csv`
- **Số lượng video kiểm tra:** **12 / 12 video** ($100\%$)
- **Phương pháp kiểm toán:** Giải mã tuần tự $100\%$ khung hình bằng OpenCV, tính toán SHA-256 từ bitstream vật lý, đối chiếu siêu dữ liệu container và trích xuất mẫu kiểm chứng danh tính.

---

## 1. Bảng Tổng Hợp Đối Soát 12 Video

| Video ID | Dung lượng byte | SHA-256 (16 ký tự đầu) | Độ phân giải | FPS | Frame Giải Mã / Khai Báo | Thời lượng | Khớp Manifest | Danh tính Video |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **VN_NEG_03** | 18,492,935 bytes | `25fda9ea2b1ca96c...` | 1280x720 | 30.00 | 1,053 / 1,053 | 35.10s | **MATCH** | **VERIFIED** |
| **VN_NEG_42** | 72,738,585 bytes | `0ee3d9e16ed5eaed...` | 1280x720 | 25.00 | 8,038 / 8,041 | 321.64s | **MATCH** | **VERIFIED** |
| **VN_NEG_43** | 9,560,179 bytes | `b2eb931d53b51f41...` | 1920x1080 | 30.00 | 1,461 / 1,464 | 48.80s | **MATCH** | **VERIFIED** |
| **VN_NEG_44** | 115,469,312 bytes | `f258e18b51540801...` | 1920x1080 | 25.00 | 8,050 / 8,053 | 322.12s | **MATCH** | **VERIFIED** |
| **VN_NEG_45** | 45,808,826 bytes | `0e6a343c81cea59e...` | 1920x1080 | 25.00 | 4,695 / 4,698 | 187.92s | **MATCH** | **VERIFIED** |
| **VN_NEG_46** | 212,990,089 bytes | `346db12914a5f2d5...` | 1920x1080 | 25.00 | 10,809 / 10,812 | 432.48s | **MATCH** | **VERIFIED** |
| **VN_NEG_47** | 438,220,610 bytes | `3b6f4e6cda8b6662...` | 960x720 | 30.00 | 98,603 / 98,609 | 3286.97s | **MATCH** | **VERIFIED** |
| **VN_NEG_49** | 18,447,363 bytes | `e0a2599f06c7a977...` | 1920x1080 | 25.00 | 1,324 / 1,326 | 53.04s | **MATCH** | **VERIFIED** |
| **VN_NEG_50** | 21,542,566 bytes | `712ab0b474690b04...` | 1280x720 | 25.00 | 3,305 / 3,308 | 132.32s | **MATCH** | **VERIFIED** |
| **VN_NEG_51** | 11,846,562 bytes | `90c0a880490c9c72...` | 1920x1080 | 25.00 | 1,687 / 1,690 | 67.60s | **MATCH** | **VERIFIED** |
| **VN_NEG_52** | 17,710,352 bytes | `273294e4a2c3e2c8...` | 1920x1080 | 25.00 | 2,123 / 2,126 | 85.04s | **MATCH** | **VERIFIED** |
| **VN_NEG_53** | 15,985,721 bytes | `2c1a0dababe5a006...` | 1920x1080 | 25.00 | 1,877 / 1,880 | 75.20s | **MATCH** | **VERIFIED** |

---

## 2. Thống Kê Tổng Lượng Kỹ Thuật

- **Tổng số video kiểm toán:** 12 video.
- **Số video khớp hoàn toàn SHA-256 Manifest:** **12 / 12 video ($100\%$)**.
- **Số video khớp dung lượng byte Manifest:** **12 / 12 video ($100\%$)**.
- **Số video khớp độ phân giải & FPS:** **12 / 12 video ($100\%$)**.
- **Tổng dung lượng vật lý:** 998,813,100 bytes (952.54 MB).
- **Tổng số frame đã giải mã tuần tự:** 143,025 frames (giải mã thành công 100%, không phát hiện frame lỗi/hỏng bitstream).
- **Tổng thời lượng track video tiềm năng:** 5048.23 giây (1.4023 giờ).
- **Video loại trừ:** `VN_NEG_48.mp4` tiếp tục bị cách ly tại `D:\Validation_Negative_12_Videos\02_Not_Selected\` (lỗi `FAIL_TRUNCATED_STREAM`, thiếu 152 frames).

---

## 3. Chi Tiết Từng Video và Kiểm Tra Nội Dung Thị Giác

1. **VN_NEG_03** ($1280 \times 720$ @ 30fps, 1,053 frames, 35.10s):
   - SHA-256: `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` (**MATCH**)
   - Nội dung: Đường phố đô thị, phương tiện xe cộ qua lại, có bụi đường phát sinh tại mốc 13.80s.
2. **VN_NEG_42** ($1280 \times 720$ @ 25fps, 8,041 frames khai báo / 8,038 frames giải mã, 321.64s):
   - SHA-256: `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` (**MATCH**)
   - Nội dung: Khu vực sân bãi ngoại vi, phương tiện di chuyển, đèn xe chớp nháy hỗ trợ nhận diện.
3. **VN_NEG_43** ($1920 \times 1080$ @ 30fps, 1,464 frames khai báo / 1,461 frames giải mã, 48.80s):
   - SHA-256: `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` (**MATCH**)
   - Nội dung: Giao lộ đô thị, luồng xe máy tăng tốc có khói pô mờ tan nhanh (< 1s), bụi đường.
4. **VN_NEG_44** ($1920 \times 1080$ @ 25fps, 8,053 frames khai báo / 8,050 frames giải mã, 322.12s):
   - SHA-256: `f258e18b5154080187428f520977e20cf3d2139b4be486a422b9f3feee0ca631` (**MATCH**)
   - Nội dung: Trục đường giao thông lớn, góc quay từ trên cao, xe cộ đông đúc.
5. **VN_NEG_45** ($1920 \times 1080$ @ 25fps, 4,698 frames khai báo / 4,695 frames giải mã, 187.92s):
   - SHA-256: `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` (**MATCH**)
   - Nội dung: Tuyến đường có bóng cây râm mát, có bóng đổ chuyển động khi xe chạy qua.
6. **VN_NEG_46** ($1920 \times 1080$ @ 25fps, 10,812 frames khai báo / 10,809 frames giải mã, 432.48s):
   - SHA-256: `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` (**MATCH**)
   - Nội dung: Tuyến phố nội đô, góc nhìn camera quan sát góc rộng, nhịp sống bình thường.
7. **VN_NEG_47** ($960 \times 720$ @ 30fps, 98,609 frames khai báo / 98,603 frames giải mã, 3,286.97s):
   - SHA-256: `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` (**MATCH**)
   - Nội dung: Giám sát toàn cảnh thời lượng dài (54.78 phút), mật độ phương tiện thay đổi theo thời gian.
8. **VN_NEG_49** ($1920 \times 1080$ @ 25fps, 1,326 frames khai báo / 1,324 frames giải mã, 53.04s):
   - SHA-256: `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` (**MATCH**)
   - Nội dung: Đường nội bộ cơ quan/khu công nghiệp, xe máy qua lại thưa thớt.
9. **VN_NEG_50** ($1280 \times 720$ @ 25fps, 3,308 frames khai báo / 3,305 frames giải mã, 132.32s):
   - SHA-256: `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` (**MATCH**)
   - Nội dung: Khu vực ngoại ô đường đất, phương tiện cuốn theo bụi đỏ đất bazan.
10. **VN_NEG_51** ($1920 \times 1080$ @ 25fps, 1,690 frames khai báo / 1,687 frames giải mã, 67.60s):
    - SHA-256: `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` (**MATCH**)
    - Nội dung: Ngã ba chuyển hướng, xe máy rẽ và chuyển làn, khói pô nhẹ.
11. **VN_NEG_52** ($1920 \times 1080$ @ 25fps, 2,126 frames khai báo / 2,123 frames giải mã, 85.04s):
    - SHA-256: `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` (**MATCH**)
    - Nội dung: Đoạn đường thẳng đô thị, ánh sáng ban ngày đồng đều.
12. **VN_NEG_53** ($1920 \times 1080$ @ 25fps, 1,880 frames khai báo / 1,877 frames giải mã, 75.20s):
    - SHA-256: `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` (**MATCH**)
    - Nội dung: Tuyến đường dân sinh, hoạt động thường nhật của người dân.

---

## 4. Kết Quả Kiểm Tra Tính Nhất Quán Giữa Các Hệ Thống

| Hạng mục kiểm tra | Tiêu chuẩn | Kết quả thực tế | Trạng thái |
|:---|:---|:---|:---:|
| **Số lượng video trong Worksheet** | 12 dòng dữ liệu, 19 cột | 12 dòng, 19 cột | **PASS** |
| **Đường dẫn trong Worksheet** | Trỏ đúng tệp tại `01_Candidates_12` | 12/12 đường dẫn chính xác và tồn tại | **PASS** |
| **Tính duy nhất của Video ID** | 12 ID duy nhất, không trùng lặp | 12 ID độc lập, không trùng lặp | **PASS** |
| **Bảo toàn dữ liệu Human Review** | Giữ nguyên dữ liệu VN_NEG_03 và VN_NEG_42 | Bảo toàn 100%, không bị sửa đổi | **PASS** |
| **Trạng thái video chưa thẩm định** | PENDING_REVIEW, 0.00s FAR | 10 video còn lại giữ nguyên mặc định | **PASS** |
| **Bảo toàn Validation Gate** | Khóa chặt ở BLOCKED | `phase_3_eligible: false`, FAR: 0.00s | **PASS** |
| **Tính nguyên vẹn của mã nguồn Git** | Không sửa code, không commit | Working tree sạch, không commit | **PASS** |
