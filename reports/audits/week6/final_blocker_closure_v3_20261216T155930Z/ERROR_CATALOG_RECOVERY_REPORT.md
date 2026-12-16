# Khôi phục error catalog M0

Local manifest `runs/week6_m0_error_catalog_20261206_ebf22804/human_review_manifest.csv` khớp SHA-256 `f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`. Cả 60 dòng khớp SHA video và ảnh bằng chứng. Có 60 Case ID và 60 cặp source SHA/frame khác nhau. Duplicate theo nội dung hoặc episode chưa xác minh. [Kết quả đối chiếu](raw/error_catalog_identity.json)

Validator chạy exit 0 và ghi `VALID_INTEGRITY`, acceptance `BLOCKED`. Có 60 pending, 0 verified, thiếu 50. V5 giữ 38 PTS HOLD, trong đó 14 thuộc nhóm mismatch trước đây. Chưa có quyết định kỹ thuật độc lập để gỡ HOLD. [Validator](raw/error_catalog_validator.json) · [Hàng đợi HOLD](ERROR_PTS_HOLD_QUEUE.csv)
