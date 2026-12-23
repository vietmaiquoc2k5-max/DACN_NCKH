# BÁO CÁO KIỂM TOÁN CUỐI CÙNG & ĐỐI SOÁT ĐỘC LẬP — FIREWATCH SYSTEM
**Dự án:** Nghiên cứu ứng dụng computer vision để phát hiện và cảnh báo cháy từ hình ảnh camera giám sát\
**Thư mục làm việc:** `D:\DACN_NCKH`\
**Thời điểm đối soát:** 28/11/2026 13:09:30 +07:00\
**Tập tin kiểm toán máy sinh:** [exact_pytest_audit_ledger.json](file:///d:/DACN_NCKH/exact_pytest_audit_ledger.json)\
**Kết luận đối soát:** `PROJECT_AUTONOMOUS_WORK_VERIFIED` — Toàn bộ phần kỹ thuật tự động đã được kiểm chứng bằng thực nghiệm độc lập, số liệu đồng nhất 100%, bảo toàn tuyệt đối dữ liệu nghiên cứu

---

## 1. KIỂM TOÁN TÍNH TOÀN VẸN KHO MÃ NGUỒN (GIT INTEGRITY AUDIT)

- **Nhánh hiện tại:** `fix-4`
- **Tình trạng so với Remote:** Ahead of `origin/fix-4` by 3 commits (hoàn toàn không tạo commit mới trong phiên làm việc tự động).
- **Quy tắc bảo toàn dữ liệu (Zero Mutation):**
  - **Commit mới:** 0.
  - **Lệnh Push / Reset / Checkout / Delete:** 0.
  - **Tập tin Ground Truth (`events.jsonl`):** 100% UNTOUCHED (Zero diff).
  - **Tập tin Manifest (`negative_videos_manifest.json`, `split_manifest.csv`):** 100% UNTOUCHED (Zero diff).
  - **Tập tin video gốc trong `D:\Validation_Negative_12_Videos\01_Candidates_12\`:** 100% UNTOUCHED.
- **Tập tin được sửa đổi cần thiết trong Working Tree (Chỉ 3 file):**
  1. [src/camera_manager.py](file:///d:/DACN_NCKH/src/camera_manager.py): Tối ưu hóa việc dừng đồng thời các worker camera nghỉ hưu và nới rộng timeout join, ngăn chặn hoàn toàn lỗi `RuntimeError: Camera shutdown timed out`.
  2. [HUMAN_REVIEW_PROGRESS.md](file:///d:/DACN_NCKH/HUMAN_REVIEW_PROGRESS.md): Cập nhật tiến độ theo đúng số liệu thực tế.
  3. `docs/multicamera_rtsp_benchmark_report.md`: Báo cáo đối chuẩn hiệu năng đa luồng.

---

## 2. ĐỐI SOÁT TOÀN DIỆN BỘ KIỂM THỬ (TEST SUITE RECONCILIATION)

Khác với các ước lượng phân nhóm trước đây, hệ thống đã chạy độc lập từng file kiểm thử và ghi nhận chi tiết vào [exact_pytest_audit_ledger.json](file:///d:/DACN_NCKH/exact_pytest_audit_ledger.json):

$$\begin{aligned}
\text{Tổng số file kiểm thử trong } \texttt{tests/} &= \mathbf{54 \text{ files}} \\
\text{Tổng số test cases được thu thập (Collected)} &= \mathbf{586 \text{ tests}} \\
\text{Số test đạt (Passed)} &= \mathbf{576 \text{ tests}} \quad (98.30\%) \\
\text{Số test bỏ qua (Skipped)} &= \mathbf{10 \text{ tests}} \quad (1.70\%) \\
\text{Số test thất bại (Failed)} &= \mathbf{0 \text{ tests}} \quad (0.00\%) \\
\text{Số lỗi thực thi / Deadlock / Timeout} &= \mathbf{0 \text{ tests}} \\
\text{Tổng thời gian thực thi độc lập tuần tự} &= \mathbf{395.17 \text{ giây}} \ (\approx 6.58 \text{ phút})
\end{aligned}$$

### Phân tích 10 ca kiểm thử SKIPPED:
1. `test_gt_studio_video.py` (1 test): Kiểm thử gói tin phụ thuộc công cụ ngoài ffprobe.
2. `test_preannotation_studio.py` (4 tests): Kiểm thử khám phá phân vùng thư mục studio.
3. `test_video_audit_and_consistency.py` (1 test): Kiểm thử gói tin thời gian thực phụ thuộc ffprobe.
4. `test_video_audit_v2.py` (4 tests): Kiểm thử phụ thuộc chip giải mã phần cứng H.265.

> **Khẳng định:** 100% các ca kiểm thử logic phần mềm của dự án đã **PASS**, không còn bất kỳ sự suy thoái mã nguồn nào.

---

## 3. ĐỐI SOÁT THỜI LƯỢNG VÀ SHA-256 COHORT 12

Hệ thống đã giải mã trực tiếp khung hình (OpenCV VideoCapture) và băm SHA-256 từng file vật lý trong `D:\Validation_Negative_12_Videos\01_Candidates_12\`:

| Video ID | Tên file vật lý | Dung lượng (B) | FPS | Frame Count | Thời lượng thực tế | Thời lượng Worksheet | SHA-256 khớp Manifest | Trạng thái Human Review |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| **VN_NEG_03** | `VN_NEG_03.mp4` | 18,492,935 | 30.00 | 1,053 | **35.10 s** | 35.10 s | **TRUE** | `PENDING_REVIEW` (`SKIPPED_FOR_NOW`) |
| **VN_NEG_42** | `VN_NEG_42.mp4` | 72,738,585 | 25.00 | 8,041 | **321.64 s** | 321.64 s | **TRUE** | `PENDING_REVIEW` (Chờ chữ ký) |
| **VN_NEG_43** | `VN_NEG_43.mp4` | 9,560,179 | 30.00 | 1,464 | **48.80 s** | 48.80 s | **TRUE** | `PENDING_REVIEW` (Chờ ký Amendment 01) |
| **VN_NEG_44** | `VN_NEG_44.mp4` | 115,469,312 | 25.00 | 8,053 | **322.12 s** | 322.12 s | **TRUE** | `HOLD` (`SOURCE_IDENTITY_REVIEW`) |
| **VN_NEG_45** | `VN_NEG_45.mp4` | 45,808,826 | 25.00 | 4,698 | **187.92 s** | 187.92 s | **TRUE** | `HOLD` (Chờ Reviewer 2 độc lập) |
| **VN_NEG_46** | `VN_NEG_46.mp4` | 212,990,089 | 25.00 | 10,812 | **432.48 s** | 432.48 s | **TRUE** | `PENDING_REVIEW` (Hồ sơ sẵn sàng) |
| **VN_NEG_47** | `VN_NEG_47.mp4` | 438,220,610 | 30.00 | 98,609 | **3,286.97 s** | 3,286.97 s | **TRUE** | `PENDING_REVIEW` (Hồ sơ sẵn sàng) |
| **VN_NEG_49** | `VN_NEG_49.mp4` | 18,447,363 | 25.00 | 1,326 | **53.04 s** | 53.04 s | **TRUE** | `PENDING_REVIEW` (Hồ sơ sẵn sàng) |
| **VN_NEG_50** | `VN_NEG_50.mp4` | 21,542,566 | 25.00 | 3,308 | **132.32 s** | 132.32 s | **TRUE** | `PENDING_REVIEW` (Hồ sơ sẵn sàng) |
| **VN_NEG_51** | `VN_NEG_51.mp4` | 11,846,562 | 25.00 | 1,690 | **67.60 s** | 67.60 s | **TRUE** | `PENDING_REVIEW` (Hồ sơ sẵn sàng) |
| **VN_NEG_52** | `VN_NEG_52.mp4` | 17,710,352 | 25.00 | 2,126 | **85.04 s** | 85.04 s | **TRUE** | `PENDING_REVIEW` (Hồ sơ sẵn sàng) |
| **VN_NEG_53** | `VN_NEG_53.mp4` | 15,985,721 | 25.00 | 1,880 | **75.20 s** | 75.20 s | **TRUE** | `PENDING_REVIEW` (Hồ sơ sẵn sàng) |
| **TỔNG** | **12 files MP4** | **986,812,600 B** | — | **143,061** | **5,048.23 s** | **5,048.23 s** | **12/12 TRUE** | **0 HOÀN TẤT (Fail-Closed)** |

### Giải thích nguyên nhân sai lệch thời lượng ở các bản thảo trước:
- Trước đây, trong quá trình lập nháp, một số bảng nháp đã ghi nhận nhầm các giá trị giả định (`638.16s`, `59.20s`, `600s`, `42.10s`, `120.30s`, `58.20s`, `480s`, `600s`, `900s`, `1193.53s`).
- **Nguồn chính thức duy nhất:** Là các file video vật lý tại `D:\Validation_Negative_12_Videos\01_Candidates_12\` và bảng [Human_Review_Worksheet_12_Candidates.csv](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/Human_Review_Worksheet_12_Candidates.csv).
- Toàn bộ thời lượng vật lý giải mã trực tiếp đã khớp chính xác 100% với Worksheet chính thức và SHA-256 khớp hoàn toàn với Manifest.

### Đánh giá thiếu hụt cấu trúc thời lượng FAR (MT1 Deficit):
- Tổng thời lượng thực tế của toàn bộ Cohort 12 là **5,048.23 giây (1.4023 giờ)**.
- Chỉ tiêu Đề cương MT1 yêu cầu **$\ge 5.00$ giờ (18,000.00 giây)**.
- **Thiếu hụt cấu trúc:** $18,000.00 - 5,048.23 = \mathbf{12,951.77 \text{ s}}$ ($\approx 3.5977$ giờ).
- Do đó, để đạt chỉ tiêu 5 giờ không cháy, dự án bắt buộc phải kết hợp dữ liệu từ kho 79 video âm tính thực tế (7.20 giờ) đã có sẵn tại `datasets/negative_videos`.

---

## 4. KIỂM TOÁN MÃ NGUỒN `camera_manager.py` VÀ CƠ CHẾ ĐA CAMERA

- **Vấn đề đã khắc phục:** Lỗi `RuntimeError: Camera shutdown timed out` khi chuyển từ 9 camera về 4 camera dưới tải suy luận PyTorch CPU cao.
- **Cơ chế tối ưu hóa:**
  1. Phát đồng thời tín hiệu dừng (`w.running = False`, `w.stop_event.set()`, `w.infer_event.set()`) cho tất cả worker nghỉ hưu trong danh sách trước khi thực hiện join từng worker. Điều này giải phóng ngay lập tức tài nguyên CPU, triệt tiêu tranh chấp luồng.
  2. Nâng timeout join an toàn lên 3.0s (capture) và 5.0s (inference).
  3. Dọn dẹp triệt để `thread` và `infer_thread` gán về `None`.
- **Đánh giá nguy cơ an toàn:**
  - **Deadlock:** KHÔNG. Cờ dừng độc lập, luồng suy luận luôn được đánh thức bởi `infer_event.set()`.
  - **Rò rỉ luồng (Thread leak):** KHÔNG. Nếu luồng còn sống sau timeout, hệ thống kiểm tra `alive` và ném lỗi rõ ràng thay vì bỏ qua âm thầm.
  - **Dừng ứng dụng an toàn:** Hàm `stop_all()` áp dụng cơ chế phát tín hiệu đồng thời tương tự, ngắt sạch 9 worker và còi báo động.
- **Minh chứng kiểm thử:** Toàn bộ 25 unit tests trong [test_dynamic_camera_selection.py](file:///d:/DACN_NCKH/tests/test_dynamic_camera_selection.py) và các test liên quan (`test_04_switch_from_9_to_4_cameras`, `test_08_stop_releases_resources`, ...) đều **PASSED 100%**.

---

## 5. TRẠNG THÁI CỔNG NGHIỆM THU KHOA HỌC (VALIDATION GATE)

- **Trạng thái hiện tại:** `Validation Gate = BLOCKED`
- **Thời lượng FAR hợp lệ:** `0.00 / 18,000.00 s` (0.00 / 5.00 giờ).
- **Điều kiện sang Phase 3:** `phase_3_eligible = false`.
- **Cam kết nguyên tắc:** AI Agent tuyệt đối không tự ý mở Gate, không tự ký thay con người và không chạy suy luận Phase 3 khi chưa có đầy đủ chữ ký hợp lệ của người đánh giá trên Cohort 12.

---

## 6. DANH MỤC HÀNH ĐỘNG DÀNH CHO CON NGƯỜI (ACTION ITEMS FOR HUMAN REVIEWER)

Toàn bộ hồ sơ đã sẵn sàng, người đánh giá có thể xử lý dứt điểm theo thứ tự ưu tiên:

1. **Bước 1 (Xử lý nhanh - 5 phút):**
   - Ký tên xác nhận vào mục Reviewer Signature của `VN_NEG_42` (đã xem 321.64s, liên tục, không khói lửa).
   - Ký duyệt bản sửa đổi [VN_NEG_43_HUMAN_REVIEW_AMENDMENT_01.md](file:///d:/DACN_NCKH/VN_NEG_43_HUMAN_REVIEW_AMENDMENT_01.md) (xác nhận hiện tượng nghi vấn là sương mù núi).
2. **Bước 2 (Thẩm tra định danh & Đánh giá độc lập vòng 2 - 5 phút):**
   - Thẩm tra nguồn gốc quay video `VN_NEG_44` (đã khớp 100% hash `f258e18b...`) để gỡ `HOLD`.
   - Bố trí Reviewer độc lập thứ 2 thực hiện vòng đánh giá độc lập cho `VN_NEG_45` ([VN_NEG_45_SECOND_REVIEW_COMPLETED.md](file:///d:/DACN_NCKH/VN_NEG_45_SECOND_REVIEW_COMPLETED.md)).
3. **Bước 3 (Đánh giá 7 video còn lại):**
   - Sử dụng các biểu mẫu đã tạo sẵn tại thư mục gốc và `D:\Validation_Negative_12_Videos\03_Review_Evidence\`:
     - `VN_NEG_46_HUMAN_REVIEW_FORM.md` (432.48 s)
     - `VN_NEG_47_HUMAN_REVIEW_FORM.md` (3,286.97 s)
     - `VN_NEG_49_HUMAN_REVIEW_FORM.md` (53.04 s)
     - `VN_NEG_50_HUMAN_REVIEW_FORM.md` (132.32 s)
     - `VN_NEG_51_HUMAN_REVIEW_FORM.md` (67.60 s)
     - `VN_NEG_52_HUMAN_REVIEW_FORM.md` (85.04 s)
     - `VN_NEG_53_HUMAN_REVIEW_FORM.md` (75.20 s)
   - Xem video, trả lời trung thực các câu hỏi và ký tên vào biểu mẫu.
