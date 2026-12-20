# FireWatch Week 6 V12.5

Nhánh `week6/technical-closure-20261208`, baseline `6712714cc8b5078e17577a858578ac6be965ee32`. Source và bằng chứng mới **LOCAL_UNCOMMITTED**.

| Hạng mục | Kết quả | Bằng chứng |
| --- | --- | --- |
| 48 negatives + 5 technical holds | PARTIAL | 53 attempted; 48/48 technical pass; 0 proposable and accepted seconds |
| Human review | PARTIAL | Unsigned coordinator preview only; no draft overwritten or new submission |
| Review preservation | VERIFIED | Current Studio and M0 SQLite bytes checked against V12.4; see preservation receipt |
| PTS Studio import | IMPLEMENTED | Pinned signed receipt, exact case, replay guard and per-case audit; no production import |
| Archived PTS recheck | VERIFIED | 38/38 mappings matched fresh native PTS at the unambiguous native tick and archived delta; no signed approvals |
| Checkpoint lineage | PARTIAL | M0 and Strategy C pins/config/log evidence; no verified B2 or authoritative run/split/permit binding |
| D-Fire provenance | PARTIAL | 752 rows bound to strict manifest across 257 groups; requires owner provenance/rights decision |
| Official event tooling | PARTIAL | Validation scorer, OP selection/lock and checked FAR-Delay plot for pinned complete detection traces; official detector trace capture and independent Test authorization pending |
| Scientific Gate | BLOCKED | phase_3_eligible=false, 0 seconds accepted |
| Official experiments | NOT_RUN | Gate and permit unavailable |
| TARGETED | PASS | 76 passed in 103.45s (0:01:43), exit 0 |
| FULL | PASS | 1333 passed, 15 skipped, 1 warning, 83 subtests passed in 1011.07s (0:16:51), exit 0 |
| BROWSER | FAIL | 1 failed, 9 passed, 26 deselected in 969.90s (0:16:09), exit 1 |
| OPENVINO | PASS | 1 passed in 25.23s, exit 0 |
| Browser retry (one node) | PASS | 1 passed in 53.25s, exit 0 |

Nguồn ngoài cohort có **13997.549317 giây lịch sử** trên tệp đã xác định. Full-pass showinfo native kết hợp với packet metadata FFprobe ghi nhận **13997.549317 giây đạt điều kiện kỹ thuật** ở 48/48 ca. Các lỗi/count/EOF/PTS và NVDEC đối chiếu được lưu riêng. Kiểm tra near-duplicate bằng fingerprint mẫu là triage; các tham chiếu Train/Test, quyền sử dụng, nguồn tự quay và độc lập vật lý cần được xử lý trước khi trình cohort. **0 giây** đề xuất và **0/18.000 giây** được nghiệm thu.

Không phát hành chữ ký hay permit. Kết quả event hiện chỉ được xác minh bằng fixture kỹ thuật. Tái sử dụng source, export đã khóa và không chấm lại backup V12.4. Giữ nguyên Rounding95, Geometry149, PA1, 653 nhóm cách ly, benchmark và bản ZIP V12.4.
