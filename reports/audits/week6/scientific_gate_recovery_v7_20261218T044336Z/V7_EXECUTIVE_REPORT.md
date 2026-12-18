# FireWatch · Scientific Gate Recovery V7

Nhánh week6/technical-closure-20261208, source HEAD a8dd30e98adc67cb60cdb8e94d10e380a82cc685. **V7 PARTIAL. Scientific Gate BLOCKED, phase_3_eligible=false.** Exit validator 0. Positive 0/5, Negative 0/13, exposure 0/18.000 s, FAR undefined.

13 paired locked records, 0 verified A/B. Có 10 bất đồng và một trường hợp thiếu reviewer. VN_NEG_46 giữ bản khóa và head DRAFT mới. VN_NEG_47 có hai đoạn đã khóa; VN_NEG_50 khớp frame lưu và chờ xác nhận cảnh.

Nguồn positive: 5 mục chưa duyệt. EOF {'NORMAL_EOF': 8, 'NEEDS_REVIEW': 4, 'DECODE_ERROR': 1}. VN_NEG_48 DECODE_ERROR (COUNTS_DECODER_OR_PROBE_ERRORS). Candidate âm tính lịch sử 19044.435984 s và đồng thuận sơ bộ 3976.613333 s, trong cohort 102.580000 s. D-Fire exact overlap {'train:val': 2547, 'train:test': 0, 'val:test': 0}. Approved lineage và trust chưa đủ.

V7 tạo deterministic candidate với 15 records, 0 admissible. Snapshot đầu khớp byte với bàn giao trước. Sau ba lượt Submit POS_07/POS_08 và một lượt mở draft POS_17 của reviewer, còn nguyên 27 bản khóa, 211 audit rows ban đầu và M0 64 revisions. Ba bản mới khớp AVI và audit, còn nguồn worksheet MP4 chưa khớp.

Targeted exit 0: 103 passed, 1 skipped in 90.33s (0:01:30). Final candidate exit 0: 9 passed in 27.82s. Full exit 1: 5 failed, 1230 passed, 8 skipped, 1 warning, 83 subtests passed in 382.52s (0:06:22). Chờ phê duyệt commit/push.

## Xác minh trước công bố

Snapshot giữ nguyên 30 SUBMITTED, 222 dòng audit và 64 revision M0 từ V7. Các phiên âm tính khớp từng trường. Reviewer 2 có bốn sự kiện ở head hiện hành và POS_08 FIRE ở phiên lịch sử riêng; cả năm khớp native PTS trên AVI. Reviewer 1 còn bốn DRAFT. Byte AVI chưa gắn được với MP4 worksheet.

Không có nguồn ngoài cohort trong ledger hiện tại thuộc Val. Gate chạy lại 2026-12-18T07:48:55.332609+00:00, exit 0, vẫn BLOCKED với 0/5 positive, 0/13 negative và 0/18.000 giây. Xem FINAL_PUBLICATION_VERIFICATION.json và hàng đợi mới.
