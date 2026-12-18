# Phạm vi commit đề xuất

fix(studio): prioritize pending D-Fire review and resume saved drafts

Baseline 2c4a3f50fc57a3ee34da22cb993c330a1d627a23. Chỉ gồm ground_truth_studio/dfire_page.py, ground_truth_studio/dfire_review.py, tests/test_dfire_v9_2_review.py và thư mục bằng chứng này. Canvas hiện dùng được giữ nguyên. SQLite backup, kết quả kiểm định thực tế và CSV tiến độ riêng ở ngoài Git.

Chờ phê duyệt của chủ dự án trước khi commit/push. Sau khi xuất bản, tạo week6_v9_2_1_evidence.zip trực tiếp bằng git archive và soát CRC, Git blob cùng SHA-256.
