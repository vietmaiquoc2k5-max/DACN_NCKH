# FireWatch V12.4 — phục hồi bằng chứng và review

Baseline `6712714cc8b5078e17577a858578ac6be965ee32` trên `week6/technical-closure-20261208`. Bản sửa và bằng chứng còn LOCAL_UNCOMMITTED. Giữ nguyên ZIP V12.3.

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Review preservation | VERIFIED | 19 focus heads locked; 29 historical locked submissions matched backup |
| POS_08 amendment | PENDING | 0 receipts in current database; 5 existing drafts unchanged |
| Exposure | BLOCKED | 48 pinned sources still present outside cohort; 48 flagged for split provenance; 0 / 18000 s accepted |
| Trust and permit evidence | BLOCKED | 0 candidate envelopes/roots in searched production-form JSON |
| Image ablation runner | IMPLEMENTED | Re-verifies Gate and permit from operator config; exact Validation input files and manifest checked |
| PTS and reviewer tools | IMPLEMENTED | Unsigned preparation and pinned signed approval verification; no PTS HOLD released |
| M0 FP/FN | BLOCKED | 22 locked M0 submissions; 0/50 accepted |
| Targeted | PASS | 56 passed in 5.02s, exit 0 |
| Full | PASS | 1330 passed, 15 skipped, 1 warning, 83 subtests passed in 366.13s (0:06:06), exit 0 |
| Scientific Gate | BLOCKED | phase_3_eligible=false, exit 0; authoritative production scope missing |
| Official experiments | NOT_RUN | OP, event ablation, official Test, FAR and Delay remain blocked |

DB hiện hành khớp snapshot V12.3. Bốn draft dương có xác nhận xem toàn bộ nhưng 0 interval; negative draft B VN_NEG_46 rev 0 còn thiếu xác nhận. Scan 51 backup và 2 snapshot ngoài kho không phát hiện bản khóa bị mất hoặc thay đổi. Không khôi phục bằng ghi DB.

Ledger có 60 nguồn lịch sử và thêm VN_NEG_48 chỉ có trong cohort chính thức. Kiểm tra bản byte khác SHA cho thấy 110 bản sao fixture pytest; không chấp nhận làm nguồn sạch. Cả 48 nguồn ngoài cohort phải kiểm split provenance, quyền nguồn, nguồn tự quay và độc lập vật lý trước khi trình bổ sung. Giữ 0 giây đã được nghiệm thu. Không đề nghị quay lại trước bước sàng lọc bằng chứng đã có.

Runner chỉ triển khai phần ablation ảnh Validation. Các input đã ký phải được vận hành trên snapshot ổn định. Không sử dụng test key trong production, không ký chứng từ thay người khác và không tự mở Gate. Bằng chứng Rounding95, Geometry149, Test27 PA1, D-Fire Clean V1, benchmark và browser đã có được kế thừa. Hồ sơ 752 dòng/257 nhóm và lineage checkpoint giữ trạng thái chờ bằng chứng thật. Xem `HUMAN_ACTIONS_REMAINING_ONLY.md` và `OPERATOR_AND_SIGNING_WORKFLOW.md`.
