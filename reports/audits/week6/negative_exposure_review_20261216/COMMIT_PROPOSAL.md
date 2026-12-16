# Đề xuất commit Giai đoạn 2

Commit đề xuất `feat(week6): prepare negative exposure review handoff`. Nhánh `week6/technical-closure-20261208`. Commit/push chờ người dùng phê duyệt.

| Phạm vi | Tệp |
|---|---|
| Studio | `ground_truth_studio/app.py`, `negative_exposure.py`, `annotation_service.py`, `export_service.py`, `single_reviewer.py` trong cùng thư mục |
| Tạo hàng đợi | `scripts/week6/prepare_negative_exposure_review.py` |
| Regression | `tests/test_gt_studio_negative_exposure.py`, `tests/test_gt_studio_ui.py` |
| Evidence | Các tệp được liệt kê trong `ARTIFACT_SHA256SUMS.txt` và tệp checksum đó |

Khi được duyệt, stage bằng đường dẫn tường minh, kiểm tra diff của đúng phạm vi và commit bằng `git commit --only` với danh sách đã duyệt. Các tệp đã stage từ trước `DACN_NCKH.bundle`, `branches.txt`, `commits.txt` cùng thay đổi V3 ngoài A3 là phạm vi riêng. Receipt private chứa quyết định, notes, reviewer hoặc chữ ký được giữ tại Studio.
