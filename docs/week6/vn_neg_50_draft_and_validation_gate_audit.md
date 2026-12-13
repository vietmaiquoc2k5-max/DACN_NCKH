# VN_NEG_50 — xác minh Save Draft và Validation Gate

**`VERIFIED_LOCAL_DRAFT`.** Lần kiểm tra ngày 13/12/2026 (+07:00) đọc lại được **`DRAFT`, Revision 5** của `VN_NEG_50`. Payload lưu `decision=VERIFIED_NEGATIVE`. Review chưa Submit. Gate Recovery V1 vẫn `BLOCKED` và video đóng góp **0 giây** exposure đủ điều kiện FAR.

## Snapshot và bằng chứng đọc lại

Git snapshot được kiểm tra là `week6/technical-closure-20261208` tại `cc38fb4ac69138c3d0e13d08abb249c84127bac4`. Bản ghi dưới đây được đọc từ SQLite local. Báo cáo này tóm tắt kết quả kiểm tra.

| Hạng mục | Kết quả |
|---|---|
| Review ID và slot | `979bee55-e4ab-4fd3-86e8-f97464b83e38`, `reviewer01`, head của `annotator_01` |
| Video, trạng thái, revision | `VN_NEG_50`, `DRAFT`, `5`, `submitted_at=NULL` |
| Audit log | `START_DRAFT` lúc `2026-12-13T10:50:13.641555Z`. Có `SAVE_DRAFT` Revision 1–5. Lần cuối lúc `2026-12-13T11:21:19.143225Z` (18:21:19 +07:00). |
| Payload SHA-256 | `615a7284fcb685f0e09546b9cb438f6a2ac35f11c732b37e53f6f2805b365acc`, tính lại từ payload và khớp log Revision 5. Cả năm lần lưu có cùng hash. |
| Semantic và intervals | `decision=VERIFIED_NEGATIVE`, `events=[]`, `uncertain_intervals=[]`. Payload dùng decision thay cho trường presence riêng. |
| Evidence và xác nhận | `evidence_ref=FULL_VIDEO_REVIEW_VN_NEG_50`, `attest_full_view=true`, `attest_independent=true`. Hai cờ thuộc payload Draft. |
| Ghi chú | Khớp nguyên văn ghi chú người dùng cung cấp về việc xem hết, không thấy lửa hoặc khói, sương sáng còn đến khoảng 16:00 và video phát bình thường. Mốc 16:00 nằm trong ghi chú. |
| Vòng đời review | Chưa có `SUBMIT_REVIEW`, lượt reviewer thứ hai, adjudication hoặc export cho VN_NEG_50 trong SQLite đã kiểm tra. |

Kết nối SQLite dùng `mode=ro&immutable=1` và `PRAGMA query_only=ON`. Truy vấn exit `0`, `total_changes=0`, kích thước, mtime và SHA-256 của database trùng trước/sau. Kiểm tra sidecar trước và sau đều không thấy WAL, SHM hoặc rollback journal. Working tree sạch trong lần kiểm toán.

## Source SHA và decode

File local `datasets/negative_videos/VN_NEG_50.mp4` có 21.542.566 byte. SHA-256 tính trực tiếp là `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361`, khớp Draft, Studio catalog, manifest và receipt. SHA của bản phát ở thời điểm người dùng xem chưa được kiểm tra riêng. [Manifest dòng 1684](../../data/negative_videos_manifest.json#L1684)

Receipt lưu `NORMAL_EOF` với FFmpeg hoàn tất, PTS liên tục và **3.305 frame ở 25 fps**. Stream dài **132,20 giây**, container **132,300862 giây**. Receipt ghi chênh lệch so với 3.308 frame khai báo bằng `CONTAINER_FRAME_COUNT_MISMATCH_BUT_DECODE_VERIFIED`. [Receipt decode](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_50/record.json#L112) · [Technical integrity dòng 75](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L75)

## Studio và Gate

Mã tại `070ec028d3df117430b82b1e6bd6a73777a47378` cung cấp `VERIFIED_NEGATIVE` trong Negative Review. Save Draft ghi payload, metadata nguồn và audit hash trong SQLite, tăng revision và giữ trạng thái `DRAFT`. Đường lưu cập nhật review và audit log. [Negative Review và Save Draft](../../ground_truth_studio/app.py#L270) · [Persistence](../../ground_truth_studio/review_repository.py#L228)

Log đã commit tại `e9fc8233c10ed1ac2d25efbf3d31ad9661692928` ghi hai lượt test fixture trên `070ec028`, lần lượt 11 và 2 test passed, đều exit `0`. Kết luận về Draft thật dựa trên truy vấn SQLite. Lần kiểm toán này không chạy lại test hay Gate. [Test evidence](studio_post_fix_evidence_audit.md#L30)

Gate snapshot tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0` giữ VN_NEG_50 trong cohort validation. Row ghi `PENDING_HUMAN_REVIEW`, `PASS_OPENCV_PROBE_UNVERIFIED_EOF` và `admissible_far=false`. Gate vẫn có **0/13** negative verified, **0/5 giờ** FAR admissible và `phase_3_eligible=false`. Receipt EOF và đầu vào kỹ thuật của Gate cần được đối soát trên cùng SHA pin. [Human Review Queue dòng 64](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv#L64) · [Gate row VN_NEG_50](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L241)

Reviewer xác nhận nguồn và quyết định rồi tự Submit khi sẵn sàng. Reviewer thứ hai hoàn tất lượt độc lập trên cùng SHA trước khi điều phối viên phân xử. FAR chỉ được ghi nhận sau khi Gate chấp nhận đầy đủ bằng chứng kỹ thuật và khoa học.
