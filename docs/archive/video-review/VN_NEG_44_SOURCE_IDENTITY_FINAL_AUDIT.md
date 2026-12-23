# BÁO CÁO KIỂM TOÁN ĐỐI SOÁT CUỐI CÙNG VỀ DANH TÍNH NGUỒN VIDEO: VN_NEG_44
## Dự Án Nghiên Cứu Computer Vision Phát Hiện Cháy FireWatch

- **Thời điểm lập báo cáo:** 2026-11-26T15:01:18+07:00
- **Mã định danh ứng viên:** `VN_NEG_44`
- **Tệp video chính thức:** `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_44.mp4`
- **Trạng thái kiểm toán danh tính nguồn:** **`SOURCE_IDENTITY_REVIEW_REQUIRED`**
- **Trạng thái Validation Gate:** **`BLOCKED`** (`phase_3_eligible: false`, `admissible_far_sec: 0.00`)

---

## 1. Kết Quả Đối Chiếu SHA-256 Và Siêu Dữ Liệu Tệp Video Chính Thức

| Tiêu chí kỹ thuật | Tệp vật lý tại `01_Candidates_12\VN_NEG_44.mp4` | Manifest gốc (`data/negative_videos_manifest.json`) | Đánh giá |
|:---|:---:|:---:|:---:|
| **Tồn tại tệp** | TỒN TẠI | `datasets/negative_videos/VN_NEG_44.mp4` | **PASS** |
| **Dung lượng tệp** | 115,469,312 bytes | 115,469,312 bytes | **Khớp 100%** |
| **Mã băm SHA-256** | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | **KHỚP 100% (MATCH)** |
| **Độ phân giải** | 1920x1080 (Full HD 1080p) | 1920x1080 | **Khớp 100%** |
| **Tốc độ khung hình (FPS)** | 25.00 fps | 25.00 fps | **Khớp 100%** |
| **Số frame khai báo container** | 8,053 frames | 8,053 frames | **Khớp 100%** |
| **Số frame giải mã tuần tự** | 8,050 frames | 8,050 frames (`full_decoded_frames`) | **Khớp 100%** |
| **Sai lệch container padding** | 3 frames (0.04%, 0.12s) | `missing_frames: 3` | **Khớp chuẩn Manifest** |
| **Thời lượng track / giải mã** | 322.12s (05:22.12) / 322.00s | Không lỗi bitstream | **Toàn vẹn 100%** |

---

## 2. Kiểm Tra Nguồn Gốc Bộ Xem Trước (Preview Source Verification)

