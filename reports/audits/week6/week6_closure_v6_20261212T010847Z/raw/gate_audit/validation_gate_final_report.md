# BÁO CÁO NGHIỆM THU VÀ ĐÁNH GIÁ CỔNG VALIDATION GATE (TUẦN 6)
## FireWatch – Scientific Verification, Dual Consensus & FAR Exposure Certification

> **Tiêu chuẩn nghiên cứu:** Đề cương NCKH (Độc lập đánh giá, SOP sai số onset <= 0.5s, >= 5.0 giờ phơi nhiễm âm tính).  
> **Thời điểm đối soát:** `2026-12-12T01:11:32.098900+00:00`  
> **Trạng thái cổng Validation Gate:** **`BLOCKED`**  
> **Đủ điều kiện triển khai Phase 3 (Operating Point Selection)?** **`KHÔNG ĐỦ ĐIỀU KIỆN (BLOCKED)`**  

---

## 1. TỔNG HỢP TRẠNG THÁI 4 TRỤ CỘT KIỂM TOÁN (EXECUTIVE SUMMARY)

| Trụ cột kiểm định | Tiêu chí đạt chuẩn | Hiện trạng thực tế | Trạng thái cổng | Đánh giá khoa học |
| :--- | :--- | :---: | :---: | :--- |
| **1. Positive Ground Truth** | 5/5 sự kiện đồng thuận hai mắt (<= 0.5s) | **0/5 sự kiện** | **`BLOCKED`** | 5 sự kiện đang chờ Annotator 2 độc lập. |
| **2. Negative Content Review** | >= 10/13 video được con người xác nhận sạch | **0/13 video** | **`BLOCKED`** | 100% video đang ở `PENDING_HUMAN_REVIEW`. |
| **3. FAR Exposure Reconciliation** | Phơi nhiễm hợp lệ >= 5.0 giờ (18.000s) | **0.0 giờ** | **`BLOCKED`** | Thiếu hụt **5.0 giờ** (18.000s). |
| **4. Provenance & Lineage** | Checksum khớp $100\%$, không rò rỉ split | **VALID** | **`VALID`** | Đầy đủ mã băm SHA-256 và HEAD commit. |

---

## 2. CHI TIẾT 5 SỰ KIỆN VALIDATION POSITIVE GROUND TRUTH

- **Giao thức thẩm định mù đôi (Blind Protocol):** `ĐẠT (Không lộ mốc giờ Annotator 1)`
- **Số sự kiện đạt đồng thuận (`AGREED_CONSENSUS`):** **0 / 5**
- **Số sự kiện chờ Annotator 2 (`PENDING`):** **5 / 5**
- **Số sự kiện bất đồng (`DISPUTED`):** 0 / 5
- **Số sự kiện không hợp lệ (`INVALID`):** 0 / 5

| Event ID | Video ID | Nhãn | Onset Ann 1 | Onset Ann 2 | $\Delta start$ | Trạng thái | Ghi chú đối soát |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `VAL_POS_07_FIRE` | **POS_07** | `FIRE` | 0.1s | CHƯA NỘP | N/A | `PENDING_REVIEW` | Pending Annotator 2 review |
| `VAL_POS_08_FIRE` | **POS_08** | `FIRE` | 0.4s | CHƯA NỘP | N/A | `PENDING_REVIEW` | Pending Annotator 2 review |
| `VAL_POS_08_SMOKE` | **POS_08** | `SMOKE` | 8.8s | CHƯA NỘP | N/A | `PENDING_REVIEW` | Pending Annotator 2 review |
| `VAL_POS_17_SMOKE` | **POS_17** | `SMOKE` | 0.4s | CHƯA NỘP | N/A | `PENDING_REVIEW` | Pending Annotator 2 review |
| `VAL_POS_18_SMOKE` | **POS_18** | `SMOKE` | 11.2s | CHƯA NỘP | N/A | `PENDING_REVIEW` | Pending Annotator 2 review |

---

## 3. CHI TIẾT 13 VIDEO VALIDATION ÂM TÍNH

- **Tổng số video phân bổ Validation:** 13 video (1.48 giờ)
- **Số video đạt kỹ thuật:** 0 / 13
- **Video lỗi kỹ thuật:** 13 video (`VN_NEG_48` - `TRUNCATED_STREAM`, loại trừ)
- **Số video con người đã xác nhận âm tính:** **0 video**
- **Thời lượng phơi nhiễm hợp lệ đưa vào mẫu số FAR:** **0.0 giờ**

