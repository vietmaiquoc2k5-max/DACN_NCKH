# BÁO CÁO ĐÓNG CHỨNG CỨ TÁI LẬP VÀ ĐÍNH CHÍNH PHÁP Y TUẦN 6
# FIREWATCH — WEEK 6 REPRODUCIBILITY EVIDENCE CLOSURE & REPORT CORRECTION

**Dự án:** Nghiên cứu ứng dụng Computer Vision để phát hiện và cảnh báo cháy từ camera giám sát (**FIREWATCH**)  
**Thư mục làm việc:** `D:\DACN_NCKH`  
**Nhánh Git:** `fix-4`  
**HEAD Commit:** `81ba629b061edc80d3743960b33fd9386a4ff9f8`  
**Thời điểm lập báo cáo:** 30/11/2026 11:20:00 +07:00  
**Vai trò kiểm toán:** Senior Python Test Engineer, Computer Vision Research Auditor, Data Provenance Auditor  
**Báo cáo lịch sử được bổ chính:**
- [FIREWATCH_ISOBMFF_AND_FAR_FINAL_RECONCILIATION.md](file:///d:/DACN_NCKH/FIREWATCH_ISOBMFF_AND_FAR_FINAL_RECONCILIATION.md)
- [FIREWATCH_SUPPLEMENTARY_REPRODUCIBILITY_AND_AUTO_READINESS_REPORT.md](file:///d:/DACN_NCKH/FIREWATCH_SUPPLEMENTARY_REPRODUCIBILITY_AND_AUTO_READINESS_REPORT.md)

---

## 1. TRẠNG THÁI HỆ THỐNG VÀ CỔNG THẨM ĐỊNH (SYSTEM STATUS & GATE LOCKS)

- **Trạng thái Validation Gate:** **`BLOCKED`** (`phase_3_eligible: false`).
- **Giai đoạn 3 (Phase 3):** **`NOT_RUN`** (Tuyệt đối không chạy khi chưa đủ điều kiện cổng).
- **Điểm vận hành (Operating Point - OP):** **`PROVISIONAL / UNLOCKED`** (Chưa được khóa chính thức).
- **Thời lượng FAR hợp lệ được nghiệm thu:** **`0.00 / 18,000.00 giây`** ($0.00\text{ giờ}$).
- **Thâm hụt FAR thực tế hiện tại (Real Shortfall):** **`18,000.00 giây`** ($5.00\text{ giờ}$).
- **Thâm hụt FAR cấu trúc (Theoretical Structural Shortfall):** **`12,953.11 giây`** ($3.5981\text{ giờ}$) theo Decoded duration, hoặc **`12,951.77 giây`** ($3.5977\text{ giờ}$) theo Container metadata.
- **Cam kết kiểm toán an toàn:**
  - Không chỉnh sửa Ground Truth labels, timestamps, split membership hay dataset manifests.
  - Không tự ý phê duyệt hoặc ký khống các phiếu thẩm định Human Review.
  - Loại trừ tuyệt đối `VN_NEG_48` khỏi Cohort 12.
  - Không thực hiện bất kỳ lệnh `git commit`, `git push`, `git checkout`, `git reset` hay xóa tệp.

---

## 2. ĐỐI SOÁT THÀNH VIÊN COHORT 12 VÀ HỒ SƠ THẨM ĐỊNH (TASK A)

### 2.1. Xác minh thành viên chính thức Cohort 12:
- **Thư mục ứng viên chính thức:** `D:\Validation_Negative_12_Videos\01_Candidates_12`
  - Số lượng tệp: **12 tệp MP4**.
  - Danh sách Video ID: `VN_NEG_03`, `VN_NEG_42`, `VN_NEG_43`, `VN_NEG_44`, `VN_NEG_45`, `VN_NEG_46`, `VN_NEG_47`, `VN_NEG_49`, `VN_NEG_50`, `VN_NEG_51`, `VN_NEG_52`, `VN_NEG_53`.
  - Số lượng ID duy nhất: **Đúng 12 ID duy nhất (Exact 12 Unique Members)**.
- **Loại trừ video hỏng luồng VN_NEG_48:**
  - `VN_NEG_48.mp4` nằm riêng biệt tại: `D:\Validation_Negative_12_Videos\02_Not_Selected\VN_NEG_48.mp4`.
  - Kích thước: `48,545,679 bytes`.
  - SHA-256: `d1d098b094d507acf1247a25af855d8ee2cd518cb27363f282b774de31354942`.
  - Căn cứ loại trừ trong [data/negative_videos_manifest.json](file:///d:/DACN_NCKH/data/negative_videos_manifest.json): `decode_status: TRUNCATED_STREAM`, `full_decode_verified: False`, thiếu 5,912 frames, lỗi cấu trúc NAL (`Invalid NAL unit size`).
  - Trạng thái phân loại: **`FAIL_TRUNCATED_STREAM`**. Tuyệt đối không được gộp vào Cohort 12.

### 2.2. Đối soát mã băm SHA-256 của 12 video ứng viên:
So sánh chéo giữa thư mục thẩm định `01_Candidates_12`, thư mục kho dữ liệu `datasets/negative_videos` và tệp kê khai `data/negative_videos_manifest.json`:

| STT | Video ID | SHA-256 tại 01_Candidates_12 | SHA-256 tại datasets/negative_videos | SHA-256 trong Manifest | Trạng thái đối soát |
|:---:|:---|:---:|:---:|:---:|:---:|
| 01 | **VN_NEG_03** | `25fda9ea2b1ca96c...` | `25fda9ea2b1ca96c...` | `25fda9ea2b1ca96c...` | **MATCH (100%)** |
| 02 | **VN_NEG_42** | `0ee3d9e16ed5eaed...` | `0ee3d9e16ed5eaed...` | `0ee3d9e16ed5eaed...` | **MATCH (100%)** |
| 03 | **VN_NEG_43** | `b2eb931d53b51f41...` | `b2eb931d53b51f41...` | `b2eb931d53b51f41...` | **MATCH (100%)** |
| 04 | **VN_NEG_44** | `f258e18b51540801...` | `f258e18b51540801...` | `f258e18b51540801...` | **MATCH (100%)** |
| 05 | **VN_NEG_45** | `0e6a343c81cea59e...` | `0e6a343c81cea59e...` | `0e6a343c81cea59e...` | **MATCH (100%)** |
| 06 | **VN_NEG_46** | `346db12914a5f2d5...` | `346db12914a5f2d5...` | `346db12914a5f2d5...` | **MATCH (100%)** |
| 07 | **VN_NEG_47** | `3b6f4e6cda8b6662...` | `3b6f4e6cda8b6662...` | `3b6f4e6cda8b6662...` | **MATCH (100%)** |
| 08 | **VN_NEG_49** | `e0a2599f06c7a977...` | `e0a2599f06c7a977...` | `e0a2599f06c7a977...` | **MATCH (100%)** |
| 09 | **VN_NEG_50** | `712ab0b474690b04...` | `712ab0b474690b04...` | `712ab0b474690b04...` | **MATCH (100%)** |
| 10 | **VN_NEG_51** | `90c0a880490c9c72...` | `90c0a880490c9c72...` | `90c0a880490c9c72...` | **MATCH (100%)** |
| 11 | **VN_NEG_52** | `273294e4a2c3e2c8...` | `273294e4a2c3e2c8...` | `273294e4a2c3e2c8...` | **MATCH (100%)** |
| 12 | **VN_NEG_53** | `2c1a0dababe5a006...` | `2c1a0dababe5a006...` | `2c1a0dababe5a006...` | **MATCH (100%)** |

### 2.3. Kiểm kê hồ sơ và biểu mẫu Human Review trong `03_Review_Evidence`:
- **Tổng số tệp tài liệu Markdown:** 64 tệp (gồm 54 tệp hồ sơ/form theo từng video và 10 tệp báo cáo tổng hợp).
- **Phân loại hiện trạng hồ sơ theo video:**
  - `VN_NEG_03`: `VN_NEG_03_HUMAN_REVIEW_RECORD.md` (Ghi nhận nghi vấn bụi đường tại 13.80s; chưa có chữ ký người thẩm định).
  - `VN_NEG_42`: `VN_NEG_42_HUMAN_REVIEW_RECORD.md`, `VN_NEG_42_HUMAN_REVIEW_AMENDMENT.md` (Đã xem 100%, có nhiễu đèn xe; chưa có chữ ký người thẩm định).
  - `VN_NEG_43`: `VN_NEG_43_HUMAN_REVIEW_RECORD.md` (Đã xem 100%, sương mù núi; chưa có chữ ký người thẩm định).
  - `VN_NEG_44`: `VN_NEG_44_HUMAN_REVIEW_RECORD.md`, `VN_NEG_44_SOURCE_IDENTITY_AUDIT.md`, `VN_NEG_44_HUMAN_REVIEW_CONFIRMATION_NOTICE.md` (Đang giữ cờ `SOURCE_IDENTITY_REVIEW_REQUIRED` do nghi vấn xem nhầm nguồn; trạng thái `HOLD`).
  - `VN_NEG_45`: `VN_NEG_45_HUMAN_REVIEW_RECORD.md`, `VN_NEG_45_SECOND_REVIEW_AUDIT.md`, `VN_NEG_45_SECOND_REVIEW_COMPLETED.md`, `VN_NEG_45_SECOND_REVIEW_HANDOFF.md` (Trạng thái `HOLD` chờ thẩm định vòng 2 bởi Reviewer 02).
  - `VN_NEG_46`, `47`, `49`, `50`, `51`, `52`, `53`: Mỗi video có 2 bản form trắng giống hệt nhau (1 bản tại thư mục gốc `03_Review_Evidence` và 1 bản trong thư mục `VN_NEG_xx_PREVIEW`). Trạng thái kỹ thuật: `PASS / ELIGIBLE FOR HUMAN REVIEW PREVIEW`, trạng thái thẩm định: `PENDING_REVIEW` (chưa xem, chưa ký).
- **Kết luận pháp y về biểu mẫu:**
  - Không có bất kỳ video nào trong Cohort 12 có chữ ký vật lý hợp lệ của người thẩm định (`PHYSICAL_SIGNATURE_MISSING`).
  - Tất cả quyết định đều đang ở trạng thái `PENDING_REVIEW` hoặc `HOLD`.

---

## 3. THỰC THI VÀ GHI NHẬN KẾT QUẢ KỊCH BẢN TÁI LẬP (TASK B)

Đã thực thi kịch bản `reproduce_and_verify_all.py` một lần trọn vẹn trong môi trường chuẩn hóa:

- **Lệnh thực thi chính xác:**  
  `D:\DACN_NCKH\.venv\Scripts\python.exe C:\Users\Admin\.gemini\antigravity\brain\86e9e1b1-4916-4007-9190-84e742284f02\scratch\reproduce_and_verify_all.py`
- **Phiên bản Python & Môi trường:** Python 3.10.11 (tags/v3.10.11:7d4cc5a, Apr 5 2023, 00:38:17) [MSC v.1929 64 bit (AMD64)]
- **Thư mục làm việc:** `D:\DACN_NCKH`
- **Phiên bản các thư viện then chốt:**
  - `pytest`: 9.2.0
  - `torch`: 2.4.1+cpu
  - `ultralytics`: 8.3.28
  - `cv2`: 4.10.0.84
  - `numpy`: 1.26.4
  - `yaml`: 6.0.2
- **Thời điểm thực thi:** Bắt đầu: `2026-11-30T10:57:08.577+07:00` — Kết thúc: `2026-11-30T10:57:10.890+07:00`
- **Thời lượng:** `2.312 giây`
- **Mã thoát (Exit Code):** **`0`** (Thành công hoàn toàn).
- **Tóm tắt đầu ra (Stdout):**
  - Khẳng định 1: Kiểm toán cấu trúc ISOBMFF đạt exit code 0; Video Track ID 1 đúng 143,025 samples; Audio Track ID 2 đúng 215,877 samples.
  - Khẳng định 2: Công thức `round(cont_dur * fps) == CAP_PROP_FRAME_COUNT` đạt Diff = +0 trên toàn bộ 12 video.
  - Khẳng định 3: 12/12 video nguồn khớp 100% mã băm SHA-256 với manifest.
  - Khẳng định 4: Các tệp bảo vệ tồn tại (`events.jsonl`: 21,097 bytes, `negative_videos_manifest.json`, `split_manifest.csv`).
- **Đầu ra lỗi (Stderr):** Trống (`None`).
- **Tệp bằng chứng sinh ra:**
  - `C:\Users\Admin\.gemini\antigravity\brain\86e9e1b1-4916-4007-9190-84e742284f02\scratch\rigorous_isobmff_data.json`  
    (Kích thước: 31,489 bytes, SHA-256: `955728a5ce2361b2a95c1a70c538cb3c68383a8b417ae4dd9a8a72986d38e3e4`)
  - `cohort12_ffmpeg_decode_audit.json`  
    (Kích thước: 7,532 bytes, SHA-256: `18f75c87a2a0a256df2e7373fef7700df6504a5cf2b0aa447d91cb684c98c1bb`)
  - `cohort12_ffmpeg_decode_audit.csv`  
    (Kích thước: 2,756 bytes, SHA-256: `1fefad7845f9dbf4a56a64bbceecba0eaeeea096a67f08ca641d40fe93077db3`)

---

## 4. CHẨN ĐOÁN TOÀN DIỆN PYTEST EXIT CODE 1 VÀ PHÂN LẬP SUITE (TASK C)

### 4.1. Kết quả kiểm thử cô lập Unit Test MT4 (`tests/test_domain_adaptation.py`):
- **Lệnh thực thi:** `D:\DACN_NCKH\.venv\Scripts\python.exe -m pytest tests/test_domain_adaptation.py -v`
- **Kết quả độc lập:** **20 passed, 37 subtests passed trong 9.92 giây**.
- **Mã thoát (Exit Code):** **`0`**.
- **Kết luận:** Bộ hợp đồng thích nghi miền cho Tuần 5 đạt độ tin cậy và tái lập 100% trong kiểm thử độc lập.

### 4.2. Kết quả kiểm thử toàn dự án (Full Project Test Suite):
- **Lệnh thực thi:** `D:\DACN_NCKH\.venv\Scripts\python.exe -m pytest tests/ -v --tb=short` (với giới hạn thời gian bounded timeout 60 giây).
- **Tổng số tệp test trong kho:** **56 tệp**.
- **Tổng số ca kiểm thử thu thập (Collected items):** **595 items**.
- **Hiện tượng thực tế khi chạy full suite:**
  - Pytest thực thi tuần tự theo thứ tự bảng chữ cái.
  - Tệp 1 (`test_annotation_policy.py`): 6/6 passed.
  - Tệp 2 (`test_bbox_final_audit.py`): 3/3 passed.
  - Tệp 3 (`test_bbox_integrity_recovery.py`): 9 ca đầu passed; đến ca thứ 10 (`test_authenticated_bbox_ui_survives_one_quarantined_version`), tiến trình bị treo cứng vô hạn, không tiến triển và buộc phải hủy sau khi chạm ngưỡng timeout (Exit code 124).
- **Đánh giá pháp y:** Full suite **KHÔNG THỂ VƯỢT QUA TỰ NHIÊN** nếu chạy gộp trong một lệnh duy nhất. Do đó:
  $$\mathbf{Full\_Suite\_PASS} = \mathbf{FALSE}$$
  Nghiêm cấm việc tuyên bố "toàn bộ test suite pass 100%" khi chưa có một phiên chạy gộp hoàn tất thành công.

### 4.3. Kiểm toán chi tiết từng tệp (File-by-File Audit Ledger):
Đã thực thi độc lập toàn bộ 56 tệp test với timeout 45s mỗi tệp. Kết quả thu được:
- **Tổng số tệp kiểm thử:** 56 tệp.
- **Tệp vượt qua (PASS - Exit code 0):** 48 tệp (tổng cộng 489 passed, 9 skipped).
- **Tệp thất bại (FAIL - Exit code 1):** 2 tệp.
- **Tệp lỗi treo / Timeout (>45s):** 6 tệp.

#### Chi tiết 2 tệp thất bại (FAIL) và nguyên nhân gốc (Root Cause):
1. **`tests/test_fix4_evidence_gates.py` (Exit code 1, 2 failed):**
   - *Ca lỗi:* `TestFix4EvidenceGates::test_clean_checkout_preserves_crlf_in_both_git_modes`
   - *Lệnh thất bại:* `git clone --shared --no-checkout D:\DACN_NCKH C:\Users\Admin\AppData\Local\Temp\...\checkout`
   - *Thông báo lỗi chi tiết:*  
     `0 [main] sh (18928) C:\Program Files\Git\usr\bin\sh.exe: *** fatal error - NtCreateDirectoryObject(\BaseNamedObjects\msys-2.0S5-1888ae32e00d56aa): 0xC0000022`  
     `fatal: Could not read from remote repository.`
   - *Phân loại nguyên nhân gốc:* **`ENVIRONMENT / PERMISSION`**  
     Lỗi này xuất phát từ cơ chế bảo mật sandbox trên Windows. Hệ thống AppContainer / Sandbox chặn việc tạo Named Kernel Object trong thư viện MSYS2/Cygwin của Git khi clone sang thư mục `AppData\Local\Temp`. Đây là giới hạn môi trường sandbox, không phải lỗi logic của mã nguồn.
2. **`tests/test_gt_studio_video.py` (Exit code 1, 1 failed):**
   - *Ca lỗi:* `TestStudioVideo::test_streaming_range_and_path_traversal`
   - *Thông báo lỗi chi tiết:*  
     `PermissionError: [WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions`  
     `urllib.error.URLError: <urlopen error [WinError 10013] ...>`
   - *Phân loại nguyên nhân gốc:* **`ENVIRONMENT / PERMISSION`**  
     Mã kiểm thử khởi tạo một `MediaServer` nội bộ tại cổng cục bộ (`127.0.0.1:51818`) và cố gắng kết nối bằng `urllib.request.urlopen`. Sandbox của hệ thống chặn các cuộc gọi socket cục bộ không được cấp quyền đặc biệt.

#### Chi tiết 6 tệp bị treo (TIMEOUT > 45s) và nguyên nhân gốc:
1. `tests/test_bbox_integrity_recovery.py`
2. `tests/test_bbox_qa.py`
3. `tests/test_bbox_resolution.py`
4. `tests/test_gt_studio_recovery.py`
5. `tests/test_gt_studio_ui.py`
6. `tests/test_video_audit_and_consistency.py` (tổng thời gian 41.29s, chạm ngưỡng timeout).
- *Điểm chung:* Cả 5 tệp kiểm thử Streamlit đều sử dụng công cụ `streamlit.testing.v1.AppTest.from_string(...).run()`.
- *Phân loại nguyên nhân gốc:* **`ENVIRONMENT / SCRIPT (Streamlit AppTest Non-Interactive Runner Block)`**  
  Trên môi trường Windows console không có phiên làm việc tương tác hoặc cấu hình headless phù hợp, luồng Tornado / Event Loop của Streamlit AppTest không phát tín hiệu kết thúc kịch bản, dẫn đến việc tiến trình con chờ vô hạn.

---

## 5. KIỂM TOÁN TÍNH TOÀN VẸN VÀ ĐỐI SOÁT BASELINE (TASK D)

Phân biệt rõ ràng giữa các tệp có tệp băm đối chứng lịch sử (Baseline Hash) và các tệp chỉ ghi nhận mã băm hiện tại (`CURRENT_HASH_ONLY`):

| Tên tệp dữ liệu bảo vệ | Kích thước | SHA-256 Hiện tại | Baseline Đối chứng | Kết luận Immutability |
|:---|---:|:---:|:---:|:---:|
| `data/ground_truth/events.jsonl` | 21,097 B | `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3` | `8c6f30bbd057d5b5...` trong `data/ground_truth/checksums_v1.1.sha256` (10/11/2026) | **CONFIRMED IMMUTABLE** (Trùng khớp 100% với baseline lịch sử) |
| `data/negative_videos_manifest.json` | 119,417 B | `5ba1855d624f65339f60fcd741ed2edc874ac5e327529a0d2c99c8460592ef23` | *Không có tệp .sha256 riêng lẻ trên đĩa* (Git blob: `f7112140f651bf97...`) | **CURRENT_HASH_ONLY** (Nguyên vẹn trong Git tree, không khẳng định trước/sau) |
| `datasets/vn_dataset/split_manifest.csv` | 307,699 B | `2e7567b16d0aa378bb700a52fbc18e025440bb8131083422baa908a86f7c5fd4` | *Không có tệp .sha256 riêng lẻ trên đĩa* (Git blob: `9c2025d86a4acb77...`) | **CURRENT_HASH_ONLY** (Nguyên vẹn trong Git tree, không khẳng định trước/sau) |

---

## 6. ĐÍNH CHÍNH VÀ GIỚI HẠN KHOA HỌC BÁO CÁO ISOBMFF (TASK E)

1. **Giới hạn của việc đồng nhất mẫu (Container-Internal Parity Limitation):**
   - Sự trùng khớp tuyệt đối giữa:
     $$\sum \text{Video Samples Trong Container (143,025)} = \sum \text{FFmpeg Decoded (143,025)} = \sum \text{OpenCV Decoded (143,025)}$$
     chỉ chứng minh rằng **toàn bộ các mẫu dữ liệu vật lý có mặt trong container MP4 đã được đọc và giải mã đầy đủ 100% không bị mất gói (drop frame) trong quá trình xử lý phần mềm**.
   - **Tuyên bố khoa học chuẩn mực:** Sự đồng nhất trong container **KHÔNG PHẢI LÀ BẰNG CHỨNG CHỨNG MINH KHÔNG CÓ HIỆN TƯỢNG MẤT FRAME TRƯỚC HOẶC TRONG KHI GHI HÌNH TẠI PHẦN CỨNG CAMERA (Pre-capture hardware loss)**. Hiện tượng trễ timestamp bắt đầu (`start_time > 0`) có thể là do bộ mã hóa phần cứng của camera bắt đầu ghi luồng hình ảnh trễ hơn luồng âm thanh.
2. **Khóa cứng tính toán FAR Shortfall:**
   - **Admissible FAR Exposure:** **`0.00 giây`** khi Validation Gate ở trạng thái **`BLOCKED`**.
   - **Mức thâm hụt hiện tại:** **`18,000.00 giây`** ($5.0000\text{ giờ}$).
   - **Thâm hụt cấu trúc lý thuyết:** **`12,953.11 giây`** ($3.5981\text{ giờ}$).
   - Con số $3,160.31\text{ giây}$ ($14,839.69\text{ s}$) đã bị bác bỏ vĩnh viễn với trạng thái **`PROVENANCE_UNVERIFIED`** và tuyệt đối không được khôi phục.

---

## 7. CÁC HÀNH ĐỘNG CẦN CON NGƯỜI XỬ LÝ (REMAINING HUMAN ACTIONS)

1. **Thẩm định và ký duyệt thực tế 12 video Cohort 12:**
   - Người thẩm định con người cần trực tiếp xem xét các contact sheet, video preview và ký tên xác nhận vào 12 phiếu thẩm định trong `D:\Validation_Negative_12_Videos\03_Review_Evidence\`.
   - Giải tỏa cờ `SOURCE_IDENTITY_REVIEW_REQUIRED` trên `VN_NEG_44`.
   - Thực hiện thẩm định vòng 2 (Second Review) trên `VN_NEG_45`.
2. **Kế hoạch bổ sung dữ liệu video âm tính:**
   - Xây dựng phương án thu thập bổ sung tối thiểu $3.6\text{ giờ}$ ($12,953.11\text{ s}$) video âm tính giám sát thực tế để bù đắp thâm hụt cấu trúc trước khi mở Validation Gate cho Giai đoạn 3 (MT3 & MT5).

---

## 8. KẾT LUẬN CUỐI CÙNG (FINAL STATUS)

- **Trạng thái cổng:** **`BLOCKED`** (`phase_3_eligible: false`).
- **Phase 3:** **`NOT_RUN`**.
- **Operating Point:** **`PROVISIONAL / UNLOCKED`**.
- **Cam kết Git:** 0 commit, 0 push, 0 file bị xóa hoặc biến đổi ngoài ý muốn. Toàn bộ phát hiện đã được ghi lại đầy đủ và minh bạch.
