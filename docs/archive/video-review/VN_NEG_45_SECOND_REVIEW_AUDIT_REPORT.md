# BÁO CÁO KIỂM TOÁN THẨM ĐỊNH CON NGƯỜI ĐỘC LẬP LẦN HAI (SECOND REVIEW AUDIT REPORT)
## Video: VN_NEG_45 | Validation Negative Cohort
### Mã tài liệu: AUDIT_SECOND_REVIEW_VN_NEG_45_01

- **Thời điểm kiểm toán:** 2026-11-26T16:04:00+07:00
- **Mã ứng viên kiểm toán:** `VN_NEG_45`
- **Tệp video chính thức:** `D:\Validation_Negative_12_Videos\01_Candidates_12\VN_NEG_45.mp4`
- **Mã băm SHA-256:** `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28`
- **Thời lượng video chính thức:** 187.92 giây container (03:07.92) / 187.80 giây bitstream (03:07.80)
- **Tệp biểu mẫu được kiểm toán:** `VN_NEG_45_SECOND_REVIEW_FORM.md`
- **Trạng thái kiểm toán kết quả:** **FAIL / THIẾU THÔNG TIN ĐÁNH GIÁ THỰC TẾ (MISSING INPUTS)**
- **Quyết định kiểm soát:** **TIẾP TỤC KHÓA PENDING_REVIEW & DUY TRÌ VALIDATION GATE BLOCKED**

---

## 1. Kết Quả Kiểm Toán Chi Tiết Từng Hạng Mục (Audit Checklist)

