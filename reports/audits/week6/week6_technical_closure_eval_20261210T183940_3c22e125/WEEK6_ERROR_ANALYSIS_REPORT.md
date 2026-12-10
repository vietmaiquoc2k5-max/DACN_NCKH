# WEEK 6 ERROR ANALYSIS REPORT — `week6/technical-closure-20261208` (V2)

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208`
- **Live Verification Command (`2026-12-10`):**
  `D:\DACN_NCKH\.venv\Scripts\python.exe -B -m scripts.week6.validate_failure_catalog --manifest runs\week6_m0_error_catalog_20261206_ebf22804\human_review_manifest.csv --expected-checkpoint-sha256 f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6 --negative-manifest data\negative_videos_manifest.json --min-verified 50 --output-json D:\FireWatch_Audit\week6_closure_v2_70a2e950\catalog_check.json` (`EXIT=0`)

---

## 1. Kết quả kiểm tra trực tiếp (`catalog_check.json`)
- **Integrity Status:** `VALID_INTEGRITY` (`violations_count = 0`, `manifest_sha256 = f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`)
- **Acceptance Status:** **`BLOCKED`**
- **Tổng ứng viên (`total_candidates`):** **`60`** (`extracted_existing_on_disk = 60`, tất cả ảnh khớp SHA-256)
- **Human-Verified:** **`0 / 50`** (`pending_human_review = 60`, `shortfall_to_target = 50`)
- **Checkpoint Provenance:** 100% khớp `M0` (`f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Phân bố lớp dự đoán:** `FIRE: 30`, `SMOKE: 30`
- **Phân bố split (`split_distribution`):** `train: 40`, `test: 19`, `val: 1`

## 2. Việc cần hoàn tất bởi Con người (không được tự gắn nhãn bằng AI)
1. Xác minh và xử lý `14` ca hold PTS (`ERR_027, 029, 031, 033, 037, 039, 041, 048, 049, 051, 054, 055, 056, 057`).
2. Bổ sung ứng viên False Negative từ video dương đã duyệt GT & các ca lỗi decode (`VN_NEG_10/48`, `VN_POS_28`) nếu cần cân bằng 9 nhóm taxonomy.
3. Thực hiện blind dual-human review + independent adjudication cho tối thiểu `50 / 60` ứng viên.
