# FireWatch Week 6 — Kiểm toán M0 Human Review, Ground Truth và Validation Gate

**BLOCKED về nghiệm thu khoa học.** Studio đã triển khai Submit của một reviewer và export ở mức `SINGLE_HUMAN_REVIEWED_PROVISIONAL`. M0 vẫn yêu cầu hai reviewer độc lập để tính ca `VERIFIED`. Kiểm tra gói local xác nhận **17/17 video khớp SHA, 69/69 artifact khớp SHA và kích thước, 60/60 ca còn PENDING_REVIEW**. Snapshot Gate mới nhất đã commit ghi **0/5 positive agreed, 0/13 negative verified, 0 giờ exposure đủ điều kiện FAR và `phase_3_eligible=false`**.

## A–B. Git và phạm vi thay đổi

Phiên kiểm toán đọc `week6/technical-closure-20261208` tại `7e635278ab131763e51724e138c1f008fc6c05e1` ngày 14/12/2026 01:02:41 +07:00. GitHub cùng SHA và working tree sạch. GitHub `main` là `469992308dae646d37ae2036fb9741ec5338d02e`. Merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`. Week 6 đi trước 70 và đi sau 20 commit so với main tại snapshot. Gói M0 được hash trực tiếp từ workspace.

| Commit | Phạm vi |
| --- | --- |
| [`6ec06e407ed8a6043d003dbbdca6958080b5fce6`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/6ec06e407ed8a6043d003dbbdca6958080b5fce6) | Studio, single reviewer exporter và dữ liệu phục hồi. |
| [`e44d85e46a36de2374e3b872f5c54e8142ded856`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e44d85e46a36de2374e3b872f5c54e8142ded856) | Đồng bộ báo cáo M0 và tooling Gate Tuần 6. |
| [`ec6656eb4ef029188ae33c481a21aa94cbec41cd`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ec6656eb4ef029188ae33c481a21aa94cbec41cd) | Validator M0, test fixture và receipt. |
| [`ee5bcd3f275a07209e9f565219e55e4482a70cd0`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ee5bcd3f275a07209e9f565219e55e4482a70cd0) | Recovery V1 gồm Gate JSON, bảng provenance và log test. |
| [`070ec028d3df117430b82b1e6bd6a73777a47378`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/070ec028d3df117430b82b1e6bd6a73777a47378) · [`e9fc8233c10ed1ac2d25efbf3d31ad9661692928`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e9fc8233c10ed1ac2d25efbf3d31ad9661692928) | Sửa resume Draft trong `app.py`, regression UI và báo cáo test hậu fix. |
| [`789127015f457e2e52b98e64284652d866a33594`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/789127015f457e2e52b98e64284652d866a33594) · [`77a957b3909949d96f12b0cd278702ecb8ac959f`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/77a957b3909949d96f12b0cd278702ecb8ac959f) · [`11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d) · [`7e635278ab131763e51724e138c1f008fc6c05e1`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/7e635278ab131763e51724e138c1f008fc6c05e1) | Báo cáo Revision 3, toàn bộ P3, khôi phục bằng chứng và kiểm toán label ERR_006. |

## C–E. Studio, ERR_006 và chế độ một reviewer

