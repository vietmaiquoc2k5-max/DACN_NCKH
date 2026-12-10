# WEEK 6 ERROR ANALYSIS REPORT — `week6/technical-closure-20261208`

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Audited Branch / HEAD:** `week6/technical-closure-20261208` @ `3c22e125d2786d1590feb8918c1c9d0e1740ff29`
- **Primary Validator Receipt:** [failure_catalog_validation_20261208.json](../../../deliverables/week6/failure_catalog_validation_20261208.json)

---

## 1. Thống kê Integrity & Phân bố 60 Ứng viên Lỗi (`M0`)

- **Manifest:** `runs\week6_m0_error_catalog_20261206_ebf22804\human_review_manifest.csv` (`SHA-256: f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`)
- **Integrity Check (`validate_failure_catalog.py`):** `status = VALID_INTEGRITY`, `violations_count = 0`
- **Acceptance Status:** **`BLOCKED`**
  - `total_candidates`: **`60`** (`extracted_existing_on_disk = 60`)
  - `human_verified`: **`0`** (`pending_human_review = 60`, thiếu **`50`** để đạt chuẩn `>= 50 verified`)
  - `checkpoint_shas_observed`: `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` (`M0`, không lẫn `Strategy C`)
  - `prediction_class_distribution`: `FIRE: 30`, `SMOKE: 30`
  - `split_distribution`: **`train: 40`**, **`test: 19`**, **`val: 1`** *(lệch nặng về `train`, không phản ánh cân bằng Validation/Test)*
  - `verified_decision_distribution` / `verified_taxonomy_distribution`: `{}` *(rỗng hoàn toàn)*

---

## 2. Các vấn đề P1 đang chặn nghiệm thu Error Analysis
1. **`0/50` Human-Verified:** Toàn bộ `60` ứng viên đang ở trạng thái `PENDING_HUMAN_REVIEW`; không được tự động gắn nhãn FP/FN hay taxonomy bằng AI.
2. **`14` Ca Hold Lệch PTS (`ERR_027..057`):** Theo hồ sơ kiểm toán PTS trước đó (`ERR_027, 029, 031, 033, 037, 039, 041, 048, 049, 051, 054, 055, 056, 057`), khung hình ảnh trích xuất chưa khớp hoàn toàn với presentation frame index của FFmpeg. Cần điều phối viên chốt mapping frame/PTS trước khi giao 2 reviewer độc lập.
3. **Thiếu cân bằng FN & Decode Errors:** Tập `60` ca hiện chủ yếu thiên về False Positive từ ảnh mẫu M0, cần bổ sung ứng viên False Negative từ video dương đã duyệt GT và các lỗi decode thật (`VN_NEG_10/48`, `VN_POS_28`) nếu đánh giá đầy đủ 6 nhóm taxonomy theo yêu cầu Tuần 6.
