# BÁO CÁO ĐỐI SOÁT VÀ CHUẨN HÓA NGUỒN TỔNG FRAME COHORT 12
# FIREWATCH — FINAL AUDIT REPORT NORMALIZATION ADDENDUM

**Dự án:** Nghiên cứu ứng dụng computer vision để phát hiện và cảnh báo cháy từ hình ảnh camera giám sát (**FIREWATCH**)\
**Thư mục làm việc:** `D:\DACN_NCKH`\
**Nhánh Git:** `fix-4` (Ahead 4 commits so với origin, 0 commit mới)\
**Thời điểm chuẩn hóa:** 28/11/2026 23:36:00 +07:00\
**Tập tin sổ cái máy sinh (Machine-Readable Ledgers):**
- Sổ cái JSON: [cohort12_frame_count_audit_ledger.json](file:///d:/DACN_NCKH/cohort12_frame_count_audit_ledger.json)
- Sổ cái CSV: [cohort12_frame_count_audit_ledger.csv](file:///d:/DACN_NCKH/cohort12_frame_count_audit_ledger.csv)
- Manifest đối chiếu: [data/negative_videos_manifest.json](file:///d:/DACN_NCKH/data/negative_videos_manifest.json)
- Phân hoạch gốc: [datasets/vn_dataset/split_manifest.csv](file:///d:/DACN_NCKH/datasets/vn_dataset/split_manifest.csv)

---

## 1. TỔNG HỢP KẾT QUẢ VÀ TRẠNG THÁI KIỂM TOÁN CHUẨN HÓA

> [!WARNING]
> Tuân thủ nguyên tắc liêm chính học thuật, báo cáo này **KHÔNG TUYÊN BỐ "TOÀN BỘ KIỂM TOÁN PASS"** do nguồn gốc con số `148,032` mang trạng thái chuẩn hóa **PROVENANCE_UNVERIFIED**. Chỉ các phép tính và số liệu có bằng chứng nhị phân xác thực mới được xếp loại **PASS**.

| Hạng mục kiểm toán | Trạng thái chuẩn hóa | Kết quả đối soát khoa học | Minh chứng nhị phân & Tệp kiểm tra |
|---|:---:|---|---|
| **1. Xác minh frame từng video Cohort 12** | **PASS** | Cả 12 video đều được đọc và đối chiếu độc lập giữa container header và giải mã tuần tự `VideoCapture.read()`. | File MP4 vật lý, [cohort12_frame_count_audit_ledger.json](file:///d:/DACN_NCKH/cohort12_frame_count_audit_ledger.json) |
| **2. Tái tính toán số liệu tổng hợp** | **PASS** | Tổng `DECODED_FRAME_COUNT` = **143,025 frames**. Tổng `CAP_PROP_FRAME_COUNT` = **143,060 frames**. Sai lệch: **35 frames** ($1.3400\text{ s}$). | Script Python tính toán trực tiếp từ mảng số liệu nhị phân |
| **3. Xử lý con số tổng 148,032** | **INCORRECT AGGREGATE** | Giá trị 148,032 là một tổng gộp sai (incorrect aggregate), không được hỗ trợ bởi 12 dòng dữ liệu thực tế ($143,025 \ne 148,032$). | Bảng 12 video thực tế trong [cohort12_frame_count_audit_ledger.csv](file:///d:/DACN_NCKH/cohort12_frame_count_audit_ledger.csv) |
| **4. Truy vết nguồn gốc con số 148,032** | **PROVENANCE_UNVERIFIED** | Script nền tảng `audit_cohort12_direct.py` chỉ tính tổng giây, không tính tổng frame. Transcript bước 8756 không chứa log tính toán trung gian nên nguồn gốc chính xác của 148,032 không thể xác minh trực tiếp. | Transcript hệ thống bước 8743–8756, rà soát toàn bộ tệp JSON/CSV |
| **5. Bảo toàn dữ liệu nghiên cứu** | **PASS** | 0 commit mới, 0 push/clean/reset, không sửa video, manifest, split hay ground truth. Validation Gate tiếp tục **BLOCKED**. | `git status`, `git diff`, kiểm tra hash SHA-256 64 ký tự |

---

## 2. PHÂN BIỆT RÕ RÀNG HAI LOẠI FRAME COUNT VÀ PHƯƠNG PHÁP ĐO

Nhằm loại bỏ hoàn toàn sự nhập nhằng về thuật ngữ, dự án phân tách tường minh hai khái niệm:

1. **`CAP_PROP_FRAME_COUNT` (Metadata Frame Count):**
   - **Định nghĩa:** Số lượng mẫu/khung hình được khai báo trong tiêu đề tệp (container header metadata, cụ thể là bảng mẫu `stsz` hoặc hộp `moov`/`tkhd` của định dạng MP4).
   - **Phương pháp thu thập:** Gọi lệnh `cap.get(cv2.CAP_PROP_FRAME_COUNT)` qua OpenCV 4.10.0.
   - **Đặc điểm:** Không giải mã từng khung hình hình ảnh; chỉ phản ánh thông tin chỉ mục do bộ đóng gói tệp (muxer) ghi lại.

2. **`DECODED_FRAME_COUNT` (Decoded Frame Count):**
   - **Định nghĩa:** Số lượng khung hình thực tế được giải mã thành công từ luồng video sơ cấp (elementary stream) từ đầu tệp cho đến khi gặp điểm kết thúc tệp (`EOF`).
   - **Phương pháp thu thập:** Thực thi vòng lặp tuần tự `while True: ret, frame = cap.read(); if not ret: break; count += 1` qua OpenCV 4.10.0 (giải nén từng mảng điểm ảnh đầy đủ). Phương pháp đọc kiểm chứng phụ trợ qua `cap.grab()` (chỉ giải nén gói tin phân tích cú pháp không chuyển đổi không gian màu BGR) cũng cho kết quả tương đương chính xác từng frame.

---

## 3. BẢNG DỮ LIỆU ĐỐI SOÁT CHUẨN HÓA 12 VIDEO COHORT 12

Dữ liệu dưới đây được lưu trữ đồng bộ dưới định dạng máy đọc tại [cohort12_frame_count_audit_ledger.json](file:///d:/DACN_NCKH/cohort12_frame_count_audit_ledger.json) và [cohort12_frame_count_audit_ledger.csv](file:///d:/DACN_NCKH/cohort12_frame_count_audit_ledger.csv), ghi nhận đầy đủ mã băm SHA-256 64 ký tự hex:

| STT | Video ID | SHA-256 (64 ký tự hex đầy đủ) | FPS | CAP_PROP_FRAME_COUNT (Container) | DECODED_FRAME_COUNT (Giải mã `read()`) | Container Duration (s) | Decoded Duration (s) | Delta Frames (`Container - Decoded`) | Delta Duration (s) |
|:---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 01 | **VN_NEG_03** | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | 30.0 | 1,053 | 1,053 | 35.10 | 35.10 | 0 | 0.00 |
| 02 | **VN_NEG_42** | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` | 25.0 | 8,041 | 8,038 | 321.64 | 321.52 | 3 | +0.12 |
| 03 | **VN_NEG_43** | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | 30.0 | 1,464 | 1,461 | 48.80 | 48.70 | 3 | +0.10 |
| 04 | **VN_NEG_44** | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | 25.0 | 8,053 | 8,050 | 322.12 | 322.00 | 3 | +0.12 |
| 05 | **VN_NEG_45** | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | 25.0 | 4,698 | 4,695 | 187.92 | 187.80 | 3 | +0.12 |
| 06 | **VN_NEG_46** | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` | 25.0 | 10,812 | 10,809 | 432.48 | 432.36 | 3 | +0.12 |
| 07 | **VN_NEG_47** | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | 30.0 | 98,609 | 98,603 | 3286.97 | 3286.77 | 6 | +0.20 |
| 08 | **VN_NEG_49** | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` | 25.0 | 1,326 | 1,324 | 53.04 | 52.96 | 2 | +0.08 |
| 09 | **VN_NEG_50** | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` | 25.0 | 3,308 | 3,305 | 132.32 | 132.20 | 3 | +0.12 |
| 10 | **VN_NEG_51** | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | 25.0 | 1,690 | 1,687 | 67.60 | 67.48 | 3 | +0.12 |
| 11 | **VN_NEG_52** | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | 25.0 | 2,126 | 2,123 | 85.04 | 84.92 | 3 | +0.12 |
| 12 | **VN_NEG_53** | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` | 25.0 | 1,880 | 1,877 | 75.20 | 75.08 | 3 | +0.12 |
| — | **TỔNG CỘNG** | — | — | **143,060** | **143,025** | **5,048.23 s** | **5,046.89 s** | **35** | **+1.3400 s** |

---

## 4. KẾT LUẬN SỐ LIỆU ĐÃ ĐỐI SOÁT CHUẨN XÁC

Từ dữ liệu nhị phân đọc trực tiếp qua Python:
1. **Tổng số frame giải mã thực tế (`DECODED_FRAME_COUNT`):**
   $$1,053 + 8,038 + 1,461 + 8,050 + 4,695 + 10,809 + 98,603 + 1,324 + 3,305 + 1,687 + 2,123 + 1,877 = \mathbf{143,025\text{ frames}}$$
2. **Tổng số frame container (`CAP_PROP_FRAME_COUNT`):**
   $$1,053 + 8,041 + 1,464 + 8,053 + 4,698 + 10,812 + 98,609 + 1,326 + 3,308 + 1,690 + 2,126 + 1,880 = \mathbf{143,060\text{ frames}}$$
3. **Chênh lệch container và giải mã thực tế (`Delta frames`):**
   $$\Delta_{\text{frames}} = 143,060 - 143,025 = \mathbf{35\text{ frames}}$$
4. **Chênh lệch thời lượng (`Duration Delta`):**
   $$\Delta_{\text{sec}} = 5,048.23\text{ s} - 5,046.89\text{ s} = \mathbf{1.3400\text{ giây}}$$
   (Quy đổi tương ứng: $\frac{26\text{ frames}}{25.0} + \frac{9\text{ frames}}{30.0} = 1.0400 + 0.3000 = \mathbf{1.3400\text{ s}}$).
5. **Tính bất biến của dữ liệu nguồn:** Giữ nguyên 100% video gốc, tệp `events.jsonl`, `negative_videos_manifest.json` và `split_manifest.csv`. Không có bất kỳ can thiệp sửa đổi nào đối với tài nguyên nghiên cứu.

---

## 5. CHUẨN HÓA KẾT LUẬN VỀ CON SỐ 148,032 VÀ CHÊNH LỆCH 5,007 FRAMES

1. **Bản chất của con số 148,032:**
   - Số `148,032` xuất hiện tại bảng tổng hợp của báo cáo `FIREWATCH_FINAL_AUDIT_DEFECT_RESOLUTION.md` là một **tổng gộp sai (incorrect aggregate)**.
   - Con số này **hoàn toàn không được hỗ trợ bởi 12 dòng dữ liệu thực tế** của bảng chi tiết (tổng 12 dòng là 143,025, chênh lệch đúng 5,007 frames).
2. **Xác định trạng thái truy vết nguồn gốc (Provenance):**
   - Quá trình kiểm tra transcript hệ thống tại bước 8743–8756 cho thấy kịch bản Python `audit_cohort12_direct.py` chỉ tính tổng thời lượng giây mà không lập trình tính tổng frame.
   - Khi mô hình AI soạn thảo văn bản bảng Markdown tại bước 8756, transcript không lưu lại vết tính toán trung gian hay câu lệnh giải thích nguồn phát sinh của số 148,032.
   - Rà soát toàn bộ kho lưu trữ (tất cả các tệp `.json`, `.csv`, `.py` và lịch sử Git commit) xác nhận không có tệp dữ liệu nào chứa con số 148,032 hoặc một tập hợp video có tổng bằng 5,007 frames.
   - Do đó, theo chuẩn mực kiểm toán không suy đoán, nguồn gốc phát sinh chính xác của con số `148,032` được phân loại chuẩn hóa duy nhất là: **`PROVENANCE_UNVERIFIED`**.
   - Bãi bỏ việc sử dụng đồng thời hai trạng thái trái ngược nhau (`CONFIRMED` và `UNVERIFIED`) cho cùng một vấn đề.

---

## 6. BẢO TOÀN NGHIÊN CỨU & KHÓA CỔNG KIỂM ĐỊNH

- **Bảo toàn lịch sử:** Các báo cáo kiểm toán trước đó ([FIREWATCH_FINAL_FORENSIC_RECONCILIATION.md](file:///d:/DACN_NCKH/FIREWATCH_FINAL_FORENSIC_RECONCILIATION.md), [FIREWATCH_FINAL_AUDIT_DEFECT_RESOLUTION.md](file:///d:/DACN_NCKH/FIREWATCH_FINAL_AUDIT_DEFECT_RESOLUTION.md)) được bảo tồn nguyên trạng làm bằng chứng lịch sử quá trình rà soát.
- **Trạng thái Git:** Nhánh `fix-4`, không thực hiện bất kỳ lệnh commit, push, reset, checkout hay clean nào.
- **Tính toàn vẹn thẩm định:** Tuyệt đối không tạo dữ liệu Human Review giả lập, không điền tên người đánh giá hay phê duyệt giả định.
- **Trạng thái Cổng kiểm định:**
  $$\mathbf{Validation\ Gate} = \mathbf{BLOCKED}$$
  $$\mathbf{Admissible\ FAR\ Exposure} = \mathbf{0.00\text{ s}} \quad / \quad \mathbf{18,000.00\text{ s}}$$
  $$\mathbf{Phase\ 3\ Eligible} = \mathbf{false}$$
  Cổng tiếp tục được khóa cứng cho đến khi Người đánh giá độc lập hoàn tất biểu mẫu thẩm định thực tế theo kế hoạch [COHORT12_NEXT_ACTIONS.md](file:///d:/DACN_NCKH/COHORT12_NEXT_ACTIONS.md).
