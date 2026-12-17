# Blocker còn lại và đề xuất V6

1. **Review độc lập.** Giao riêng `REVIEWER_2_QUEUE_BLIND.csv`. Reviewer thứ hai dùng người và tài khoản riêng, đối chiếu SHA nguồn và tự ghi nhãn. Tách trường hợp bất đồng sang phân xử theo protocol. Không gửi báo cáo owner cùng hàng đợi blind.
2. **Exposure và trust.** Cần signed consensus, verified source/split/checkpoint lineage, signed non-overlapping interval ledger và cohort được phê duyệt. Gate chạy lại vẫn thiếu **18.000 giây** admissible exposure. Việc có hazard hoặc `UNCERTAIN` không cho phép tính cả video vào exposure.
3. **Positive GT.** Đối chiếu bằng chứng ký, người review độc lập và boundary PTS cho năm event Gate còn chờ. Dùng review hiện có và yêu cầu bổ sung đúng phần còn thiếu.
4. **M0 Error Catalog.** Duyệt độc lập các mapping kỹ thuật V5 cho 38 ca trước khi sửa ledger HOLD. Kiểm tra ngữ cảnh `ERR_044` sau hiệu chỉnh. Tiếp tục reviewer thứ hai cho các ca đã submit. Thiếu bounding box gốc và replay config M0 vẫn là blocker cho xác minh nguyên nhân lỗi.
5. **Hạ tầng và xuất bản.** Đề xuất V6 bổ sung export nhận diện review head đã submit, kiểm tra chuỗi attestation có chữ ký, và chạy regression trên Windows runner có quyền tạo symlink. Dùng output mới cho Gate sau khi protocol cho phép ingest và các bằng chứng được phê duyệt.

V6 chỉ là đề xuất trong lượt audit này. `phase_3_eligible=false` và FAR để `null`.