Hệ thống đã thực hiện kiểm tra đối soát trực tiếp nội dung file `VN_NEG_45_SECOND_REVIEW_FORM.md` tại cả hai vị trí (`03_Review_Evidence\` và `d:\DACN_NCKH\`):

| STT | Hạng mục kiểm toán | Yêu cầu kiểm tra | Hiện trạng thực tế trong biểu mẫu | Kết luận kiểm toán |
|:---:|:---|:---|:---|:---:|
| 1 | **Reviewer ID** | Phải được cung cấp thực tế | Vẫn là dòng để trống: `__________________________` | **FAIL (Chưa cung cấp)** |
| 2 | **Thời gian đánh giá** | Phải có thời gian bắt đầu & kết thúc | Vẫn là dòng để trống: `__________________________` | **FAIL (Chưa cung cấp)** |
| 3 | **Xác nhận xem video** | Đã xem toàn bộ và liên tục | Các ô chọn `[ ] YES / [ ] NO` chưa được tích chọn | **FAIL (Chưa tích chọn)** |
| 4 | **Đường dẫn & SHA-256** | Đúng tệp chính thức và mã băm | Khớp $100\%$ đường dẫn chính thức và SHA-256 `0e6a343c...` | **PASS (Hợp lệ)** |
| 5 | **Thời lượng video** | Khai báo chuẩn 187.92 giây | Đúng $187.92\text{ s}$ container ($03:07.92$) | **PASS (Hợp lệ)** |
| 6 | **Kết quả YES / NO / UNKNOWN** | Chọn một kết luận độc lập | Chưa có ô nào được tích chọn (`[ ] NO`, `[ ] YES`, `[ ] UNKNOWN`) | **FAIL (Chưa có kết luận)** |
| 7 | **Mốc timestamp nghi vấn** | Nằm trong dải 00:00.00 – 03:07.92 | Để trống, chưa có mốc thời gian nào được ghi nhận | **FAIL (Chưa điền)** |
| 8 | **Mô tả hiện tượng** | Mô tả khách quan nội dung quan sát | Để trống hoàn toàn 3 dòng kẻ | **FAIL (Chưa điền)** |
| 9 | **Chữ ký / Bằng chứng xác thực** | Có chữ ký hoặc mã xác thực | Để trống dòng chữ ký; `NOT PROVIDED` | **FAIL (Chưa cung cấp)** |
| 10 | **Trạng thái can thiệp của AI** | Tuyệt đối không tự điền thay | Giữ nguyên mẫu trắng, AI không tự điền | **PASS (Tuân thủ)** |

---

## 2. Đối Chiếu Kết Quả Với Người Đánh Giá Thứ Nhất (REVIEWER_01)

- **Hồ sơ đợt 1 (`REVIEWER_01`):**
  - Đã xem hết toàn bộ video liên tục $187.92\text{ s}$.
  - Phân loại: `UNKNOWN` ("Chưa đủ cơ sở kết luận").
  - Mốc thời gian: Có các mốc ngoài dải `04:10–06:20` (nguồn gốc: `UNKNOWN`).
  - Đề xuất: Cần người thứ hai thẩm định chéo độc lập.
- **Hồ sơ đợt 2 (Second Review):**
  - **Hiện trạng:** Tệp biểu mẫu `VN_NEG_45_SECOND_REVIEW_FORM.md` hiện tại **hoàn toàn là biểu mẫu trắng, chưa có dữ liệu phản hồi thực tế từ người đánh giá thứ hai**.
  - **Đánh giá mâu thuẫn / đồng thuận:** Do chưa có kết quả từ Second Reviewer, hiện tại **chưa có cơ sở dữ liệu để so sánh mức độ đồng thuận hay bất đồng** giữa hai người đánh giá.
  - **Nguyên tắc khoa học:** Tuyệt đối không suy đoán kết quả từ Contact Sheet hay từ lời kể của Reviewer 01; không ép Second Reviewer phải đồng thuận với Reviewer 01.

---

## 3. Xử Lý Khi Thiếu Thông Tin Theo Quy Tắc Kiểm Toán

Căn cứ quy định kiểm toán bắt buộc:
> *"Nếu thiếu thông tin hoặc có mâu thuẫn, giữ trạng thái `PENDING_REVIEW` và lập báo cáo yêu cầu làm rõ. Không tự sửa câu trả lời, không tự tạo chữ ký, Reviewer ID hoặc thời gian."*

Hệ thống thực thi các biện pháp kiểm soát sau:
1. **Duy trì tuyệt đối trạng thái chờ:**
   - `reviewer_decision` tiếp tục giữ: **`PENDING_REVIEW`** (Tuyệt đối không tự ý chuyển `ACCEPTED`).
   - `review_classification` tiếp tục giữ: **`PENDING`** (Tuyệt đối không tự ý chuyển `NEGATIVE`).
   - `admissible_far_sec` tiếp tục giữ: **`0.00 giây`** (Không tính bất kỳ giây nào vào FAR).
2. **Duy trì kích hoạt cả 2 cờ kiểm toán:**
   - **`TIMESTAMP_OUT_OF_RANGE_REVIEW_REQUIRED`:** **`ACTIVE`**.
   - **`REVIEW_CLASSIFICATION_CLARIFICATION_REQUIRED`:** **`ACTIVE`**.
3. **Validation Gate:** Tiếp tục khóa cứng ở trạng thái **`BLOCKED`** (`phase_3_eligible = false`).

---

## 4. Danh Sách Các Thông Tin Cần Second Reviewer Thực Tế Điền Vào Biểu Mẫu

Để hoàn tất việc thẩm định đợt 2, người đánh giá thứ hai cần mở file `VN_NEG_45_SECOND_REVIEW_FORM.md` (hoặc gửi nội dung trực tiếp qua đoạn chat) và cung cấp đầy đủ:

```markdown
THÔNG TIN SECOND REVIEW CẦN CUNG CẤP:
1. Reviewer ID của người thứ hai: (Ví dụ: REVIEWER_02)
2. Thời gian bắt đầu và kết thúc xem video: (Ví dụ: 16:00:00 - 16:03:30)
3. Xác nhận đã xem:
   - Đã xem toàn bộ video 187.92s: [ YES / NO ]
   - Xem liên tục không tua: [ YES / NO ]
4. Kết luận phân loại độc lập:
   [ ] NO (Hoàn toàn không có khói lửa, âm tính sạch)
   [ ] YES (Có khói thật hoặc lửa thật)
   [ ] UNKNOWN (Chưa thể kết luận chắc chắn)
5. Mốc thời gian nghi vấn (nếu có, từ 00:00 đến 03:07): (Ghi NONE nếu không có)
6. Mô tả hiện tượng quan sát thực tế trong video:
7. Chữ ký hoặc xác nhận: (Ghi mã xác nhận hoặc NOT PROVIDED)
```

---

## 5. Xác Nhận Bảo Toàn Hệ Thống

- **Bảo toàn dữ liệu gốc:** Không sửa Ground Truth, `events.jsonl`, `split_manifest.csv`, `data/negative_videos_manifest.json`, Cohort hay video gốc.
- **Bảo toàn lịch sử:** Giữ nguyên vẹn toàn bộ hồ sơ ban đầu, Amendment 01 và Amendment 02.
- **Git:** Không thực hiện bất kỳ lệnh `git commit` hay `git push` nào.
- **Trạng thái video khác:** Video `VN_NEG_44` tiếp tục giữ nguyên chế độ `HOLD`.
- **Mô hình:** Không chạy Phase 3, Grid Search, Ablation hay Tuning.
