# DANH MỤC RÀO CẢN VÀ THIẾU HỤT CẤU TRÚC (AUTONOMOUS BLOCKERS)
**Dự án:** FIREWATCH — Intelligent Monitoring Station (NCKH PCCC)\
**Thời điểm cập nhật:** 28/11/2026 13:42:30 +07:00\
**Tập tin đối soát tham chiếu:** [FIREWATCH_79_VIDEO_RECONCILIATION_REPORT.md](file:///d:/DACN_NCKH/FIREWATCH_79_VIDEO_RECONCILIATION_REPORT.md)\
**Nguyên tắc cốt lõi:** Phân định rõ ràng giữa những gì AI Agent đã hoàn tất và những gì tuyệt đối phụ thuộc vào con người, cổng kiểm duyệt và cấu trúc dữ liệu

---

## 1. PHÂN ĐỊNH RÕ RÀNG TRẠNG THÁI CÁC HẠNG MỤC

### 1.1. ĐÃ KIỂM CHỨNG & ĐÃ PASS (VERIFIED & PASSED - 100% HOÀN TẤT)
- **Toàn bộ 54 files kiểm thử (586 tests):** 576 PASSED, 10 SKIPPED, 0 FAILED ([exact_pytest_audit_ledger.json](file:///d:/DACN_NCKH/exact_pytest_audit_ledger.json)).
- **Cơ chế dừng worker đa camera trong `src/camera_manager.py`:** Đã xác minh 25/25 test trong [tests/test_dynamic_camera_selection.py](file:///d:/DACN_NCKH/tests/test_dynamic_camera_selection.py) chạy mượt mà, 0 deadlock, 0 rò rỉ thread.
- **Tính toàn vẹn vật lý của 12 video Cohort 12:** Toàn bộ 12 video trong `D:\Validation_Negative_12_Videos\01_Candidates_12\` khớp 100% SHA-256 và thời lượng với Worksheet và Manifest.
- **Đối soát toàn vẹn 79 video âm tính thực tế:** Đã giải mã, băm SHA-256 và phân loại rõ ràng 4 phân hoạch không trùng lặp (37 Train, 13 Test, 13 Validation, 16 Held-Out quốc tế).
- **Hồ sơ kỹ thuật cho 7 video chưa xử lý (`VN_NEG_46` - `VN_NEG_53`):** Đã tạo đầy đủ Contact Sheet, Preview MP4, Technical Audit Report và Biểu mẫu đánh giá trống.

---

## 2. RÀO CẢN THUỘC THẨM QUYỀN CON NGƯỜI (HUMAN REVIEW REQUIRED)

AI Agent **không được phép** tự sinh câu trả lời, không tự ký tên, không tạo Reviewer ID giả mạo:

### 2.1. Ký duyệt hồ sơ đã có xác nhận quan sát
1. **VN_NEG_42 (321.64 s):**
   - Đã xác nhận: xem 100% (321.64s), xem liên tục, không khói lửa, có hiện tượng chớp đèn pha xe ô tô.
   - **Rào cản:** Cần người đánh giá ký tên xác nhận vào mục `reviewer_signature_evidence` để chuyển từ `PENDING_REVIEW` sang `ACCEPTED`.
2. **VN_NEG_43 (48.80 s):**
   - Thời lượng xác thực: 48.80s (1,464 frames @ 30fps).
   - Đã lập bản sửa đổi [VN_NEG_43_HUMAN_REVIEW_AMENDMENT_01.md](file:///d:/DACN_NCKH/VN_NEG_43_HUMAN_REVIEW_AMENDMENT_01.md) làm rõ hiện tượng nghi vấn là sương mù núi.
   - **Rào cản:** Cần người đánh giá ký duyệt Amendment 01.
3. **VN_NEG_44 (322.12 s):**
   - Thời lượng xác thực: 322.12s (8,053 frames @ 25fps). SHA-256 `f258e18b...` khớp 100%.
   - **Rào cản:** Cần thẩm tra nguồn gốc quay video (`SOURCE_IDENTITY_REVIEW_REQUIRED`) trước khi gỡ `HOLD`.
4. **VN_NEG_45 (187.92 s):**
   - Thời lượng xác thực: 187.92s (4,698 frames @ 25fps).
   - **Rào cản:** Cần Reviewer độc lập thứ 2 thực hiện đánh giá vòng 2 ([VN_NEG_45_SECOND_REVIEW_COMPLETED.md](file:///d:/DACN_NCKH/VN_NEG_45_SECOND_REVIEW_COMPLETED.md)) trước khi gỡ `HOLD`.

### 2.2. Trực tiếp xem và đánh giá 7 video ứng viên mới
- **Danh sách:**
  - `VN_NEG_46` (432.48 s)
  - `VN_NEG_47` (3,286.97 s)
  - `VN_NEG_49` (53.04 s)
  - `VN_NEG_50` (132.32 s)
  - `VN_NEG_51` (67.60 s)
  - `VN_NEG_52` (85.04 s)
  - `VN_NEG_53` (75.20 s)
- **Rào cản:** Con người phải trực tiếp mở video gốc, đối chiếu Contact Sheet, trả lời trung thực các câu hỏi về khói/lửa/nhiễu, ghi nhận thời gian thực tế và ký tên vào Form.

### 2.3. Video tạm hoãn
- **VN_NEG_03 (35.10 s):** Đã ghi nhận quan sát bụi đường 13.80s nhưng chưa xác nhận xem liên tục. Rào cản: Tạm hoãn theo yêu cầu người dùng (`SKIPPED_FOR_NOW`), FAR = 0.00s.

---

## 3. RÀO CẢN CỔNG NGHIỆM THU (VALIDATION GATE = BLOCKED)

- **Trạng thái Gate:** `BLOCKED` (`phase_3_eligible = false`).
- **Thời lượng FAR được công nhận:** `0.00 / 18,000.00 s`.
- **Căn cứ khoa học:** Thiết kế hệ thống tuân thủ nguyên tắc fail-closed: khi chưa có video nào hoàn tất đầy đủ chữ ký người đánh giá hợp lệ, thời lượng FAR bắt buộc phải bằng 0.00s để ngăn chặn gian lận số liệu.

---

## 4. THIẾU HỤT CẤU TRÚC VỀ DỮ LIỆU THỜI LƯỢNG (STRUCTURAL DEFICIT)

| Đại lượng | Giá trị thời gian | Quy đổi giờ | Căn cứ xác thực |
|---|---:|---:|---|
| **Chỉ tiêu Đề cương MT1** | 18,000.00 s | 5.0000 h | Đề cương NCKH phê duyệt |
| **Tổng thời lượng Cohort 12 (12 video)** | 5,048.23 s | 1.4023 h | Giải mã bitstream 12 video vật lý |
| **Thiếu hụt cấu trúc bắt buộc bổ sung** | **12,951.77 s** | **3.5977 h** | $18,000.00 - 5,048.23$ |
| **Kho 16 video Held-Out sạch quốc tế** | **584.25 s** | **0.1623 h** | Kho `datasets/test_videos/neg` |
| **Thâm hụt ròng còn lại sau khi tính Held-Out** | **12,367.52 s** | **3.4354 h** | Bắt buộc phải thu thập bổ sung từ ngoài |

> [!WARNING]
> Kể cả khi toàn bộ 12 video Cohort 12 được con người ký nghiệm thu 100% và cộng thêm toàn bộ 16 video Held-Out sạch (584.25s), tổng thời lượng tối đa cũng chỉ đạt **1.5646 giờ (5,632.48 giây)**, vẫn thiếu hụt **3.4354 giờ (12,367.52 giây)**. Do đó, nhóm nghiên cứu bắt buộc phải bổ sung thêm video âm tính thực tế ngoài kho Train/Test để thỏa mãn mục tiêu 5 giờ của đề tài.
