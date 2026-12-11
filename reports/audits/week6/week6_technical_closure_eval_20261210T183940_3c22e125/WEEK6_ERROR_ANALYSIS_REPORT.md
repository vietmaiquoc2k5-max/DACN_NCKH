# WEEK 6 ERROR ANALYSIS REPORT — `week6/technical-closure-20261208` (V3 CLOSURE)

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208`
- **Live Verification (`validate_failure_catalog.py`, `EXIT=0`):**
  `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m scripts.week6.validate_failure_catalog --manifest runs\week6_m0_error_catalog_20261206_ebf22804\human_review_manifest.csv --expected-checkpoint-sha256 f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6 --negative-manifest data\negative_videos_manifest.json --min-verified 50`

---

## 1. Kết quả kiểm tra trực tiếp
- **Integrity Status:** `VALID_INTEGRITY` (`violations_count = 0`, `manifest_sha256 = f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`)
- **Acceptance Status:** **`BLOCKED`**
- **Tổng ứng viên (`total_candidates`):** **`60`** (`extracted_existing_on_disk = 60`, tất cả ảnh khớp SHA-256, `0` vi phạm provenance)
- **Human-Verified:** **`0 / 50`** (`pending_human_review = 60`, `shortfall_to_target = 50`)
- **Checkpoint Provenance:** 100% khớp `M0` (`f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Phân bố lớp dự đoán:** `FIRE: 30`, `SMOKE: 30`
- **Phân bố split (`split_distribution`):** `val: 1` (`P1`), `train: 40` (`P2`), `test: 19` (`P3` audit-only, cấm dùng tinh chỉnh)
- **Gói hỗ trợ con người duyệt (`Contact Sheet` V3):** Đã xuất trang HTML xem nhanh `60` thẻ ứng viên kèm `case_id`, `video_id`, `source_video_sha256`, `pts_seconds`, `frame_index`, `prediction`, `checkpoint_sha256`, `split`, link mở video nguồn tại đúng giây PTS và trạng thái khóa `PENDING_REVIEW` tại `reports/audits/week6/week6_technical_closure_eval_20261210T183940_3c22e125/error_catalog_review_sheet.html` (giữ nguyên 100% thư mục `runs/week6_m0_error_catalog_20261206_ebf22804/` gốc).

## 2. Việc cần hoàn tất bởi Con người (không được tự gắn nhãn bằng AI)
1. Xác minh và xử lý `14` ca hold PTS (`ERR_027, 029, 031, 033, 037, 039, 041, 048, 049, 051, 054, 055, 056, 057`).
2. Bổ sung ứng viên False Negative sau khi Validation Positive GT đạt đồng thuận 2 người (`0/5` hiện tại — `fn_candidate_audit.csv` xác nhận `0` FN được tạo).
3. Hai reviewer người thật độc lập xem video gốc tối thiểu `±5s` và ký mù cho tối thiểu `50 / 60` ứng viên + phân xử bất đồng.