Đã xác minh toàn bộ các tệp phục vụ thẩm định trong thư mục `D:\Validation_Negative_12_Videos\03_Review_Evidence\VN_NEG_44_PREVIEW\`:

1. **Bảng Contact Sheet (`contact_sheet.jpg`):**
   - Dung lượng: 1,158,468 bytes, độ phân giải $2560 \times 1540$.
   - Được trích xuất trực tiếp $100\%$ từ `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_44.mp4`.
   - Bao gồm 16 khung hình phân bố đều từ frame 0 ($00:00.00$) đến frame 8,049 ($05:21.96$).
2. **Thư mục khung hình (`frames\`):**
   - Đủ 16 tệp ảnh JPEG nguyên gốc, có nhúng timestamp và frame number chính xác.
3. **Video xem trước tóm lược (`VN_NEG_44_PREVIEW.mp4`):**
   - Dung lượng: 16.12 MB, độ phân giải 960x540, tốc độ phát 10 fps (lấy mẫu 1 frame/giây từ nguồn gốc).
   - Thời lượng: 32.20 giây (322 frames).
   - Được sinh ra trực tiếp từ tệp chính thức `VN_NEG_44.mp4`.

---

## 3. Phân Tích Đối Chiếu Nhận Xét Của REVIEWER_01

### A. Nội dung nhận xét nguyên văn của Người Đánh Giá:
> *"Mình đã xem các khung hình trong video bạn vừa gửi. Nội dung nổi bật là một khu du lịch hoặc khu tham quan công cộng, có nhiều người đi lại, công trình kiến trúc và tượng đài. Khu vực xuất hiện nhiều màn sương trắng dày đặc, kết hợp với hệ thống đèn trang trí và ánh sáng khiến tầm nhìn bị hạn chế. Một số khung hình có ánh sáng xuyên qua màn sương, dễ tạo cảm giác giống khói.*
> *Video ghi lại cảnh một khu vực tham quan công cộng với nhiều người đi lại, các công trình kiến trúc và hệ thống đèn trang trí. Trong video xuất hiện hiện tượng sương mù dày đặc bao phủ nhiều khu vực, làm giảm tầm nhìn và che khuất một phần cảnh vật. Ánh sáng từ đèn trang trí xuyên qua màn sương tạo ra các vùng sáng mờ, có thể gây nhầm lẫn với khói trong quá trình quan sát. Nội dung cần được xem xét kỹ để phân biệt sương mù tự nhiên hoặc hiệu ứng phun sương với hiện tượng khói thực tế."*

### B. Đối chiếu trực quan trên các khung hình của tệp chính thức:
- Khi kiểm tra các khung hình trong Contact Sheet của `VN_NEG_44.mp4`:
  - Khung hình ban ngày & chiều tối: Xuất hiện khuôn viên công cộng, các công trình kiến trúc, sương mù trắng che phủ.
  - Khung hình cuối (frame 8,000 / 8,049): Xuất hiện ánh sáng đèn trang trí rực rỡ (ánh sáng xanh/vàng xuyên qua màn sương).
  - Nhận xét của người đánh giá phản ánh đúng các chi tiết thị giác có trên các khung hình preview được trích xuất từ tệp chính thức.

### C. Vấn đề nghi vấn sai lệch thời lượng và FPS (421.73s @ 30fps):
- Trong trao đổi có đề cập đến một tệp video tải lên ngoài được báo cáo có thời lượng khoảng $421.73\text{ giây}$ và FPS $30$.
- **Nguyên tắc kiểm toán khách quan:**
  1. AI tuyệt đối **không tự suy đoán hoặc kết luận** rằng người đánh giá đã xem nhầm video.
  2. AI tuyệt đối **không sửa đổi, không xóa bỏ** nhận xét nguyên văn của `REVIEWER_01`.
  3. Duy trì trạng thái cảnh báo **`SOURCE_IDENTITY_REVIEW_REQUIRED`** trong hồ sơ cho đến khi có xác nhận chính thức từ thẩm định viên.

---

## 4. Yêu Cầu Xác Minh Dành Cho Người Thẩm Định (Action Required)

Để bảo đảm tính chặt chẽ pháp lý và giải quyết triệt để nghi vấn về nguồn tệp, đề nghị người thẩm định thực hiện các bước sau:

1. **Mở trực tiếp tệp video chính thức:**
   - Đường dẫn tuyệt đối: `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_44.mp4`
   - Kiểm tra thông số trên trình phát (VLC / Media Player): Thời lượng hiển thị phải là **`05:22` ($322.12	ext{ giây}$)**, không phải `07:01` ($421.73	ext{ giây}$).
2. **Xác nhận lại nội dung:**
   - Xác nhận nội dung video đang xem có khớp hoàn toàn với nhận xét đã cung cấp hay không.
3. **Quy trình xử lý kết quả xem lại:**
   - Nếu xác nhận khớp: Hội đồng sẽ gỡ bỏ cờ `SOURCE_IDENTITY_REVIEW_REQUIRED` và chuyển sang bước ký nghiệm thu.
   - Nếu có điều chỉnh: Sẽ tạo một **biên bản bổ sung riêng (Amendment)**, tuyệt đối không ghi đè hoặc làm mất lịch sử đánh giá hiện tại.

---

## 5. Trạng Thái Nghiệm Thu & Ràng Buộc Hệ Thống

- **Trạng thái quyết định (`reviewer_decision`):** **`PENDING_REVIEW`** (Tuyệt đối không chuyển sang `ACCEPTED`).
- **Phân loại (`review_classification`):** **`PENDING`** (Tuyệt đối không chuyển sang `NEGATIVE`).
- **Xác thực chữ ký (`reviewer_signature_verified`):** **`FALSE`** (Chưa có chữ ký điện tử / chứng thư số).
- **Thời lượng FAR hợp lệ (`admissible_far_sec`):** **`0.00 giây`**.
- **Validation Gate:** Tiếp tục khóa cứng ở trạng thái **`BLOCKED`** (`phase_3_eligible: false`).
- **Bảo toàn dữ liệu:** Không sửa Ground Truth, manifest, split hay tệp video gốc. Không commit/push Git.
