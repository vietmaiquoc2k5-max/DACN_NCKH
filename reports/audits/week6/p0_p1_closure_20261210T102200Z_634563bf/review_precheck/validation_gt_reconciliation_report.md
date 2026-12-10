# BÁO CÁO ĐỐI SOÁT KIỂM ĐỊNH GROUND TRUTH VÀ VIDEO ÂM TÍNH (TUẦN 6)
## FireWatch – Dual-Annotator Reconciliation & Exposure Certification

> **Tiêu chuẩn khoa học:** Đề cương NCKH & Nghiệm thu Tuần 6 (Độc lập đánh giá, SOP sai số <= 0.5s)  
> **Thời điểm đối soát:** `2026-12-10T17:21:41.837453`  
> **Phán quyết tổng thể:** **`BLOCKED`**  

---

## 1. KẾT QUẢ ĐỐI SOÁT 5 SỰ KIỆN GROUND TRUTH TẬP VALIDATION

- **Mục tiêu:** 5 sự kiện (`POS_07`, `POS_08` (x2), `POS_17`, `POS_18`)
- **Giao thức mù đôi (Blind Protocol):** `ĐẠT (Không lộ mốc giờ)`
- **Số sự kiện đạt đồng thuận (`AGREED_CONSENSUS`):** **0 / 5**
- **Số sự kiện chờ Annotator 2 (`PENDING`):** **5 / 5**
- **Số sự kiện bất đồng (`DISPUTED`):** 0 / 5
- **Trạng thái cổng Validation Gate:** **`BLOCKED`**

| Event ID | Video ID | Nhãn | Onset Annotator 1 | Onset Annotator 2 | Sai số $\Delta start$ | Trạng thái đối soát | Ghi chú |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `VAL_POS_07_FIRE` | **POS_07** | `FIRE` | 0.1s | CHƯA NỘP | N/A | `PENDING_ANNOTATOR_02` | Awaiting Annotator 02 independent review |
| `VAL_POS_08_FIRE` | **POS_08** | `FIRE` | 0.4s | CHƯA NỘP | N/A | `PENDING_ANNOTATOR_02` | Awaiting Annotator 02 independent review |
| `VAL_POS_08_SMOKE` | **POS_08** | `SMOKE` | 8.8s | CHƯA NỘP | N/A | `PENDING_ANNOTATOR_02` | Awaiting Annotator 02 independent review |
| `VAL_POS_17_SMOKE` | **POS_17** | `SMOKE` | 0.4s | CHƯA NỘP | N/A | `PENDING_ANNOTATOR_02` | Awaiting Annotator 02 independent review |
| `VAL_POS_18_SMOKE` | **POS_18** | `SMOKE` | 11.2s | CHƯA NỘP | N/A | `PENDING_ANNOTATOR_02` | Awaiting Annotator 02 independent review |

---

## 2. KẾT QUẢ THẨM ĐỊNH 13 VIDEO ÂM TÍNH TẬP VALIDATION

- **Tổng số video:** 13 video (1.48 giờ)
- **Video đạt tiêu chuẩn kỹ thuật:** 12 / 13
- **Video đã được thẩm định âm tính thật (`VERIFIED_NEGATIVE`):** **0 video**
- **Video chờ thẩm định (`PENDING_HUMAN_REVIEW`):** **13 video**
- **Thời lượng âm tính đủ điều kiện tính FAR:** **0.00 giờ**
- **Trạng thái cổng FAR Validation:** **`BLOCKED`**

| Video ID | Tệp tin | Thời lượng | Kỹ thuật | Thẩm định nội dung | Đủ điều kiện FAR? | Ghi chú |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **VN_NEG_03** | `VN_NEG_03.mp4` | 35.1s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_42** | `VN_NEG_42.mp4` | 321.64s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_43** | `VN_NEG_43.mp4` | 48.8s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_44** | `VN_NEG_44.mp4` | 322.12s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_45** | `VN_NEG_45.mp4` | 187.92s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_46** | `VN_NEG_46.mp4` | 432.48s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_47** | `VN_NEG_47.mp4` | 3286.97s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_48** | `VN_NEG_48.mp4` | 281.5s | `FAIL_TRUNCATED_STREAM` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_49** | `VN_NEG_49.mp4` | 53.04s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_50** | `VN_NEG_50.mp4` | 132.32s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_51** | `VN_NEG_51.mp4` | 67.6s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_52** | `VN_NEG_52.mp4` | 85.04s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |
| **VN_NEG_53** | `VN_NEG_53.mp4` | 75.2s | `PASS_OPENCV_PROBE_UNVERIFIED_EOF` | `PENDING_HUMAN_REVIEW` | **CHƯA ĐỦ ĐIỀU KIỆN** | Pending human content review |

---

## 3. CÁC RÀO CẢN BẮT BUỘC ĐANG CHẶN NGHIỆM THU

1. **Validation Positive GT Gate is BLOCKED: Only 0/5 events verified. (5 pending, 0 disputed).**
2. **Validation Negative Verification is PENDING: 0/13 videos have been human-verified as negative. Eligible FAR exposure = 0.0h.**
3. **Negative Video Technical Faults: 1 video(s) failed technical integrity.**