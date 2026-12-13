# FireWatch — rà soát Validation Gate trước Priority 3

**Priority 1: `BLOCKED`. Priority 2: `BLOCKED`. Scientific Gate: `BLOCKED`, `phase_3_eligible=false`.** Gói M0 local khớp 69/69 checksum và giữ đúng **1 Validation / 40 Train / 19 Test**. Priority 3 chờ chủ dự án xem báo cáo trước khi bắt đầu.

## 1. Git và phạm vi

Snapshot ngày 13/12/2026 (+07:00). HEAD local, ref tracking và GitHub của `week6/technical-closure-20261208` cùng là `30549b926fc9498f7c95509ef5b4ec2f3e652b13`. `main` trỏ tới `469992308dae646d37ae2036fb9741ec5338d02e`. Merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`. `git rev-list --left-right --count HEAD...origin/main` trả **66 / 20**. Working tree sạch trong lần rà soát.

- Human-review audit `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d`, EOF closure `639eb06a7e251ec6e1be937b66222d2b7e055e9a`, merge optimization trên main `dd83b70603bb9c4fa08f6345fa84429b7acce4eb`. GitHub không công bố `refs/heads/fix-4`.
- Gate gần nhất được commit trên nhánh Tuần 6 là `ee5bcd3f275a07209e9f565219e55e4482a70cd0`. Từ đó tới snapshot, `070ec028d3df117430b82b1e6bd6a73777a47378` sửa resume Draft và test UI, `e9fc8233c10ed1ac2d25efbf3d31ad9661692928` ghi test sau fix, còn các commit POS/VN_NEG bổ sung audit đến `30549b92`.
- Kết quả đọc SQLite và hash media dưới đây là snapshot local mới nhất tại lần kiểm tra. Gate và decode là kết quả lưu trong artifact. Báo cáo này được công bố bằng một commit tài liệu sau lần rà soát.

## 2. Priority 1 — Negative Validation Cohort 12

Cả **12/12** file nguồn local tại `datasets/negative_videos/<ID>.mp4` đã được hash và khớp SHA pin trong Recovery V1 và Gate. Cả 12 còn nằm trong split `val`. Các đường dẫn nguồn pin không có trong cây Git của HEAD. Upstream provenance của 12 nguồn ghi `UNKNOWN_SOURCE`. Thời lượng dưới đây là thời lượng stream. [Technical integrity](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv) · [Source provenance](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv)

| ID | SHA-256 nguồn tính trực tiếp | Stream (s) / FPS / frame | Draft có hash khớp audit log · lần lưu cuối 13/12/2026 UTC |
|---|---|---|---|
| `VN_NEG_03` | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | 35.1 / 30.0 / 1053 | r3 · 06:12:34 · `VERIFIED_NEGATIVE` |
| `VN_NEG_42` | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` | 321.52 / 25.0 / 8038 | r1 · 07:27:15 · `VERIFIED_NEGATIVE` |
| `VN_NEG_43` | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | 48.7 / 30.0 / 1461 | r2 · 07:53:44 · `VERIFIED_NEGATIVE` · evidence ref khác chuỗi kỳ vọng |
| `VN_NEG_44` | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | 322.0 / 25.0 / 8050 | r2 · 08:14:39 · `CONTAINS_FIRE` · thiếu interval tương ứng |
| `VN_NEG_45` | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | 187.8 / 25.0 / 4695 | r7 · 09:06:46 · `CONTAINS_SMOKE` · thiếu interval tương ứng |
| `VN_NEG_46` | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` | 432.36 / 25.0 / 10809 | r3 · 10:25:09 · `VERIFIED_NEGATIVE` |
| `VN_NEG_47` | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | 3286.766667 / 30.0 / 98603 | r12 · 13:59:38 · `UNCERTAIN` |
| `VN_NEG_49` | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` | 52.96 / 25.0 / 1324 | r4 · 10:50:39 · `UNCERTAIN` |
| `VN_NEG_50` | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` | 132.2 / 25.0 / 3305 | r5 · 11:21:19 · `VERIFIED_NEGATIVE` |
| `VN_NEG_51` | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | 67.48 / 25.0 / 1687 | r4 · 11:38:46 · `VERIFIED_NEGATIVE` |
| `VN_NEG_52` | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | 84.92 / 25.0 / 2123 | r3 · 12:09:58 · `VERIFIED_NEGATIVE` |
| `VN_NEG_53` | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` | 75.08 / 25.0 / 1877 | r5 · 13:40:20 · `VERIFIED_NEGATIVE` |