| Hạng mục | Kết quả tại HEAD kiểm toán |
| --- | --- |
| Semantic toàn video | Negative Review có VERIFIED_NEGATIVE, CONTAINS_FIRE, CONTAINS_SMOKE, UNCERTAIN. VERIFIED_NEGATIVE yêu cầu events và uncertain_intervals rỗng. [UI dòng 270](../../ground_truth_studio/app.py#L270) · [Service dòng 28](../../ground_truth_studio/annotation_service.py#L28) |
| Interval | FIRE/SMOKE lưu vào events, UNCERTAIN lưu vào uncertain_intervals. NEGATIVE là mã CSV export cho semantic âm tính toàn video. [UI dòng 233](../../ground_truth_studio/app.py#L233) · [Model dòng 66](../../ground_truth_studio/models.py#L66) · [Export schema dòng 39](../../ground_truth_studio/EXPORT_SCHEMA.md#L39) |
| Submit một reviewer | Annotator đã xác thực có thể Submit review của họ. Service kiểm SHA nguồn và hash lại khi submit, kiểm evidence reference, full-view attestation, frozen GT và attestation độc lập cho lượt A/B. [Kiểm SHA](../../ground_truth_studio/video_service.py#L30) · [Điều kiện Submit](../../ground_truth_studio/annotation_service.py#L39) |
| Transaction và duplicate | CAS theo review ID, owner, revision và DRAFT. Trigger khóa SUBMITTED. Transaction SQLite lưu revision và audit event với actor, UTC, action và payload SHA-256. Blind re-review tạo review ID riêng. [Trigger](../../ground_truth_studio/review_repository.py#L73) · [Transaction](../../ground_truth_studio/review_repository.py#L228) |
| Single reviewer export | Chỉ lấy review SUBMITTED của chính annotator. Rehash video, kiểm frozen GT và attestation. Bundle tạo trong private exports, ghi reviewer ID/person ID và provenance. `cross_verified=false`, `far_eligible=false`, `verified_negative_exposure_sec=null`. Cùng một người re-review chỉ cung cấp so sánh nội bộ. [Điều kiện export](../../ground_truth_studio/single_reviewer.py#L34) · [Trạng thái export](../../ground_truth_studio/single_reviewer.py#L108) |
| Cross-verification | Phân xử dùng cặp Submit của hai người khác nhau. Event export sau phân xử vẫn là HUMAN_ADJUDICATED_CANDIDATE với pending_verification. [Kiểm cặp reviewer](../../ground_truth_studio/review_repository.py#L243) · [Candidate export](../../ground_truth_studio/export_service.py#L125) |

**ERR_006.** Manifest local, catalog và mapping cùng ghi VN_NEG_03, split val, frame 414, PTS 13,8 giây và đường dẫn `datasets/negative_videos/VN_NEG_03.mp4`. Packet rank là 414, PTS 211968 tick với time base 1/15360. SHA nguồn `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94`, dự đoán SMOKE với confidence 0,4187. JPEG `ERR_006_VN_NEG_03_f000414.jpg` có 293991 byte và SHA `2795ca33fd8827b3ad6cbcffc44c0001d7e1a082775bb3490adf12cd90f613ed`. Cả MP4 và JPEG local khớp pin. Worksheet V5 ghi cửa sổ 8,8–18,8 giây. [Worksheet V5 dòng 2](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99/reports/audits/week6/week6_closure_v5_20261211T082124Z/FAILURE_CATALOG_REVIEWER_A_V5.csv#L2) · [Mapping PTS dòng 2](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/pts_frame_mapping_audit.csv#L2)

Người dùng báo đã xem từ đầu đến cuối, không tua, không thấy FIRE/SMOKE và video phát bình thường. Đường phố, trời xám và khả năng nhầm bụi/sương là quan sát và giả thuyết của người dùng. Quan sát phù hợp với VERIFIED_NEGATIVE ở cấp video. Nếu review trong ngữ cảnh xác nhận cảnh báo SMOKE là báo giả, kết quả cấp alert là FP. Nguyên nhân báo nhầm chưa xác minh. Manifest M0 vẫn để trống GT, hai reviewer và hai quyết định. Báo cáo trước ghi Draft Revision 3 của VN_NEG_03 có VERIFIED_NEGATIVE. Trạng thái Submit, export và DB live chưa được kiểm trong phiên này. [Audit Revision 3](vn_neg_03_revision_3_integrity_audit.md) · [Audit nhãn](m0_err_006_negative_label_audit.md)

## F. Tính nhất quán validator M0

| Hạng mục | Kỳ vọng | Hành vi và mức độ |
| --- | --- | --- |
| Mã quyết định | SOP và validator chấp nhận cùng mã. | SOP local `human_review_instructions.md` dòng 16–20 dùng CONFIRMED_FP, TRUE_HAZARD_FIRE, TRUE_HAZARD_SMOKE, INCONCLUSIVE. Validator chỉ nhận FP, FN, TP, AMBIGUOUS. **Cao / FAIL**. Hồ sơ đúng SOP có thể bị từ chối. [Enum dòng 28](../../scripts/week6/validate_failure_catalog.py#L28) |
| Taxonomy | SOP và validator dùng cùng mã nguyên nhân. | SOP dòng 31–43 có CLOUD_OR_FOG và DUST_OR_HAZE. Validator dùng FOG_STEAM_DUST. **Cao / FAIL** đối với nghiệm thu M0. [Taxonomy dòng 30](../../scripts/week6/validate_failure_catalog.py#L30) |
| Adjudication khi bất đồng | Phân xử khi khác quyết định hoặc nguyên nhân. | Validator chỉ yêu cầu adjudication khi quyết định khác. Ca cùng quyết định, khác nguyên nhân hợp lệ có thể được tính VERIFIED và thống kê theo nguyên nhân reviewer 1. **Cao / FAIL**. [Điều kiện dòng 271](../../scripts/week6/validate_failure_catalog.py#L271) |
| Một hoặc hai reviewer | VERIFIED phải có hai reviewer thật, khác nhau, timestamp và attestation. | Rule đã triển khai. PENDING_REVIEW chưa vào nhánh kiểm VERIFIED. M0 chưa có trạng thái riêng cho một reviewer và validator không yêu cầu `ground_truth`. Studio provisional giữ phạm vi riêng. [Quy tắc dòng 234](../../scripts/week6/validate_failure_catalog.py#L234) |

## G. Toàn vẹn gói M0

| Kiểm tra chỉ đọc | Kết quả |
| --- | --- |
| SHA MP4 local | **17/17** khớp manifest. |
| Artifact SHA và byte | **69/69** khớp `artifact_sha256.txt`, gồm **60/60 JPEG** khớp pin. SHA checksum manifest `f12fb672ea8efa0173b09c074fc4ff5ef339c475d22cd0f0b604ac5400e57121`. |
| Membership và provenance | `human_review_manifest.csv`, `candidate_mapping.csv`, `error_cases_catalog_m0.csv` cùng 60 ID, video, timestamp và frame. Split manifest HEAD khớp **40 Train / 1 Val / 19 Test**. Mọi ca PENDING_REVIEW, reviewer và GT để trống. Checkpoint M0 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`. |
| Receipt decode | `run.log` ghi SHA/FPS. Receipt FFmpeg v1 ghi exit 0 cho cả 17 nguồn cùng SHA. VN_NEG_01, 03, 04 có NORMAL_EOF ở v1. 14 nguồn còn lại NEEDS_REVIEW ở v1 và NORMAL_EOF ở v2 cùng SHA, exit 0. Decode mới NOT_RUN. |
| FN và holdout | `provenance_summary.json` ghi extractor exit 0 và không drift đầu vào. `fn_candidate_audit.csv` ghi 5 positive Validation pending, 0 FN sinh ra. 19 ca Test giữ audit-only. |

Audit trước tìm trong cây Git. Phiên này đọc byte từ workspace và xác nhận bản local đúng SHA. File lịch sử cùng tên `VN_NEG_03.mp4.mp4` vẫn khác nguồn pin. [Audit khôi phục](m0_evidence_recovery_frame_mismatch_audit.md) · [Receipt v1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/6ec06e407ed8a6043d003dbbdca6958080b5fce6/runs/benchmarks/week4_dataset_recovery/run_20261113_v2/audit_records) · [Receipt v2](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/fe6e22998adb1269ec4b0be081fa1815ea94714a/runs/benchmarks/week4_decode_audit_v2/run_20261113/records)

## H. Scientific Gate

- **Positive BLOCKED, 0/5 agreed.** POS_07 và POS_08 có SHA khác giữa AVI trong Studio và MP4 worksheet. Offset lịch sử POS_07 FIRE là 80,28 giây trên MP4 stream 73,88 giây. POS_08 FIRE và SMOKE có offset 25,80 giây trên MP4 stream 10,706089 giây. POS_17/18 SMOKE còn thiếu ánh xạ nguồn AVI–MP4 và agreement. Studio matching dùng cùng lớp và dung sai 0,5 giây cho cả onset và offset. Gate kiểm biên hợp lệ rồi dùng CONFIRM_EVENT và dung sai onset 0,5 giây cho consensus. [Đối chiếu nguồn](pre_priority_3_validation_gate_recheck.md#L42) · [Studio matching](../../ground_truth_studio/models.py#L82) · [Gate consensus](../../scripts/validate_week6_gate.py#L940)
- **Negative và exposure BLOCKED.** Snapshot 12/12/2026 10:26:37 +07:00 ghi cùng SHA cho VN_NEG_03, nhưng content decision vẫn PENDING_HUMAN_REVIEW, verdict PASS_OPENCV_PROBE_UNVERIFIED_EOF và admissible_far=false. Gate ghi 0/13 verified, 0/5 giờ exposure và phase_3_eligible=false. FAR chưa xác định. Còn thiếu review, chữ ký, signed eligible intervals, inference coverage gắn run và physical split/checkpoint lineage. [Gate snapshot](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) · [Gate fail-closed](../../scripts/validate_week6_gate.py#L1635)

## I. Test và ma trận nghiệm thu

| Hạng mục | Kết luận |
| --- | --- |
| Technical implementation | **VERIFIED ở mức source** cho Submit một người, export provisional, khóa revision và frozen GT. |
| Test đã lưu | **TESTED / PASS ở SHA tương ứng.** Recovery V1 ghi 163 passed, 6 subtests passed, exit 0 trên b20872ef… Hậu fix 070ec028… có hai lượt 11 passed và 2 passed, exit 0, gồm luồng một người submit, export và blind re-review. [Recovery V1 test report](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/GT_STUDIO_TEST_REPORT.md) · [Hậu fix](studio_post_fix_evidence_audit.md) |
| Test validator M0 | **PARTIAL / NOT_RUN phiên này.** Có fixture pending, thiếu hoặc trùng reviewer, tự nâng trạng thái, hash ảnh/checkpoint sai và hai reviewer hợp lệ. Chưa thấy test cho mã SOP tương thích hoặc cùng quyết định nhưng khác nguyên nhân. [Test validator](../../tests/test_week6_failure_catalog_validator.py#L68) |
| Human review M0 | **BLOCKED.** 60 pending, 0/50 ca đạt ngưỡng xác minh. |
| GT verification | **BLOCKED.** Thiếu agreement và provenance cho GT chính thức. Submit/export đang chạy của VN_NEG_03 **NOT_VERIFIED**. |
| Scientific Gate | **BLOCKED.** phase_3_eligible=false. |
| Week 6 overall acceptance | **BLOCKED.** Toàn vẹn gói kỹ thuật đã xác minh. Human review, GT chính thức và Gate còn thiếu. |

## J–L. Blocker, hành động của chủ dự án và phạm vi cần cấp quyền

1. Chủ dự án xác định mục tiêu một người ở mức provisional hay nghiệm thu chính thức. Luồng Studio provisional đã có. Review chính thức M0 và GT cần reviewer độc lập theo protocol hiện hành. Ghi nhận quan sát ERR_006 trên đúng nguồn và ngữ cảnh. Giữ nguyên nhân cảnh báo ở trạng thái chưa xác định cho đến khi có bằng chứng.
2. Điều phối viên chốt nguồn và timeline của POS_07/08/17/18, hoàn tất review âm tính và receipt kỹ thuật đúng SHA, rồi đối chiếu chữ ký, eligible intervals và inference coverage. Giữ 19 Test audit-only.
3. Sau khi có quyền, agent đồng bộ SOP/validator, bổ sung điều kiện phân xử nguyên nhân và chạy regression trên fixture cô lập. Việc thay đổi protocol, Submit, export hoặc chạy lại Gate cần quyền riêng.

Phiên audit chỉ đọc Git, source, log và bằng chứng local. Không chạy test, decode, inference hoặc Gate. Phiên đồng bộ sau audit chỉ lưu báo cáo này theo yêu cầu của chủ dự án.
