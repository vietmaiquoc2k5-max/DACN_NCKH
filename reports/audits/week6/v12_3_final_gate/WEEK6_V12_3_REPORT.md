# FireWatch V12.3 — Gate và hồ sơ người duyệt

Nhánh `week6/technical-closure-20261208`, baseline `6712714cc8b5078e17577a858578ac6be965ee32`. Source và bằng chứng V12.3 còn LOCAL_UNCOMMITTED. Diff gồm thay đổi V12.2 chưa commit và phần V12.3 bổ sung.

Gate dùng pin trust root và scope riêng do nhà vận hành xác nhận, chữ ký chủ dự án, receipt đúng source/timeline và permit gắn artifact. Tính exposure bằng hợp khoảng tick nửa mở và timebase hữu tỷ, kiểm trùng nguồn vật lý theo cohort đã phê duyệt. Đường bundle legacy vẫn chỉ chẩn đoán. Runner chính thức chưa nhận một file Gate JSON như quyền chạy.

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Scope-bound Gate | TESTED | Owner-signed pin, exact evidence, native timeline and scoped permit checked; fixture PASS only |
| Production Gate | BLOCKED | Missing approved operator configuration and signed human inputs, 0/5 positive |
| Exposure | BLOCKED | 0/18000 s accepted; 1197.36 s technical candidates; 48 outside cohort |
| Dataset | PARTIAL | 12983 images and 19589 boxes existing; 752 Train/Val rows in 257 source groups pending |
| M0 / Strategy C / B2 | PARTIAL | Existing lineage receipts; authorized run/dataset linkage and B2 still missing |
| FP/FN catalog | BLOCKED | 0/50 accepted; 22 submitted; 38 PTS HOLD; 19 Test audit-only |
| Browser | PASS (V12.2 reference) | 3 passed, exit 0; no Studio UI/test source change |
| Targeted | PASS | 53 passed in 5.04s, exit 0 |
| Full | PASS | 1327 passed, 15 skipped, 1 warning, 83 subtests passed in 353.18s (0:05:53), exit 0 |
| Phase 3 / OP / ablation / metrics | NOT_RUN | No official execution or FAR/Delay plot at 0 accepted seconds |

Exposure ledger 60 nguồn lịch sử, 19044.435984 giây. Cohort 13 nguồn có 2 cần xác nhận độc lập, 1 draft B, 5 cần phân xử sau khi xác nhận độc lập, 5 technical hold. Nếu toàn bộ 1197.36 giây kỹ thuật qua nghiệm thu, phần thiếu giả định còn 16802.64 giây; hiện thiếu 18000 giây. Xem ledger từng nguồn để ưu tiên phục hồi trước thu bổ sung.

Studio hiện có đã mở tại http://127.0.0.1:8514. Bắt đầu POS_08 theo `STUDIO_WORKFLOW.md`. Không có receipt mới do Codex tự ký. Snapshot D-Fire và benchmark CPU/GPU đã đạt được giữ nguyên. Phê duyệt publication riêng.