- **Kỹ thuật `PASS` theo receipt:** Recovery V1 ghi `NORMAL_EOF` và FFmpeg/ffprobe exit `0/0` cho cả 12. Receipt v2 của 11 ca `42–47, 49–53` cho biết PTS liên tục, 0 gián đoạn frame và 0 lần DTS lùi. `03` có receipt full-decode v1 cùng probe PTS đầu và gần cuối. Chưa xác minh full-timeline PTS receipt v2 riêng cho `03`. [Receipt Week 4 v2](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/fe6e22998adb1269ec4b0be081fa1815ea94714a/runs/benchmarks/week4_decode_audit_v2/run_20261113/records) · [Receipt v1 của 03](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/6ec06e407ed8a6043d003dbbdca6958080b5fce6/runs/benchmarks/week4_dataset_recovery/run_20261113_v2/audit_records/VN_NEG_03.json)
- **Human review `PARTIAL`:** 12 Draft của `annotator_01` có actor đúng owner, hash khớp audit log, notes và hai cờ xác nhận. Có 8 `VERIFIED_NEGATIVE`, 2 `UNCERTAIN` và 2 quyết định có lửa/khói. Chưa có submission hoặc adjudication cho các review này trong snapshot đã kiểm tra. Timestamp trong bảng là thời điểm Save Draft. Worksheet Gate vẫn để trống reviewer và review timestamp, với `PENDING_HUMAN_REVIEW`. [Worksheet âm tính](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv)
- **FAR `BLOCKED`:** Gate dùng cặp `PROBED_OPENCV_OK_UNVERIFIED_EOF` / `PASS_OPENCV_PROBE_UNVERIFIED_EOF` ở cả 12 row, dù các receipt kỹ thuật ghi EOF. Cohort 13 của Gate còn có `VN_NEG_48` với `TRUNCATED_STREAM`. Cả 12 row scope Priority 1 có `admissible_far=false`. Thiếu review được ký, interval ledger và receipt inference coverage theo run. [Gate Recovery V1](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## 3. Priority 2 — Positive Validation

Đã hash lại 4 AVI và 4 MP4 local. Tất cả khớp source receipt tương ứng. Bốn Draft Studio hiện hành gắn nguồn AVI, có `SAVE_DRAFT` khớp hash payload, `events=[]` và chưa Submit. Các mốc dưới đây là annotation lịch sử.

| Event | Status | Evidence | Blocker |
|---|---|---|---|
| POS_07 FIRE | BLOCKED | 0,10–80,28 s. AVI `posVideo5.874.avi` dài 80,2802 s, SHA `dd0461b4fc585efa27c7dd632b642a93cfbddced1acb25a6c3462618aa188454`. MP4 worksheet dài 73,88 s theo stream, 73,955556 s theo container, SHA `60d119f204a1da65f641e46d5774c5452711e0d1d0f5977fe41622a6ff5339e7`. Draft r3. | Offset vượt 6,40 s trên stream MP4. |
| POS_08 FIRE | BLOCKED | 0,40–25,80 s. AVI `posVideo6.875.avi` dài 25,80 s, SHA `94bd37ea4a952fab0d76028c199607d0f42c2b58df312ab53bea5954599e7912`. MP4 worksheet dài 10,706089 s theo stream, 10,736792 s theo container, SHA `ecdccc494555a09ae60bedfd4fe67100be90446316fe083a914ac4ff4a654870`. Draft r3. | Offset vượt 15,093911 s trên stream MP4. Draft chưa có event. |
| POS_08 SMOKE | BLOCKED | 8,80–25,80 s, cùng cặp nguồn. | Cùng lỗi biên. Evidence ref của Draft không khớp chuỗi kỳ vọng. |
| POS_17 SMOKE | BLOCKED | 0,40–20,10 s. AVI `testpos06.822.avi` dài 20,10 s, SHA `fb28263a6215465aaa617ddc52e4f08d498f37dcbc7a80687282f0722fa4975b`. MP4 worksheet dài 1.500,44 s, SHA `12b0557237d1f68acf667f8574011b4ff542d3241305fd4efab8d06bf541408e`. Draft r4. | Trong biên MP4, nhưng chưa có mapping nội dung/PTS. Draft chưa có event và evidence ref khác chuỗi kỳ vọng. |
| POS_18 SMOKE | BLOCKED | 11,20–70,10 s. AVI `testpos07.823.avi` dài 70,10 s, SHA `f6d26e5c3a9552819590ece4e9acd1c7d160e6ab66ec3985d8999390b7d41c4f`. MP4 worksheet dài 4.425 s, SHA `beb07e78c7e95e21530f6b64018ef6538935b4d1b9709ed0bb108e558eea303f`. Draft r7. | Trong biên MP4, nhưng chưa có mapping AVI–MP4. Còn thiếu hai frame/PTS reviewer xác nhận và event trong Draft. |
| Reviewer 2 và điều tra của owner | NOT_VERIFIED | Gate ghi 5/5 `PENDING_REVIEW`, reviewer 2 trống. Preflight ghi xung đột POS_07/POS_08. | Chưa có quyết định xác nhận nguồn có thẩm quyền, ánh xạ timeline hoặc agreement đã ký. |

[Worksheet dòng 2–6](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv#L2) · [Đối soát PTS dòng 35–39](../../FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md#L35) · [Studio readiness preflight](../../reports/audits/week6/WEEK6_STUDIO_READINESS_20261212.md)

## 4. Ground Truth và Gate

| Item | Status | Evidence | Blocker |
|---|---|---|---|
| Schema và event trùng chính xác | PASS | `events.jsonl` có 35 record, 24 `pending_verification` và 11 `cross_verified`. Không phát hiện thiếu trường cốt lõi, label ngoài enum, mốc không hữu hạn hoặc khóa event trùng theo ID/label/onset/offset. | Kiểm tra cấu trúc chưa xác minh biên trên nguồn có thẩm quyền. |
| Split và near-duplicate | PARTIAL | Split manifest tại HEAD không có video ID thuộc nhiều split. Có cặp `VN_POS_50`/`VN_POS_51` cùng SHA và 83 cặp gần trùng chờ xử lý theo báo cáo. | Chưa có bằng chứng Gate xác nhận physical split và checkpoint lineage. [Duplicate/split audit](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/DUPLICATE_SPLIT_AUDIT.md#L64) |
| Reviewer, exposure và fail-closed | BLOCKED | Gate kiểm tra danh tính khác người, attestation, ISO timestamp, biên nguồn, SHA và trùng hash. Code giữ Gate đóng khi thiếu trust root, chữ ký, physical split/checkpoint lineage, signed intervals và inference coverage. | Cần nguồn/interval đúng, review độc lập và các receipt được ràng buộc vào cùng run. [Gate implementation](../../scripts/validate_week6_gate.py#L1510) · [Fail-closed](../../scripts/validate_week6_gate.py#L1635) |
| Receipt Gate | BLOCKED | Recovery V1 lúc 12/12/2026 10:26:37 +07:00 ghi **0/5 positive agreed**, **0/13 negative verified**, **0/5 giờ FAR** và `phase_3_eligible=false`. | Chưa có Gate run mới ràng buộc các receipt kỹ thuật và Draft local đã đối chiếu. |

## 5. Artifact provenance

SHA dưới đây tính từ Git blob, trừ các file M0 ghi rõ local. `Recovery V1` là `reports/audits/week6/gt_recovery_v1_20261212T025600Z/`.

| Artifact | Commit / run | SHA-256 |
|---|---|---|
| `Recovery V1/raw/gate_audit/validation_gate_result.json` | `ee5bcd3f275a07209e9f565219e55e4482a70cd0` | `8d65ed34b24e315ca0bd7665b76c683b5afb3c6f9d9d69febd2571dcf2ecb2de` |
| `Recovery V1/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv` | `ee5bcd3f275a07209e9f565219e55e4482a70cd0` | `9d22498f9deaf044ff005c232a6d3f3674209be3b3f96f3f377516e42170a325` |
| `Recovery V1/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv` | `ee5bcd3f275a07209e9f565219e55e4482a70cd0` | `87b6570b2ede12d1a88c488bbb743781a9b02419715605daf255097dcecf83f8` |
| `reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv` | `e44d85e46a36de2374e3b872f5c54e8142ded856` | `992f9fc58bee866e66b64bf38371afe5f80d2aa2d06f891b2b028fa2e2dae842` |
| `reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv` | `e44d85e46a36de2374e3b872f5c54e8142ded856` | `a74bdee062c1c74b1c95d4ce6973c85c1b7b5c764c237e49f376660634bb20eb` |
| `data/ground_truth/events.jsonl` | `30239cc18f07a963b97461e7191b8d11e2e70cbf` | `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3` |
| `Recovery V1/raw/gt_studio_and_gate_tests.log` | `ee5bcd3f275a07209e9f565219e55e4482a70cd0` | `c57c8065b7c8ddea4c53cc2ea98d3df492e41c5782a055eda70524d947bb24ae` |
| `cohort_native_pts_probes.json` | `e44d85e46a36de2374e3b872f5c54e8142ded856` · blocker closure | `85445c00f4a1d4a32650fbe2615f4532a6aae4cd1344b0c61cf070849a9dd920` |
| `m0_package_verification.json` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` · `week6_human_review_audit_20261206_ebf22804` | `0d691ed3e969f21d3d97e99d3298cb56ebdfcefb62cfaf5ab5c5d4f49a5e8d09` |
| `pts_frame_mapping_audit.csv` | cùng commit và run audit | `1d47be05852441106f71384fedae188d2ac21b18869b6cf74044f3856fc17212` |
| M0 `artifact_sha256.txt`, local | `week6_m0_error_catalog_20261206_ebf22804`, source HEAD `ebf228043e1b7049821c0fbbd5acc35f032df123` | `f12fb672ea8efa0173b09c074fc4ff5ef339c475d22cd0f0b604ac5400e57121` |
| M0 checkpoint `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` | `1e76b21d099e56fe5bc4ef9b7afc0ae09f197a57` · `run_20261111_233035_neg_full` | `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, blob Git thường, khớp file local |

## 6. Priority 3 — readiness và việc cần chủ dự án làm

Gói M0 local khớp **69/69** SHA và kích thước. Chính xác 60 ID `ERR_001–ERR_060`, cả 60 giữ `PENDING_REVIEW`, GT trống, cùng SHA checkpoint M0. Cả 17 nguồn local khớp manifest. 19 ca Test có đủ ảnh và nguồn khớp SHA. Split khớp manifest HEAD, gồm 1 Val (`ERR_006`, VN_NEG_03), 40 Train và 19 Test. Không dùng legacy catalog làm dữ liệu thay thế.

**Test — `TEST_AUDIT_ONLY_NO_TUNING`:** ERR_032, ERR_018, ERR_034, ERR_026, ERR_016, ERR_008, ERR_001, ERR_012, ERR_028, ERR_030, ERR_005, ERR_007, ERR_010, ERR_020, ERR_003, ERR_024, ERR_036, ERR_022, ERR_014. Audit lịch sử báo 14 ca lệch decode theo timestamp. Tập 14 ca đó không giao với 19 ID Test vừa đối chiếu. Không chạy lại mapping. Với `ERR_006`, receipt cũ ghi PTS 13,8 giây, manifest frame 414 và packet rank 414. Catalog, manifest review và ảnh M0 là file local. Receipt audit là artifact tracked. [Báo cáo gói M0](../../reports/audits/week6/WEEK6_M0_ERROR_CATALOG_REBUILD.md) · [Receipt xác minh M0](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/m0_package_verification.json)

1. Kiểm tra evidence ref của VN_NEG_43, bổ sung interval cho VN_NEG_44/45 nếu reviewer giữ quyết định hiện tại và xử lý bất định của VN_NEG_47/49. Thu nhận review, chữ ký và signed intervals trước khi đánh giá exposure. Đối soát receipt EOF đúng SHA với Gate.
2. Xác nhận nguồn có thẩm quyền và ánh xạ AVI/MP4 cho POS_07/08/17/18. Giữ nguyên các mốc vượt biên trong hồ sơ lịch sử. Reviewer hoàn thiện event bằng frame/PTS độc lập, sau đó cần reviewer thứ hai và receipt phân xử.
3. Xử lý trust root, chữ ký, physical split/checkpoint lineage và inference coverage theo quy trình Gate được duyệt. Chờ chủ dự án xem báo cáo trước khi bắt đầu Priority 3.

## 7. Lệnh, exit code và giới hạn

- `git ls-remote`, `git merge-base`, `git rev-list --left-right --count`, `git log`, `git show`, `git ls-tree` và `git status --short --branch` hoàn tất exit **0** trong lần đối chiếu.
- Script đọc Git blob, JSON/CSV, hash file và SQLite chạy qua `.\.venv\Scripts\python.exe -B -` trong bộ nhớ. SQLite dùng `mode=ro&immutable=1`, `query_only=1`, exit **0**, fingerprint giữ nguyên, không có sidecar, `total_changes=0`. Lượt parse manifest M0 ban đầu đọc sai cột kích thước. Lượt đọc đúng định dạng SHA-256 / bytes / path xác nhận 69/69.
- Log Recovery V1 ghi test trên `b20872ef840af780098cb5658d22fabf24fc4fc2`: exit **0**, **163 passed, 6 subtests passed**. Log sau fix `070ec028` ghi hai lượt exit **0**, **11 passed** và **2 passed**. Exit code của lần tạo Gate JSON chưa xác minh. [Test Recovery V1](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/GT_STUDIO_TEST_REPORT.md) · [Test sau fix](studio_post_fix_evidence_audit.md#L30)
- **NOT_RUN:** pytest, Gate rerun, decode mới, inference, training, tuning, Phase 3. Báo cáo tóm tắt kết quả. Các hồ sơ review và dữ liệu nguồn được giữ ở nơi lưu hiện có.
