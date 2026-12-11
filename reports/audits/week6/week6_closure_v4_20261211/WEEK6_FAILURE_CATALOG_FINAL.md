# WEEK 6 FAILURE CATALOG FINAL AUDIT (`week6_closure_v4_20261211`)

- **Validator đã chạy trực tiếp:** `scripts/week6/validate_failure_catalog.py` (`exit 0`, log `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_catalog_cmd.log`)
- **Manifest kiểm toán:** `runs\week6_m0_error_catalog_20261206_ebf22804\human_review_manifest.csv` (`SHA-256: f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`)
- **Kết quả kỹ thuật (`status`):** **`VALID_INTEGRITY`** (`violations_count = 0`)
- **Kết quả nghiệm thu (`acceptance_status`):** **`BLOCKED`**

---

## 1. Thống kê xác thực
- **Tổng ứng viên:** `60` (`extracted_existing_on_disk = 60`, tất cả ảnh khớp SHA-256 & source video SHA-256).
- **Checkpoint Provenance:** `100%` khớp `M0` (`f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`).
- **Phân bố lớp dự đoán:** `FIRE = 30`, `SMOKE = 30`.
- **Phân bố split (`split_at_archive`):** `val = 1`, `train = 40`, `test = 19` *(lưu ý: `19` ca Test chỉ để audit, cấm dùng chỉnh ngưỡng)*.
- **Trạng thái Human Review:** **`PENDING_HUMAN_REVIEW = 60`**, **`human_verified = 0 / 50`** (`shortfall_to_target = 50`).
- **Hạn chế / Blocker cần con người xử lý:**
  1. `14` ca đang hold PTS (`ERR_027..057`).
  2. `0` ứng viên False Negative (`fn_candidate_audit.csv` = `0` do Positive GT chưa chốt `0/5`).
  3. Cần 2 reviewer người thật xem video nguồn tại [error_catalog_review_sheet.html](file:///d:/DACN_NCKH/reports/audits/week6/week6_technical_closure_eval_20261210T183940_3c22e125/error_catalog_review_sheet.html) tối thiểu `±5s` và ký mù độc lập `>= 50/60` trường hợp.
- **Test bảo vệ validator:** `tests/test_week6_failure_catalog_validator.py` nằm trong CI Step 9 (`123/123 PASSED`).