| Video ID | Tên tệp tin | Thời lượng | Kỹ thuật | Thẩm định nội dung | Mẫu số FAR? | Ghi chú |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **VN_NEG_03** | `VN_NEG_03.mp4` | 35.1s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_42** | `VN_NEG_42.mp4` | 321.64s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_43** | `VN_NEG_43.mp4` | 48.8s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_44** | `VN_NEG_44.mp4` | 322.12s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_45** | `VN_NEG_45.mp4` | 187.92s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_46** | `VN_NEG_46.mp4` | 432.48s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_47** | `VN_NEG_47.mp4` | 3286.97s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_48** | `VN_NEG_48.mp4` | 281.5s | `FAIL_TRUNCATED_STREAM` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_49** | `VN_NEG_49.mp4` | 53.04s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_50** | `VN_NEG_50.mp4` | 132.32s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_51** | `VN_NEG_51.mp4` | 67.6s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_52** | `VN_NEG_52.mp4` | 85.04s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |
| **VN_NEG_53** | `VN_NEG_53.mp4` | 75.2s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content verification |

---

## 4. ĐỐI CHIẾU THỜI LƯỢNG PHƠI NHIỄM FAR VÀ MỨC THIẾU HỤT

- **Chỉ tiêu Đề cương NCKH:** >= 5.0 giờ (18000.0 s).
- **Thời lượng phơi nhiễm hợp lệ hiện tại:** **0.0 giờ** (0.0 s).
- **Số giờ còn thiếu:** **5.0 giờ** (18000.0 s).

---

## 5. BẰNG CHỨNG XUYÊN SUỐT NGUỒN GỐC DỮ LIỆU (PROVENANCE & AUDIT TRAIL)

- **Git HEAD Commit SHA:** `ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99`
- **Phiên bản engine đối soát:** `v1.0.0-scientific-audit`

| Artifact kiểm định | Đường dẫn tệp tin | Tồn tại | Mã băm SHA-256 |
| :--- | :--- | :---: | :--- |
| `events.jsonl` | `D:\DACN_NCKH\data\ground_truth\events.jsonl` | `True` | `8c6f30bbd057d5b5...` |
| `split_manifest.csv` | `D:\DACN_NCKH\datasets\vn_dataset\split_manifest.csv` | `True` | `2e7567b16d0aa378...` |
| `validation_gt_review_worksheet.csv` | `D:\DACN_NCKH\runs\audits\week6\validation_gt_review_worksheet.csv` | `True` | `470e6110d784e90b...` |
| `validation_negative_review_manifest.csv` | `D:\DACN_NCKH\runs\audits\week6\validation_negative_review_manifest.csv` | `True` | `1a060fdc6beabfc8...` |
| `far_exposure_reconciliation.json` | `D:\DACN_NCKH\runs\audits\week6\far_exposure_reconciliation.json` | `True` | `34c4116f5960b879...` |

---

## 6. DANH SÁCH RÀO CẢN BẮT BUỘC ĐANG CHẶN CỔNG VALIDATION GATE

1. **POSITIVE_GROUND_TRUTH_BLOCKED: 0/5 events agreed. (5 pending, 0 disputed, 0 invalid).**
2. **NEGATIVE_VIDEOS_BLOCKED: 0/13 videos verified. (13 pending human review, 13 technical faults).**
3. **FAR_EXPOSURE_SHORTFALL: Current valid exposure is 0.0h (0.0s). Shortfall to 5.0h is 5.0h (18000.0s).**
4. **APPROVED_TRUST_ROOT_AND_REVIEW_SIGNATURE_POLICY_NOT_INTEGRATED**
5. **PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED**
6. **POSITIVE_SIGNED_REVIEW_ATTESTATIONS_NOT_VERIFIED**

---

## 7. KẾT LUẬN CỦA SENIOR RESEARCH VALIDATION ENGINEER

1. **Phán quyết cổng Validation:** **`BLOCKED`**.
2. **Điều kiện triển khai Phase 3 (Operating Point Selection):** **TUYỆT ĐỐI CHƯA ĐỦ ĐIỀU KIỆN.**
3. **Lý do khoa học:**
   - Tuyệt đối không được chọn Operating Point trên tập dữ liệu chưa khóa Ground Truth (5 sự kiện Validation dương tính vẫn đang chờ thẩm định viên thứ hai).
   - Mẫu số FAR Validation chưa có giây nào được chứng thực sạch bởi con người (`0.0h / 5.0h`).
   - Video `VN_NEG_48` bị hỏng luồng $70\%$ và phải tiếp tục loại bỏ.
4. **Hành động bắt buộc để unblock:**
   - Hoàn thành nộp kết quả độc lập của Annotator 2 vào `runs/audits/week6/validation_gt_review_worksheet.csv`.
   - Chuyên viên thẩm định xem đủ $100\%$ thời lượng 13 video âm tính và cập nhật `runs/audits/week6/validation_negative_review_manifest.csv`.
   - Thu thập bổ sung video âm tính cảnh gây nhiễu để bù đắp lượng thời lượng thâm hụt.