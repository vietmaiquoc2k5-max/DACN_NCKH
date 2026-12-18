# Phạm vi công bố V9.2.2

`feat(studio): automate D-Fire rounding proposals and controlled batch approval`

Baseline `40ab7a2c254cfa6a941ab41b10e01bba2f14f36d` trên `week6/technical-closure-20261208`. Phạm vi gồm `ground_truth_studio/dfire_rounding.py`, `ground_truth_studio/dfire_review.py`, `ground_truth_studio/dfire_page.py`, `tests/test_dfire_v9_2_review.py` và thư mục bằng chứng này. Ba tệp đã stage từ trước giữ riêng.

Chờ chủ dự án phê duyệt commit và push. Sau đó xuất các tệp trong phạm vi bằng `git archive` từ commit bàn giao, đối chiếu CRC, SHA-256 và Git blob. Backup SQLite và dữ liệu riêng tư nằm ngoài commit.
