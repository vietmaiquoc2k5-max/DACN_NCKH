# BÁO CÁO ĐỐI SOÁT BẰNG CHỨNG KIỂM TOÁN FFMPEG CHO COHORT 12
# FIREWATCH — COHORT 12 FFmpeg AUDIT EVIDENCE RECONCILIATION REPORT

**Dự án:** Nghiên cứu ứng dụng computer vision để phát hiện và cảnh báo cháy từ hình ảnh camera giám sát (**FIREWATCH**)\
**Thư mục làm việc:** `D:\DACN_NCKH`\
**Nhánh Git:** `fix-4` (Ahead 4 commits so với origin, 0 commit mới)\
**Thời điểm phê duyệt kiểm toán:** 28/11/2026 23:59:00 +07:00\
**Tập tin đối chứng liên quan:**
- Báo cáo kiểm toán trước đó: [FIREWATCH_COHORT12_FFMPEG_INDEPENDENT_DECODE_AUDIT.md](file:///d:/DACN_NCKH/FIREWATCH_COHORT12_FFMPEG_INDEPENDENT_DECODE_AUDIT.md)
- Báo cáo chuẩn hóa ngữ nghĩa: [FIREWATCH_COHORT12_FINAL_TECHNICAL_SEMANTICS.md](file:///d:/DACN_NCKH/FIREWATCH_COHORT12_FINAL_TECHNICAL_SEMANTICS.md)
- Báo cáo truy nguyên số lượng frame: [FIREWATCH_FRAME_COUNT_SOURCE_RECONCILIATION.md](file:///d:/DACN_NCKH/FIREWATCH_FRAME_COUNT_SOURCE_RECONCILIATION.md)
- Sổ cái kiểm toán FFmpeg: [cohort12_ffmpeg_decode_audit.json](file:///d:/DACN_NCKH/cohort12_ffmpeg_decode_audit.json) & [cohort12_ffmpeg_decode_audit.csv](file:///d:/DACN_NCKH/cohort12_ffmpeg_decode_audit.csv)
- Sổ cái OpenCV frame count: [cohort12_frame_count_audit_ledger.json](file:///d:/DACN_NCKH/cohort12_frame_count_audit_ledger.json)
- Nhật ký thực thi nhiệm vụ gốc: `task-8947.log` (1,762 bytes, mã kết thúc 0)

---

## 1. XÁC MINH BẰNG CHỨNG THỰC THI FFMPEG GỐC (RAW EXECUTION EVIDENCE)

Toàn bộ 12 video thuộc Cohort 12 đã được kiểm toán giải mã bitstream độc lập bằng công cụ FFmpeg có sẵn trong môi trường dự án.

### 1.1. Thông số môi trường và tệp thực thi:
- **Tên công cụ & phiên bản xác thực:** `ffmpeg version 9.0.2-essentials_build-www.gyan.dev` (Copyright 2000-2026 FFmpeg developers, built with gcc 16.2.0).
- **Đường dẫn tệp thực thi chính xác:**\
  `D:\DACN_NCKH\.venv\lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe`
- **Tình trạng FFprobe:** `TOOL_UNAVAILABLE` (Không có trong PATH hoặc môi trường ảo venv; không tự ý cài đặt mới).
- **Lệnh thực thi giải mã chuẩn hóa:**
  ```bash
  D:\DACN_NCKH\.venv\lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe -i <path_to_video> -f null -
  ```
- **Xác minh tiến trình:** Không có tiến trình nào bị timeout, bị kill, hoặc bị ngắt quãng giữa chừng. Toàn bộ 12 tác vụ chạy hoàn tất tuần tự với tổng thời gian thực thi là **133.23 giây**.

### 1.2. Bảng xác minh bằng chứng thô từng video (Raw Execution Log Verification):

| STT | Video ID | SHA-256 nguyên bản (64 ký tự hex) | SHA-256 sau kiểm toán | File Untouched | Exit Code | Elapsed (s) | FFmpeg Decoded Frames | OpenCV Decoded Frames | Decoder Parity | Stderr Status | Termination Verdict |
|:---:|---|---|---|:---:|:---:|---:|---:|---:|:---:|:---:|:---:|
| 01 | **VN_NEG_03** | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | PASS | 0 | 2.51 | 1,053 | 1,053 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 02 | **VN_NEG_42** | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` | PASS | 0 | 8.73 | 8,038 | 8,038 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 03 | **VN_NEG_43** | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | PASS | 0 | 3.03 | 1,461 | 1,461 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 04 | **VN_NEG_44** | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | PASS | 0 | 15.60 | 8,050 | 8,050 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 05 | **VN_NEG_45** | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | PASS | 0 | 8.36 | 4,695 | 4,695 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 06 | **VN_NEG_46** | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` | PASS | 0 | 21.57 | 10,809 | 10,809 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 07 | **VN_NEG_47** | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | PASS | 0 | 56.08 | 98,603 | 98,603 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 08 | **VN_NEG_49** | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` | PASS | 0 | 3.14 | 1,324 | 1,324 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 09 | **VN_NEG_50** | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` | PASS | 0 | 3.53 | 3,305 | 3,305 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 10 | **VN_NEG_51** | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | PASS | 0 | 3.31 | 1,687 | 1,687 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 11 | **VN_NEG_52** | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | PASS | 0 | 3.98 | 2,123 | 2,123 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| 12 | **VN_NEG_53** | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` | PASS | 0 | 3.39 | 1,877 | 1,877 | PASS (100%) | Clean (0 err/warn) | **NORMAL_EOF** |
| — | **TỔNG CỘNG** | — | — | **12/12 PASS** | **All 0** | **133.23 s** | **143,025** | **143,025** | **PASS (100%)** | **0 lỗi / 0 cảnh báo** | **12/12 NORMAL_EOF** |

> **Bằng chứng xác thực:**
> 1. Toàn bộ 12 video đều đạt **Decoder Parity 100%**: Số frame giải mã được bởi FFmpeg native null muxer khớp tuyệt đối từng frame một với số frame giải mã được qua vòng lặp OpenCV `VideoCapture.read()` (Tổng cộng: **143,025 frames**).
> 2. Exit Code = 0, Stderr sạch 100%, không phát sinh lỗi NAL unit, lỗi bitstream hay lỗi giải mã bất thường nào.
> 3. Toàn bộ 12 tệp video được bảo toàn nguyên trạng từng bit (`sha256_before == sha256_after`).

---

## 2. KIỂM TOÁN VÀ ĐỐI SOÁT THỜI LƯỢNG CHÍNH XÁC (DECIMAL PRECISION DURATION AUDIT)

Đối soát số học cấp độ `Decimal` giữa 3 đại lượng thời lượng kỹ thuật:
1. `DECODED_DURATION`: Thời lượng khung hình giải mã thực tế ($\text{Decoded Frames} / \text{FPS}$).
2. `METADATA_DERIVED_DURATION`: Thời lượng danh nghĩa tính từ trường container metadata ($\text{CAP_PROP_FRAME_COUNT} / \text{FPS}$).
3. `CONTAINER_DURATION`: Thời lượng container header do bộ tách luồng (demuxer) của FFmpeg đọc trực tiếp từ container MP4 (`Duration: HH:MM:SS.xx`).

### 2.1. Bảng đối soát thời lượng chi tiết từng video:

| Video ID | FPS | Decoded Frames | CAP_PROP_FRAME_COUNT | DECODED_DURATION (s) | METADATA_DERIVED_DURATION (s) | CONTAINER_DURATION (s) | Container Time String | Chênh lệch (Meta - Container) |
|---|:---:|---:|---:|---:|---:|---:|:---:|---:|
| **VN_NEG_03** | 30.0 | 1,053 | 1,053 | 35.10 | 35.10 | 35.10 | `00:00:35.10` | 0.00 s |
| **VN_NEG_42** | 25.0 | 8,038 | 8,041 | 321.52 | 321.64 | 321.64 | `00:05:21.64` | 0.00 s |
| **VN_NEG_43** | 30.0 | 1,461 | 1,464 | 48.70 | 48.80 | 48.80 | `00:00:48.80` | 0.00 s |
| **VN_NEG_44** | 25.0 | 8,050 | 8,053 | 322.00 | 322.12 | 322.10 | `00:05:22.10` | +0.02 s |
| **VN_NEG_45** | 25.0 | 4,695 | 4,698 | 187.80 | 187.92 | 187.91 | `00:03:07.91` | +0.01 s |
| **VN_NEG_46** | 25.0 | 10,809 | 10,812 | 432.36 | 432.48 | 432.47 | `00:07:12.47` | +0.01 s |
| **VN_NEG_47** | 30.0 | 98,603 | 98,609 | 3286.77 | 3286.97 | 3286.98 | `00:54:46.98` | -0.01 s |
| **VN_NEG_49** | 25.0 | 1,324 | 1,326 | 52.96 | 53.04 | 53.05 | `00:00:53.05` | -0.01 s |
| **VN_NEG_50** | 25.0 | 3,305 | 3,308 | 132.20 | 132.32 | 132.30 | `00:02:12.30` | +0.02 s |
| **VN_NEG_51** | 25.0 | 1,687 | 1,690 | 67.48 | 67.60 | 67.59 | `00:01:07.59` | +0.01 s |
| **VN_NEG_52** | 25.0 | 2,123 | 2,126 | 84.92 | 85.04 | 85.05 | `00:01:25.05` | -0.01 s |
| **VN_NEG_53** | 25.0 | 1,877 | 1,880 | 75.08 | 75.20 | 75.20 | `00:01:15.20` | 0.00 s |
| **TỔNG CỘNG** | — | **143,025** | **143,060** | **5046.89 s** | **5048.23 s** | **5048.19 s** | — | **+0.04 s** |

### 2.2. Bóc tách nguồn gốc toán học của chênh lệch 0.04 giây (+0.04 s):
Giữa `METADATA_DERIVED_DURATION` (**5,048.23 giây**) và `CONTAINER_DURATION` (**5,048.19 giây**) tồn tại khoảng chênh lệch đúng **+0.04 giây**.\
Qua đối soát chi tiết cấp độ từng tệp, chênh lệch này **không phải lỗi số học hay lỗi giải mã**, mà bắt nguồn từ quy ước làm tròn thời lượng container ở cấp độ mili-giây (container timebase rounding) của MP4 muxer so với phép chia nguyên mẫu $\frac{\text{CAP_PROP}}{\text{FPS}}$:

1. **VN_NEG_44:** Metadata $\frac{8053}{25} = 322.12\text{ s}$ vs Container $322.10\text{ s} \rightarrow \mathbf{+0.02\text{ s}}$
2. **VN_NEG_45:** Metadata $\frac{4698}{25} = 187.92\text{ s}$ vs Container $187.91\text{ s} \rightarrow \mathbf{+0.01\text{ s}}$
3. **VN_NEG_46:** Metadata $\frac{10812}{25} = 432.48\text{ s}$ vs Container $432.47\text{ s} \rightarrow \mathbf{+0.01\text{ s}}$
4. **VN_NEG_47:** Metadata $\frac{98609}{30} = 3286.97\text{ s}$ vs Container $3286.98\text{ s} \rightarrow \mathbf{-0.01\text{ s}}$
5. **VN_NEG_49:** Metadata $\frac{1326}{25} = 53.04\text{ s}$ vs Container $53.05\text{ s} \rightarrow \mathbf{-0.01\text{ s}}$
6. **VN_NEG_50:** Metadata $\frac{3308}{25} = 132.32\text{ s}$ vs Container $132.30\text{ s} \rightarrow \mathbf{+0.02\text{ s}}$
7. **VN_NEG_51:** Metadata $\frac{1690}{25} = 67.60\text{ s}$ vs Container $67.59\text{ s} \rightarrow \mathbf{+0.01\text{ s}}$
8. **VN_NEG_52:** Metadata $\frac{2126}{25} = 85.04\text{ s}$ vs Container $85.05\text{ s} \rightarrow \mathbf{-0.01\text{ s}}$
9. Bốn video còn lại (`VN_NEG_03`, `VN_NEG_42`, `VN_NEG_43`, `VN_NEG_53`): Chênh lệch đúng bằng **0.00 s**.

$$\sum \Delta = (+0.02) + (+0.01) + (+0.01) + (-0.01) + (-0.01) + (+0.02) + (+0.01) + (-0.01) = \mathbf{+0.04\text{ giây}}$$

Phép tính hoàn toàn khớp chính xác 100% về mặt toán học.

---

## 3. PHÂN TÍCH QUAN HỆ GIỮA STREAM START TIME VÀ DELTA 35 FRAMES

### 3.1. Đánh giá lại nhận định về mốc thời gian bắt đầu luồng:
Trước đây có giả thuyết cho rằng: *"11 video có stream start time trễ đúng 1 frame so với container giải thích toàn bộ hiện tượng lệch frame"*.\
**Báo cáo này chính thức bác bỏ nhận định quy kết toàn bộ delta vào start time và chuẩn hóa như sau:**

- Trích xuất từ FFmpeg demuxer cho thấy:
  - `VN_NEG_03`: `start: 0.000000 s` (Delta = 0 frame).
  - 9 video có tốc độ 25 fps (`VN_NEG_42`, `44`, `45`, `46`, `49`, `50`, `51`, `52`, `53`): `start: 0.040000 s`, tương ứng đúng $\mathbf{1\text{ frame}}$ tại 25 fps ($1 / 25 = 0.04\text{ s}$).
  - 2 video có tốc độ 30 fps (`VN_NEG_43`, `VN_NEG_47`): `start: 0.033333 s`, tương ứng đúng $\mathbf{1\text{ frame}}$ tại 30 fps ($1 / 30 = 0.033333\text{ s}$).
- **Kết luận:** Start time trễ chỉ giải thích được **duy nhất 1 frame** ở phần đầu luồng (audio pre-roll offset) cho mỗi video trong số 11 video (tổng cộng $11 \times 1 = 11\text{ frames}$).

### 3.2. Bảng phân rã chi tiết số frame thiếu từng video:

| Video ID | FPS | Tổng Delta (CAP_PROP - Decoded) | Số frame giải thích bởi Start Delay ($t_{\text{start}} \times \text{FPS}$) | Số frame còn lại ở cuối luồng / đệm giải mã | Trạng thái xác thực phần frame còn lại |
|---|:---:|:---:|:---:|:---:|:---:|
| **VN_NEG_03** | 30.0 | 0 frames | 0 frame (0.0000s) | **0 frames** | `N/A (Delta = 0)` |
| **VN_NEG_42** | 25.0 | 3 frames | 1 frame (0.0400s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_43** | 30.0 | 3 frames | 1 frame (0.0333s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_44** | 25.0 | 3 frames | 1 frame (0.0400s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_45** | 25.0 | 3 frames | 1 frame (0.0400s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_46** | 25.0 | 3 frames | 1 frame (0.0400s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_47** | 30.0 | 6 frames | 1 frame (0.0333s) | **5 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_49** | 25.0 | 2 frames | 1 frame (0.0400s) | **1 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_50** | 25.0 | 3 frames | 1 frame (0.0400s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_51** | 25.0 | 3 frames | 1 frame (0.0400s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_52** | 25.0 | 3 frames | 1 frame (0.0400s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **VN_NEG_53** | 25.0 | 3 frames | 1 frame (0.0400s) | **2 frames** | `UNVERIFIED (Thiếu PTS/DTS dump)` |
| **TỔNG CỘNG** | — | **35 frames** | **11 frames** | **24 frames** | **UNVERIFIED (24 frames)** |

### 3.3. Phân loại kỹ thuật cho 24 frame còn lại:
- **Số frame được giải thích bằng bằng chứng trực tiếp:** **11 frames** (do video stream start offset 0.04s / 0.0333s).
- **Số frame còn lại:** **24 frames** (phân bố: 1 video thiếu 1 frame, 9 video thiếu 2 frames, 1 video thiếu 5 frames).
- **Bản chất kỹ thuật:** Do hiện tại công cụ `ffprobe` không khả dụng (`TOOL_UNAVAILABLE`) để xuất toàn bộ bảng gói tin `pts_time`, `dts_time` và `flags`, dự án **TUYỆT ĐỐI KHÔNG ĐOÁN MÒ** hay khẳng định 24 frame này là "B-frame reordering delay", "encoder padding" hay "trailing packet omission".
- **Phân loại khoa học:** Toàn bộ 24 frame này được phân loại chính thức là **`UNVERIFIED`**.

---

## 4. BẢNG PHÂN LOẠI TOÀN DIỆN CÁC MỤC BẰNG CHỨNG (EVIDENCE TAXONOMY)

Tuân thủ quy chuẩn kiểm toán khoa học của Đề cương NCKH, tất cả các kết luận được phân loại vào 4 cấp độ bằng chứng:

| Cấp độ bằng chứng | Hạng mục xác minh | Căn cứ / Bằng chứng thực tế |
|---|---|---|
| **`VERIFIED`** | Phiên bản & tệp thực thi FFmpeg | `FFmpeg 9.0.2` tại `D:\DACN_NCKH\.venv\lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe` |
| **`VERIFIED`** | Thực thi sạch & Exit Code | Toàn bộ 12 video đạt Exit Code 0, Stderr sạch 100%, 0 lỗi NAL, 0 lỗi đứt luồng (`task-8947.log`) |
| **`VERIFIED`** | Decoder Parity 100% | $\sum \text{FFmpeg Decoded} = \sum \text{OpenCV Decoded} = \mathbf{143,025\text{ frames}}$ khớp tuyệt đối từng frame |
| **`VERIFIED`** | Bảo toàn tệp nguồn | Mã băm SHA-256 của cả 12 tệp trước và sau kiểm toán trùng khớp 100% với Manifest |
| **`VERIFIED`** | Start delay = 1 frame | Trích xuất metadata dòng `start 0.040000` (25fps) và `start 0.033333` (30fps) giải thích đúng 11 frames |
| **`VERIFIED`** | Phép tính chênh lệch thời lượng | `DECODED_DURATION = 5,046.89 s`, `METADATA_DERIVED = 5,048.23 s`, `CONTAINER = 5,048.19 s`, Delta = +0.04 s |
| **`VERIFIED`** | Trạng thái kết thúc luồng | 12/12 video đạt trạng thái **`NORMAL_EOF`** (không có video nào bị lỗi luồng như `VN_NEG_48`) |
| **`SUPPORTED`** | Metadata Frame Count (`CAP_PROP`) | Giá trị 143,060 frames do OpenCV backend lấy từ cấu trúc `stsz`/`stts` của container MP4 |
| **`SUPPORTED`** | Container Duration | Giá trị 5,048.19 s do FFmpeg demuxer đọc từ header `moov/mvhd` |
| **`UNVERIFIED`** | 24 frames đuôi luồng còn lại | Chưa có bảng dump packet-level PTS/DTS để kết luận chính xác cơ chế suy giảm ở đuôi luồng |
| **`UNVERIFIED`** | Giả thuyết B-frame delay | Cần dump phân tích packet flags (I/P/B frame ordering) để xác thực |
| **`EVIDENCE_MISSING`** | Công cụ `ffprobe` | Nhị phân `ffprobe.exe` không khả dụng trong hệ thống và PATH (`TOOL_UNAVAILABLE`) |
| **`EVIDENCE_MISSING`** | Bảng xuất PTS/DTS chi tiết | Không thể kết xuất tự động bảng PTS/DTS khi thiếu ffprobe mà không cài thêm công cụ ngoài |

---

## 5. XÁC NHẬN BẢO TOÀN TÀI SẢN NGHIÊN CỨU & KHÔNG BIẾN ĐỔI HỆ THỐNG

1. **Bảo toàn Git:**
   - Số commit mới: **0 commit**.
   - Không thực hiện bất kỳ lệnh `git commit`, `git push`, `git reset`, `git checkout`, `git clean` hay xóa tệp.
   - Nhánh Git giữ nguyên trạng `fix-4`.
2. **Bảo toàn dữ liệu nguồn:**
   - Toàn bộ 12 tệp video trong `datasets/negative_videos/` giữ nguyên vẹn mã băm SHA-256.
   - Các tệp dữ liệu kiểm định: `events.jsonl`, `data/negative_videos_manifest.json`, `datasets/vn_dataset/split_manifest.csv` **nguyên vẹn 100%**.
   - Các báo cáo lịch sử được lưu trữ nguyên vẹn, không chỉnh sửa hay ghi đè.

---

## 6. KHÓA CỨNG CỔNG KIỂM ĐỊNH (VALIDATION GATE STATUS)

Theo đúng quy chuẩn nghiên cứu khoa học và Đề cương NCKH:
Việc chứng minh 12 video Cohort 12 đạt độ toàn vẹn kỹ thuật giải mã (`NORMAL_EOF`, 143,025 frames) là điều kiện cần về mặt kỹ thuật, nhưng **CHƯA ĐỦ** để tự động mở cổng kiểm định. Cổng kiểm định tiếp tục được khóa cứng:

$$\mathbf{Validation\ Gate} = \mathbf{BLOCKED}$$
$$\mathbf{Admissible\ FAR\ Exposure} = \mathbf{0.00\text{ s}} \quad / \quad \mathbf{18,000.00\text{ s}}$$
$$\mathbf{Phase\ 3\ Eligible} = \mathbf{false}$$

**Điều kiện tiên quyết để xem xét mở cổng:**
1. Có chữ ký phê duyệt thực tế của Người thẩm định trên toàn bộ các biểu mẫu thẩm định con người (Human Review Records) theo mẫu thống nhất [HUMAN_REVIEW_UNIFIED_FORM_TEMPLATE.md](file:///d:/DACN_NCKH/HUMAN_REVIEW_UNIFIED_FORM_TEMPLATE.md).
2. Xử lý triệt để bài toán thâm hụt cấu trúc thời lượng FAR ($18,000\text{ s} - 14,839.69\text{ s} = 3,160.31\text{ s}$) theo quy chuẩn Đề cương NCKH.
