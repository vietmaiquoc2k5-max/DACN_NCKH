# BÁO CÁO KIỂM TOÁN GIẢI MÃ ĐỘC LẬP BẰNG FFMPEG CHO COHORT 12
# FIREWATCH — COHORT 12 FFmpeg INDEPENDENT DECODE AUDIT REPORT

**Dự án:** Nghiên cứu ứng dụng computer vision để phát hiện và cảnh báo cháy từ hình ảnh camera giám sát (**FIREWATCH**)\
**Thư mục làm việc:** `D:\DACN_NCKH`\
**Nhánh Git hiện tại:** `fix-4` (Ahead 4 commits so với origin, 0 commit mới)\
**Thời điểm hoàn tất kiểm toán:** 28/11/2026 23:55:00 +07:00\
**Tập tin sổ cái máy sinh kiểm toán FFmpeg:**
- Sổ cái JSON: [cohort12_ffmpeg_decode_audit.json](file:///d:/DACN_NCKH/cohort12_ffmpeg_decode_audit.json)
- Sổ cái CSV: [cohort12_ffmpeg_decode_audit.csv](file:///d:/DACN_NCKH/cohort12_ffmpeg_decode_audit.csv)
- Sổ cái frame count đối chiếu: [cohort12_frame_count_audit_ledger.json](file:///d:/DACN_NCKH/cohort12_frame_count_audit_ledger.json)
- Manifest gốc: [data/negative_videos_manifest.json](file:///d:/DACN_NCKH/data/negative_videos_manifest.json)

---

## 1. TỔNG QUAN VỀ CÔNG CỤ VÀ PHƯƠNG PHÁP KIỂM TOÁN

### 1.1. Công cụ thực thi:
- **Tên công cụ & phiên bản:** `ffmpeg version 9.0.2-essentials_build-www.gyan.dev` (Copyright 2000-2026 FFmpeg developers, built with gcc 16.2.0).
- **Đường dẫn nhị phân thực tế:**\
  `D:\DACN_NCKH\.venv\lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe`\
  *(Được phát hiện nội bộ trong gói `imageio_ffmpeg` đã cài sẵn của môi trường ảo Python dự án; không tải về, không cài đặt mới và không thay đổi biến môi trường PATH)*.
- **Tình trạng FFprobe:** `TOOL_UNAVAILABLE` (Không tìm thấy tệp thực thi `ffprobe.exe` trong PATH, môi trường venv hay các thư mục ứng dụng hợp lý).

### 1.2. Phương pháp kiểm toán độc lập:
1. Tính toán mã băm SHA-256 nhị phân trước kiểm toán, đối chiếu với Manifest và Ledger.
2. Thực thi lệnh giải mã toàn bộ luồng video sơ cấp (bitstream decoding) với đầu ra `null`:
   ```bash
   ffmpeg -i <video_path> -f null -
   ```
3. Ghi nhận toàn văn exit code, stderr, thời gian chạy (`elapsed_sec`), số frame giải mã được, và quét toàn bộ log để tìm cảnh báo, lỗi NAL unit, lỗi packet hay hiện tượng đứt luồng.
4. Tính toán lại SHA-256 sau kiểm toán để chứng minh tệp video không bị biến đổi.

---

## 2. KẾT QUẢ ĐỐI SOÁT GIẢI MÃ ĐỘC LẬP 12 VIDEO COHORT 12

Kiểm toán toàn bộ 11 video có trạng thái `TERMINATION_UNVERIFIED` trước đó cùng 1 video đối chứng chuẩn (`VN_NEG_03`):

| STT | Video ID | SHA-256 (64 ký tự hex đầy đủ) | Exit Code | Elapsed (s) | FFmpeg Decoded Frames | OpenCV Decoded Frames | CAP_PROP_FRAME_COUNT (Metadata) | Decoder Parity (`FFmpeg == OpenCV`) | Decode Warnings / Errors | Kết luận kết thúc giải mã (`Termination Verdict`) |
|:---:|---|---|:---:|---:|---:|---:|---:|:---:|:---:|:---:|
| 01 | **VN_NEG_03** | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | 0 | 2.51 | 1,053 | 1,053 | 1,053 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 02 | **VN_NEG_42** | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` | 0 | 8.73 | 8,038 | 8,038 | 8,041 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 03 | **VN_NEG_43** | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | 0 | 3.03 | 1,461 | 1,461 | 1,464 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 04 | **VN_NEG_44** | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | 0 | 15.60 | 8,050 | 8,050 | 8,053 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 05 | **VN_NEG_45** | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | 0 | 8.36 | 4,695 | 4,695 | 4,698 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 06 | **VN_NEG_46** | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` | 0 | 21.57 | 10,809 | 10,809 | 10,812 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 07 | **VN_NEG_47** | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | 0 | 56.08 | 98,603 | 98,603 | 98,609 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 08 | **VN_NEG_49** | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` | 0 | 3.14 | 1,324 | 1,324 | 1,326 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 09 | **VN_NEG_50** | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` | 0 | 3.53 | 3,305 | 3,305 | 3,308 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 10 | **VN_NEG_51** | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | 0 | 3.31 | 1,687 | 1,687 | 1,690 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 11 | **VN_NEG_52** | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | 0 | 3.98 | 2,123 | 2,123 | 2,126 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| 12 | **VN_NEG_53** | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` | 0 | 3.39 | 1,877 | 1,877 | 1,880 | **PASS (Khớp 100%)** | 0 lỗi, 0 cảnh báo | **NORMAL_EOF** |
| — | **TỔNG CỘNG** | — | — | **133.23 s** | **143,025** | **143,025** | **143,060** | **PASS (100%)** | **0 lỗi / 0 cảnh báo** | **12/12 NORMAL_EOF** |

---

## 3. PHÂN TÍCH BẰNG CHỨNG GIẢI MÃ & BẢN CHẤT DELTA 35 FRAMES

### 3.1. Đối chứng với video hỏng thực sự (`VN_NEG_48`):
- Để chứng minh tính phân biệt của FFmpeg đối với luồng hỏng:
  - Khi chạy kiểm toán trên `VN_NEG_48.mp4`, FFmpeg lập tức phát hiện đứt luồng tại frame 2,534, in hàng loạt lỗi `Decoding error: Invalid data found when processing input`, `Conversion failed!` và **thoát với mã lỗi 1 (Exit code 1)**.
- Ngược lại, đối với toàn bộ **12 video Cohort 12**:
  - FFmpeg thoát với **Exit code 0**.
  - Toàn bộ stderr **hoàn toàn sạch**, không có bất kỳ thông báo lỗi NAL unit, lỗi decode hay cảnh báo thiếu frame nào.
  - Số frame giải mã được bởi FFmpeg độc lập khớp **chính xác 100% đến từng frame** với số frame giải mã bởi OpenCV `VideoCapture.read()`.
  - Đây là bằng chứng thực nghiệm độc lập đầy đủ để nâng cấp trạng thái kết thúc giải mã của 11 video từ `TERMINATION_UNVERIFIED` lên **`NORMAL_EOF`**.

### 3.2. Bằng chứng về mốc thời gian bắt đầu luồng (Stream Start Time):
FFmpeg trích xuất chi tiết metadata dòng luồng video (stream 0:0):
- `VN_NEG_03`: `start: 0.000000`, 30 fps, tbn: 15360.
- `VN_NEG_43`, `VN_NEG_47`: `start: 0.033333`, 30 fps, tbn: 15360 (Đúng bằng độ dài 1 frame tại 30fps: $1 / 30 = 0.033333\text{ s}$).
- 9 video còn lại (`VN_NEG_42`, `44`, `45`, `46`, `49`, `50`, `51`, `52`, `53`): `start: 0.040000`, 25 fps, tbn: 12800 (Đúng bằng độ dài 1 frame tại 25fps: $1 / 25 = 0.040000\text{ s}$).
- **Nhận định:** Tất cả 11 video có delta đều có mốc bắt đầu video stream trễ đúng 1 frame so với mốc 0.000000 của container (thường do luồng âm thanh AAC bắt đầu trước).

---

## 4. CHUẨN HÓA CÁC ĐẠI LƯỢNG THỜI LƯỢNG (DURATION SEMANTICS)

Dự án phân tách độc lập 4 đại lượng thời lượng, tuyệt đối không đồng nhất:

1. **`DECODED_DURATION` (Thời lượng khung hình giải mã thực tế):**
   $$\mathbf{DECODED\_DURATION} = \frac{\mathbf{DECODED\_FRAME\_COUNT}}{\mathbf{FPS}} = \mathbf{5,046.89\text{ giây}} \quad (\mathbf{1.4019\text{ giờ}})$$
   - Khớp 100% giữa bộ giải mã FFmpeg và OpenCV.
2. **`METADATA_DERIVED_DURATION` (Thời lượng danh nghĩa tính từ metadata):**
   $$\mathbf{METADATA\_DERIVED\_DURATION} = \frac{\mathbf{CAP\_PROP\_FRAME\_COUNT}}{\mathbf{FPS}} = \mathbf{5,048.23\text{ giây}} \quad (\mathbf{1.4023\text{ giờ}})$$
3. **`CONTAINER_DURATION` (Thời lượng container do FFmpeg demuxer đọc):**
   - Đọc trực tiếp từ chuỗi thời lượng container của FFmpeg (`Duration: HH:MM:SS.xx`):
     - `VN_NEG_03`: 35.10s
     - `VN_NEG_42`: 321.64s
     - `VN_NEG_43`: 48.80s
     - `VN_NEG_44`: 322.10s
     - `VN_NEG_45`: 187.91s
     - `VN_NEG_46`: 432.47s
     - `VN_NEG_47`: 3286.98s
     - `VN_NEG_49`: 53.05s
     - `VN_NEG_50`: 132.30s
     - `VN_NEG_51`: 67.59s
     - `VN_NEG_52`: 85.05s
     - `VN_NEG_53`: 75.20s
     $$\text{Tổng Container Duration do FFmpeg đọc} = \mathbf{5,048.19\text{ giây}}$$
4. **`STREAM_DURATION`:**
   - Thời lượng luồng video sơ cấp (bằng số frame thực tế chia cho tốc độ khung hình = `5,046.89 s`).

---

## 5. CÁC NỘI DUNG VẪN GIỮ TRẠNG THÁI UNVERIFIED

Theo chỉ đạo của người dùng:
1. **Packet-level PTS/DTS dump:** **`UNVERIFIED`** (Do công cụ `ffprobe` không khả dụng trong môi trường hiện tại, bảng phân tích từng packet PTS/DTS chưa được kết xuất độc lập).
2. **Giả thuyết B-frame trailing delay:** **`UNVERIFIED`** (Tuy mốc bắt đầu trễ 0.04s đã được xác nhận, dự án không đưa ra kết luận khẳng định B-frame khi chưa có bảng packet PTS/DTS chi tiết).

---

## 6. XÁC NHẬN BẢO TOÀN DỮ LIỆU & TRẠNG THÁI CỔNG KIỂM ĐỊNH

### 6.1. Bảo toàn nguyên trạng 100% tài sản nghiên cứu:
- Mã băm SHA-256 của cả 12 tệp video trước và sau khi chạy kiểm toán FFmpeg là **hoàn toàn trùng khớp từng bit** (`file_untouched = True`).
- Các tệp bảo vệ: `events.jsonl`, `data/negative_videos_manifest.json`, `datasets/vn_dataset/split_manifest.csv` **nguyên vẹn 100%**.
- Các báo cáo lịch sử được bảo tồn nguyên trạng, không bị ghi đè.
- Không thực hiện bất kỳ lệnh commit, push, reset, checkout hay clean Git nào.

### 6.2. Trạng thái Git hiện tại:
- Nhánh: `fix-4`, ahead 4 commits so với `origin/fix-4`.
- Danh sách file kiểm toán mới tạo:
  - `cohort12_ffmpeg_decode_audit.json`
  - `cohort12_ffmpeg_decode_audit.csv`
  - `FIREWATCH_COHORT12_FFMPEG_INDEPENDENT_DECODE_AUDIT.md`

### 6.3. Khóa Cổng kiểm định (Validation Gate Status):
$$\mathbf{Validation\ Gate} = \mathbf{BLOCKED}$$
$$\mathbf{Admissible\ FAR\ Exposure} = \mathbf{0.00\text{ s}} \quad / \quad \mathbf{18,000.00\text{ s}}$$
$$\mathbf{Phase\ 3\ Eligible} = \mathbf{false}$$

> **Kết luận khoa học:** Toàn bộ 12 video Cohort 12 đã được chứng minh đạt độ toàn vẹn kỹ thuật giải mã bitstream sạch (`NORMAL_EOF`, 0 lỗi, 143,025 frames). Tuy nhiên, Cổng kiểm định **tiếp tục được khóa cứng ở trạng thái BLOCKED** cho đến khi Người đánh giá thực tế ký duyệt biểu mẫu thẩm định con người và đề tài giải quyết xong thâm hụt cấu trúc thời lượng FAR theo Đề cương NCKH.
