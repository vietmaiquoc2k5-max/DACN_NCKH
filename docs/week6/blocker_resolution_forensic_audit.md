# FireWatch Week 6 — Kiểm toán blocker và chuẩn bị human review

**Nghiệm thu khoa học `BLOCKED`.** Kiểm tra trực tiếp 241/241 đường dẫn video khớp SHA-256, 217 nội dung duy nhất hoàn tất lượt kiểm tra FFmpeg, và ba lỗi decode lịch sử đều tái hiện. Gói M0 có 69/69 artifact khớp SHA và kích thước. Cả 60 JPEG khớp frame lấy theo index trong phép so OpenCV. Sai khác seek theo PTS vẫn tái hiện ở 14 ca HOLD. Cả 60 ca chờ review. VN_NEG_03 vẫn là Draft Revision 3. Gate ghi `phase_3_eligible=false`.

## A–B. Git và phạm vi thay đổi

- Nhánh `week6/technical-closure-20261208`, HEAD kiểm toán `6977743c2ffcc64c8297991f3d36452a32b4e0d4`. GitHub, local và tracking ref cùng SHA. Một worktree `D:\DACN_NCKH`, working tree sạch. GitHub main `469992308dae646d37ae2036fb9741ec5338d02e`, merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`, Week 6 ahead 71 / behind 20. Local main `2f768050` chậm hơn tracking ref 109 commit.
- HEAD tại lúc kiểm toán chỉ thêm [báo cáo M0 Human Review và GT](m0_human_review_gt_blocker_audit.md). Gói M0 và media được kiểm trực tiếp tại các path ignored trong workspace.

| Commit | Thay đổi liên quan |
| --- | --- |
| [`6ec06e407ed8a6043d003dbbdca6958080b5fce6`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/6ec06e407ed8a6043d003dbbdca6958080b5fce6) | Studio, `single_reviewer.py` và phục hồi dữ liệu. |
| [`e44d85e46a36de2374e3b872f5c54e8142ded856`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e44d85e46a36de2374e3b872f5c54e8142ded856) | Báo cáo rebuild M0, tooling và audit Gate. |
| [`ec6656eb4ef029188ae33c481a21aa94cbec41cd`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ec6656eb4ef029188ae33c481a21aa94cbec41cd) | Validator M0, test và receipt. |
| [`b20872ef840af780098cb5658d22fabf24fc4fc2`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/b20872ef840af780098cb5658d22fabf24fc4fc2) và [`ee5bcd3f275a07209e9f565219e55e4482a70cd0`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ee5bcd3f275a07209e9f565219e55e4482a70cd0) | V6 regression/parity/benchmark và Recovery V1 gồm inventory, provenance và Gate. |
| [`070ec028d3df117430b82b1e6bd6a73777a47378`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/070ec028d3df117430b82b1e6bd6a73777a47378) | Guard resume Draft và test UI. |
| [`6977743c2ffcc64c8297991f3d36452a32b4e0d4`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/6977743c2ffcc64c8297991f3d36452a32b4e0d4) | Báo cáo kiểm toán M0 Human Review và GT ở baseline của phiên này. |

## C. Dataset và Ground Truth

- **241 đường dẫn, 217 SHA duy nhất**, 24 nhóm hai bản giống byte. Có 113 nguồn dương, 104 nguồn âm theo nhóm inventory. Kiểm tra trực tiếp xác nhận 241/241 SHA. Hai file frozen `events.jsonl` và `events_v1.1_snapshot.jsonl` khớp `checksums_v1.1.sha256`, đều có 35 event, 24 pending và 11 cross-verified. Cả năm Positive Validation còn chờ xác nhận. [Inventory Recovery V1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv) · [Checksum frozen](../../data/ground_truth/checksums_v1.1.sha256)
- **FFmpeg/ffprobe 9.1 lượt CPU**, decode mỗi SHA một lần và áp kết quả cho bản byte-identical. 94 nguồn kết thúc sạch với số frame khớp metadata, 120 nguồn kết thúc sạch nhưng chưa có đối chiếu số frame độc lập theo tiêu chí lượt quét. Ba nguồn lỗi decode là VN_NEG_10, VN_NEG_48 và VN_POS_28, cùng báo Invalid NAL unit size và exit Windows `3199971767` với `-xerror`. FFprobe metadata exit 0 cho cả 217. Script tổng hợp hoàn tất exit 0 và giữ mã lỗi theo từng video. Lượt CUDA bổ sung dừng vì trùng phạm vi. Receipt V1 cùng SHA đã có stderr lỗi H.264 cho ba nguồn dù FFmpeg lượt lịch sử trả 0. [Receipt V1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv)
- **Cohort 12** gồm VN_NEG_03, 42–47 và 49–53. Cả 12 decode sạch, số frame khớp số packet có PTS, PTS liên tục và không có DTS lùi trong lượt kiểm packet. VN_NEG_03 có 1053 frame trong 35,1 s. VN_NEG_48 ngoài Cohort 12, là dòng thứ 13 của Gate, dừng ở 2533 frame trong lượt strict decode, verdict Gate FAIL_TRUNCATED_STREAM. Manifest local của cả 13 dòng còn PENDING_HUMAN_REVIEW, chưa có reviewer/full-view attestation. [Negative Gate rows](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L140)
- **Split và source lineage**. Split manifest VN không có video ID thuộc nhiều split. Có 83 cặp near-duplicate trong inventory, trong đó 34 nối các split khác nhau và chưa xác nhận quan hệ cảnh. Lịch sử ghi VN_POS_50/51 cùng SHA và cùng Train, lượt kiểm local thấy VN_POS_50 tại path khai báo. Hash mới trên các thư mục trong `data_dfire.yaml` ghi **2547 SHA trùng Train–Val**, **0 trùng Train–Test**, **0 trùng Val–Test** từ 17221 Train, 4700 Val và 2153 Test. Chưa gắn manifest loader train-time vào checkpoint lịch sử hoặc xác minh độc lập camera/cảnh. [Near-duplicate inventory](../../data/vn_pos_near_duplicate_candidates.csv) · [D-Fire YAML](../../data_dfire.yaml)

Lệnh kiểm full-stream dùng FFmpeg `-nostdin -v error -xerror -threads 2 -i <source> -map 0:v:0 -fps_mode passthrough -f null - -progress pipe:1`. FFprobe `-show_packets` đọc PTS/DTS cohort và các MP4 worksheet. Mọi đầu ra đi vào null hoặc được đọc trong bộ nhớ.

### Positive Validation

Cả tám source dưới đây decode sạch và khớp số frame metadata. SHA rút gọn thể hiện hai nguồn khác nhau. AVI khớp với source của Draft Studio, MP4 khớp với worksheet.

| Ca | AVI Studio, SHA / stream / FPS / frame | MP4 worksheet, SHA / stream / FPS / frame | Biên lịch sử và blocker |
| --- | --- | --- | --- |
| POS_07 FIRE | posVideo5.874.avi, `dd0461b4…` / 80,2802 s / 29,97 / 2406 | VN_POS_07.mp4, `60d119f2…` / 73,88 s / 25 / 1847 | 0,10–80,28 s, offset vượt MP4 6,40 s. |
| POS_08 FIRE và SMOKE | posVideo6.875.avi, `94bd37ea…` / 25,80 s / 10 / 258 | VN_POS_08.mp4, `ecdccc49…` / 10,706089 s / 29,98 / 321 | 0,40–25,80 s và 8,80–25,80 s. Offset vượt MP4 15,093911 s, PTS MP4 biến thiên. |
| POS_17 SMOKE | testpos06.822.avi, `fb28263a…` / 20,10 s / 10 / 201 | VN_POS_17.mp4, `12b05572…` / 1500,44 s / 25 / 37511 | 0,40–20,10 s, cần ánh xạ nguồn và biên độc lập. |
| POS_18 SMOKE | testpos07.823.avi, `f6d26e5c…` / 70,10 s / 10 / 701 | VN_POS_18.mp4, `beb07e78…` / 4425 s / 30 / 132750 | 11,20–70,10 s, cần ánh xạ nguồn và biên độc lập. |

SQLite ghi bốn Draft lần lượt r3, r3, r4, r7, tất cả chưa có event. Worksheet local có năm dòng PENDING_REVIEW và thiếu reviewer 2. Cần chủ dự án xác nhận nguồn có thẩm quyền cùng provenance bản cắt hoặc ánh xạ PTS. [Worksheet và SHA đầy đủ](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/6977743c2ffcc64c8297991f3d36452a32b4e0d4/reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv) · [Đối chiếu nguồn](pre_priority_3_validation_gate_recheck.md#L42)

## D. M0 và ERR_006

- Gói `runs/week6_m0_error_catalog_20261206_ebf22804` có **69/69 artifact khớp SHA và kích thước**, checksum manifest SHA `f12fb672ea8efa0173b09c074fc4ff5ef339c475d22cd0f0b604ac5400e57121`. Cả 17 MP4 nguồn khớp SHA. Catalog, mapping và review manifest khớp 60 ID, source, mốc/frame và split. Checkpoint M0 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` khớp run `run_20261111_233035_neg_full`. Strategy C có SHA riêng `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df`. `fn_candidate_audit.csv` ghi 0 FN từ năm event Validation pending.
- OpenCV 5.0.0 backend FFmpeg seek frame index cho **60/60** frame đúng chỉ số báo cáo, MAE JPEG tối đa **1,4191**. Có cảnh báo H.264 khi seek ngẫu nhiên. Với 14 ca HOLD, FFmpeg seek theo PTS và showinfo trả 14/14 tick đúng pin, exit 0, MAE JPEG **5,3657–16,3013**. Giữ HOLD, mọi ca vẫn pending human review. [Đối chiếu PTS lịch sử](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/pts_frame_mapping_audit.csv)
- **ERR_006.** VN_NEG_03, Val, source SHA `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94`. Frame và packet rank 414, PTS 13,8 s / tick 211968 / time base 1/15360. M0 dự đoán SMOKE confidence 0,4187. JPEG 293991 byte, SHA `2795ca33fd8827b3ad6cbcffc44c0001d7e1a082775bb3490adf12cd90f613ed`, MAE OpenCV 1,0202. Worksheet ghi cửa sổ 8,8–18,8 s. Quan sát xem toàn bộ và không thấy FIRE/SMOKE do người dùng cung cấp. Nguyên nhân cảnh báo chưa xác minh. [Worksheet](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99/reports/audits/week6/week6_closure_v5_20261211T082124Z/FAILURE_CATALOG_REVIEWER_A_V5.csv#L2)
- **SQLite ERR_006.** DB mặc định `D:\week4_private_human_review\ground_truth_studio.sqlite3` có VN_NEG_03 review `f84b1fa1-23f5-4ea3-a6b8-f5235544dd31`, slot annotator_01, DRAFT r3, VERIFIED_NEGATIVE, 0 events, 0 uncertain intervals, evidence FULL_VIDEO_REVIEW_VN_NEG_03. Ba SAVE_DRAFT khớp payload hash `8a849b46103638c1f045aaeaf5510a641d5df5c06cb2720b01ef12504d61afe0`. Không có SUBMIT_REVIEW cho ca, DB có 0 SUBMITTED, không có thư mục export mặc định. Đọc bằng mode=ro, immutable=1 và query_only=ON. SHA DB trước/sau `faf8397615c1461e791ecf93ce1f2e647ea77bae276e89fdea41ae40cf98dcf8`, không sidecar và total_changes=0. Instance Studio live chưa xác minh dùng DB này. [Báo cáo r3 trước đó](vn_neg_03_revision_3_integrity_audit.md)

### Ma trận 60 ca

Giá trị chung của cả 60 dòng: source SHA khớp, PTS trong biên metadata, checkpoint M0 khớp, JPEG SHA khớp, trạng thái PENDING_REVIEW. Cột cuối chỉ cờ HOLD hoặc bước review ngữ cảnh. Test giữ audit-only.

| ID | Video | PTS (s) | Split | Dự đoán | Confidence | Bước còn lại |
| --- | --- | ---: | --- | --- | ---: | --- |
| ERR_001 | VN_NEG_04 | 1421.800000000 | test | FIRE | 0.6670 | Review ngữ cảnh |
| ERR_002 | VN_NEG_01 | 3468.000000000 | train | SMOKE | 0.3684 | Review ngữ cảnh |
| ERR_003 | VN_NEG_04 | 1526.600000000 | test | FIRE | 0.5273 | Review ngữ cảnh |
| ERR_004 | VN_NEG_01 | 3763.200000000 | train | SMOKE | 0.5264 | Review ngữ cảnh |
| ERR_005 | VN_NEG_04 | 4289.200000000 | test | FIRE | 0.6426 | Review ngữ cảnh |
| ERR_006 | VN_NEG_03 | 13.800000000 | val | SMOKE | 0.4187 | Review ngữ cảnh |
| ERR_007 | VN_NEG_04 | 4296.600000000 | test | FIRE | 0.6113 | Review ngữ cảnh |
| ERR_008 | VN_NEG_04 | 1050.000000000 | test | SMOKE | 0.6895 | Review ngữ cảnh |
| ERR_009 | VN_NEG_13 | 79.800000000 | train | FIRE | 0.3979 | Review ngữ cảnh |
| ERR_010 | VN_NEG_04 | 3796.600000000 | test | SMOKE | 0.5879 | Review ngữ cảnh |
| ERR_011 | VN_NEG_15 | 21.000000000 | train | FIRE | 0.6060 | Review ngữ cảnh |
| ERR_012 | VN_NEG_04 | 3801.800000000 | test | SMOKE | 0.6602 | Review ngữ cảnh |
| ERR_013 | VN_NEG_15 | 32.200000000 | train | FIRE | 0.3604 | Review ngữ cảnh |
| ERR_014 | VN_NEG_04 | 3808.800000000 | test | SMOKE | 0.3840 | Review ngữ cảnh |
| ERR_015 | VN_NEG_18 | 81.800000000 | train | FIRE | 0.5649 | Review ngữ cảnh |
| ERR_016 | VN_NEG_04 | 3814.000000000 | test | SMOKE | 0.7017 | Review ngữ cảnh |
| ERR_017 | VN_NEG_21 | 73.200000000 | train | FIRE | 0.5010 | Review ngữ cảnh |
| ERR_018 | VN_NEG_04 | 3825.600000000 | test | SMOKE | 0.7939 | Review ngữ cảnh |
| ERR_019 | VN_NEG_21 | 523.400000000 | train | FIRE | 0.4785 | Review ngữ cảnh |
| ERR_020 | VN_NEG_04 | 3831.400000000 | test | SMOKE | 0.5518 | Review ngữ cảnh |
| ERR_021 | VN_NEG_25 | 105.400000000 | train | FIRE | 0.7798 | Review ngữ cảnh |
| ERR_022 | VN_NEG_04 | 3836.600000000 | test | SMOKE | 0.4534 | Review ngữ cảnh |
| ERR_023 | VN_NEG_25 | 195.800000000 | train | FIRE | 0.4216 | Review ngữ cảnh |
| ERR_024 | VN_NEG_04 | 3870.600000000 | test | SMOKE | 0.5117 | Review ngữ cảnh |
| ERR_025 | VN_NEG_29 | 201.600000000 | train | FIRE | 0.6602 | Review ngữ cảnh |
| ERR_026 | VN_NEG_04 | 3879.200000000 | test | SMOKE | 0.7051 | Review ngữ cảnh |
| ERR_027 | VN_NEG_30 | 32.032000000 | train | FIRE | 0.7026 | HOLD |
| ERR_028 | VN_NEG_04 | 3898.000000000 | test | SMOKE | 0.6533 | Review ngữ cảnh |
| ERR_029 | VN_NEG_31 | 323.523200000 | train | FIRE | 0.5410 | HOLD |
| ERR_030 | VN_NEG_04 | 3906.800000000 | test | SMOKE | 0.6489 | Review ngữ cảnh |
| ERR_031 | VN_NEG_31 | 345.345000000 | train | FIRE | 0.5698 | HOLD |
| ERR_032 | VN_NEG_04 | 4251.400000000 | test | SMOKE | 0.8257 | Review ngữ cảnh |
| ERR_033 | VN_NEG_31 | 350.750400000 | train | FIRE | 0.5908 | HOLD |
| ERR_034 | VN_NEG_04 | 4293.400000000 | test | SMOKE | 0.7866 | Review ngữ cảnh |
| ERR_035 | VN_NEG_31 | 363.763400000 | train | FIRE | 0.5059 | Review ngữ cảnh |
| ERR_036 | VN_NEG_04 | 4350.200000000 | test | SMOKE | 0.4736 | Review ngữ cảnh |
| ERR_037 | VN_NEG_31 | 421.020600000 | train | FIRE | 0.7041 | HOLD |
| ERR_038 | VN_NEG_06 | 5.200000000 | train | SMOKE | 0.4883 | Review ngữ cảnh |
| ERR_039 | VN_NEG_31 | 435.435000000 | train | FIRE | 0.6113 | HOLD |
| ERR_040 | VN_NEG_06 | 10.400000000 | train | SMOKE | 0.6592 | Review ngữ cảnh |
| ERR_041 | VN_NEG_31 | 561.961400000 | train | FIRE | 0.5981 | HOLD |
| ERR_042 | VN_NEG_06 | 67.600000000 | train | SMOKE | 0.7471 | Review ngữ cảnh |
| ERR_043 | VN_NEG_31 | 567.567000000 | train | FIRE | 0.6152 | Review ngữ cảnh |
| ERR_044 | VN_NEG_07 | 42.000000000 | train | SMOKE | 0.7969 | Review ngữ cảnh |
| ERR_045 | VN_NEG_31 | 582.582000000 | train | FIRE | 0.6040 | Review ngữ cảnh |
| ERR_046 | VN_NEG_08 | 93.600000000 | train | SMOKE | 0.6860 | Review ngữ cảnh |
| ERR_047 | VN_NEG_31 | 587.587000000 | train | FIRE | 0.6396 | Review ngữ cảnh |
| ERR_048 | VN_NEG_08 | 112.600000000 | train | SMOKE | 0.5342 | HOLD |
| ERR_049 | VN_NEG_31 | 592.592000000 | train | FIRE | 0.6621 | HOLD |
| ERR_050 | VN_NEG_08 | 177.000000000 | train | SMOKE | 0.7778 | Review ngữ cảnh |
| ERR_051 | VN_NEG_31 | 599.599000000 | train | FIRE | 0.6670 | HOLD |
| ERR_052 | VN_NEG_09 | 45.200000000 | train | SMOKE | 0.6548 | Review ngữ cảnh |
| ERR_053 | VN_NEG_31 | 608.007400000 | train | FIRE | 0.5098 | Review ngữ cảnh |
| ERR_054 | VN_NEG_11 | 48.200000000 | train | SMOKE | 0.7559 | HOLD |
| ERR_055 | VN_NEG_31 | 616.215600000 | train | FIRE | 0.4961 | HOLD |
| ERR_056 | VN_NEG_11 | 107.000000000 | train | SMOKE | 0.4514 | HOLD |
| ERR_057 | VN_NEG_31 | 629.028400000 | train | FIRE | 0.5698 | HOLD |
| ERR_058 | VN_NEG_11 | 272.400000000 | train | SMOKE | 0.7568 | Review ngữ cảnh |
| ERR_059 | VN_NEG_31 | 636.035400000 | train | FIRE | 0.6094 | Review ngữ cảnh |
| ERR_060 | VN_NEG_12 | 20.200000000 | train | SMOKE | 0.7744 | Review ngữ cảnh |

## E. Studio và SOP/validator

| Hạng mục | Kết quả và ảnh hưởng |
| --- | --- |
| Semantic và interval | Studio Negative Review có VERIFIED_NEGATIVE, CONTAINS_FIRE, CONTAINS_SMOKE, UNCERTAIN. FIRE/SMOKE thuộc events; UNCERTAIN thuộc uncertain_intervals. VERIFIED_NEGATIVE yêu cầu hai danh sách rỗng. Alert M0 dùng mã FP khi reviewer xác nhận một dự đoán là báo giả. [UI](../../ground_truth_studio/app.py#L233) · [Service](../../ground_truth_studio/annotation_service.py#L28) |
| Một reviewer | Submit yêu cầu owner, evidence reference, xác nhận xem toàn bộ, guard frozen GT và kiểm source SHA. SQLite dùng CAS revision và khóa SUBMITTED. Export chỉ lấy Submit của cùng annotator, trạng thái SINGLE_HUMAN_REVIEWED_PROVISIONAL, cross_verified=false, far_eligible=false. [Repository](../../ground_truth_studio/review_repository.py#L228) · [Exporter](../../ground_truth_studio/single_reviewer.py#L48) |
| Decision và cause — Cao, FAIL | SOP local dòng 16–20 dùng CONFIRMED_FP, TRUE_HAZARD_FIRE, TRUE_HAZARD_SMOKE, INCONCLUSIVE. Validator dòng 28 nhận FP, FN, TP, AMBIGUOUS. SOP taxonomy dòng 31–43 có CLOUD_OR_FOG và DUST_OR_HAZE, validator dùng FOG_STEAM_DUST. [Enum](../../scripts/week6/validate_failure_catalog.py#L28) |
| Reviewer và adjudication — Cao, FAIL một nhánh | M0 VERIFIED cần hai ID khác nhau, timestamp có timezone và attestation. SOP yêu cầu phân xử khi khác decision hoặc cause. Validator chỉ kiểm khi d1 khác d2, nên có thể lấy cause reviewer 1 khi hai reviewer bất đồng cause. [Validator](../../scripts/week6/validate_failure_catalog.py#L243) · [Nhánh phân xử](../../scripts/week6/validate_failure_catalog.py#L271) |

Diff đề xuất, chưa áp dụng. Phiên bản schema mới cần kiểm `adjudicated_cause`, duy trì dữ liệu lịch sử và chỉ chuẩn hóa alias chắc nghĩa như CONFIRMED_FP → FP.

```diff
  final_decision = d1
- if d1 != d2:
+ final_cause = c1
+ if d1 != d2 or c1 != c2:
      # Validate independent adjudicator, timestamp and decision.
+     # Resolve final_cause when reviewer causes differ.
- taxonomy_counts[c1] += 1
+ taxonomy_counts[final_cause] += 1
```

## F. Gate và coverage

Snapshot Recovery V1 ngày 12/12/2026 10:26:37 +07:00 là Gate mới nhất tìm được. **0/5 positive agreed, 0/13 negative verified, 0/18000 s exposure eligible, phase_3_eligible=false**. Receipt mặc định local cũ hơn và cùng BLOCKED. Cohort 12 có khoảng 5046,887 s stream kỹ thuật, nếu đủ điều kiện toàn bộ vẫn thiếu khoảng 3,60 giờ. Hai ledger lịch sử có 79 video và 128291 frame sample. Ledger cuối thiếu timestamp từng frame, Gate thiếu receipt common coverage baseline/temporal gắn đúng run, chữ ký, interval, physical split và checkpoint lineage. OP PROVISIONAL / UNLOCKED, FAR chưa xác định. Phase 3 và MT3 khoa học BLOCKED. [Gate Recovery V1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) · [Protocol](../../configs/experiments/week6_protocol.yaml) · [Trust policy](../../reports/audits/week6/TRUST_POLICY_V1_DESIGN.md)

## G–H. MT1–MT5 và regression

| Mục tiêu | Kết luận và bằng chứng |
| --- | --- |
| MT1 | PARTIAL kỹ thuật, nghiệm thu BLOCKED. 113 nguồn dương SHA duy nhất theo inventory. Còn thiếu quyền/source authority và GT độc lập cho mẫu dương, đủ 1000 frame VN có lineage, ≥10% kiểm chéo và 5 giờ âm hợp lệ. |
| MT2 | PARTIAL. YOLOv8n 3 seeds Test mAP50 0,76670 ± 0,00051, YOLO11n 2 seeds 0,76856 ± 0,00038. Chưa đủ bốn detector, seeds và train-time lineage. D-Fire vật lý có 2547 SHA Train–Val trùng nhau. [Receipt MT2](../../deliverables/week6/mt2_standardized_eval_20261208.json) |
| MT3 | BLOCKED / NOT_RUN. Chưa đủ GT/event recall, exposure/FAR, paired coverage và OP khóa trên Val để nghiệm thu giảm FAR ≥50%, giảm recall ≤5 điểm phần trăm và delay ≤10 s. |
| MT4 | FAIL pilot seed 42. A −0,12 / −4,02 pp, B −0,54 / −2,60 pp, C +1,58 / −3,05 pp, theo VN Val / D-Fire Val. Chưa đạt +5/−2. Seeds còn lại và independent Test chưa có bằng chứng. [V6 MT4](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/MT4_READINESS_V6.md) |
| MT5 | PARTIAL kỹ thuật, nghiệm thu BLOCKED. Bốn RTSP loopback V6 cho 5,60–5,67 FPS/luồng GPU, dưới 15. OpenVINO CPU trung bình 5,091, lượt thấp nhất 4,833. Soak lịch sử 7200,38 s exit 0 thuộc SHA/diff khác. Thiếu bốn camera thật, Docker và chứng cứ Telegram/email/GPS, ảnh cảnh báo được nhận trong ≤5 s trên cùng run. [RTSP V6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/RTSP_READINESS_V6.md) · [CPU V6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/CPU_OPTIMIZATION_V6.md) · [Soak lịch sử](../../deliverables/week8/validation/recovered/mt5/soak_7200.json) |

- **TESTED lịch sử:** Recovery V1 trên b20872ef ghi 163 passed + 6 subtests exit 0. Hậu fix 070ec028 ghi 11 passed và 2 passed, cả hai exit 0. [Studio V1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/GT_STUDIO_TEST_REPORT.md) · [Test hậu fix](studio_post_fix_evidence_audit.md)
- V6 Step 9 ghi 132 passed exit 0. Gate standalone 200 passed, 11 failed exit 1, khớp JUnit local 211 tests/11 failures. Broad Windows 1068 passed, 11 failed, 7 skipped, 4 deselected, exit 1. Lỗi gồm 5 ca WinError 1314 và 6 ca WinError 5/32. V5 sandbox có 20 setup error OpenSSH; lượt unrestricted hết setup error và còn 11 lỗi Gate. Git/MSYS2 signal-pipe có ca skip. POSIX standalone chưa có đủ bằng chứng. [Regression V6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/POSIX_REGRESSION_V6.md)
- ORT/OpenVINO CPU parity 48/48 frame và 42/42 detection. CUDA EP V6 có evidence provider thực thi; khi tắt TF32 đối chiếu PyTorch CPU đạt 48/48, so PyTorch GPU vẫn còn chênh tensor. TensorRT/OpenVINO GPU chưa có evidence parity tương đương. [CUDA EP V6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/ort_cuda_parity.json)

## I–J. Việc cần người phụ trách thực hiện và verdict

1. **P0** Chốt AVI/MP4 và bản đồ PTS cho POS_07/08/17/18. Ưu tiên POS_07 FIRE và hai event POS_08 vượt biên. Giao hai reviewer độc lập quan sát trên nguồn đúng SHA.
2. **P0** Ghi nhận VN_NEG_03 theo luồng provisional nếu mục tiêu là một người. Với nghiệm thu ERR_006 chính thức, reviewer thứ hai xác nhận ca ở 8,8–18,8 s, tách quyết định âm tính cả video khỏi classification FP của alert, và chỉ ghi nguyên nhân nếu có căn cứ.
3. **P0** Xác minh 34 cặp near-duplicate nghi xuyên split, chốt ảnh D-Fire và checkpoint lineage, thu signed eligible intervals và coverage thực dùng của hai pipeline. Giữ Test audit-only.
4. **P1/P2 sau khi được cấp quyền** Đồng bộ SOP/validator và chạy regression fixture cô lập, gồm POSIX Gate. Đo triển khai vật lý, latency và soak theo cùng run. Chỉ chạy MT4/MT3 sau khi phạm vi được duyệt và các điều kiện tương ứng được đáp ứng.

**Tuần 6: BLOCKED.** Đã xác minh về kỹ thuật các byte nguồn và M0, lượt decode đầy đủ, checkpoint và Draft SQLite mặc định. Nội dung video do người dùng báo cáo, source authority, adjudication, lineage lúc train và exposure khoa học còn chờ xác minh. Phiên audit không chạy pytest, Gate, training, inference, tuning hoặc Phase 3. Working tree sạch và SQLite cùng SHA trước/sau. Phiên đồng bộ sau audit lưu riêng báo cáo theo yêu cầu của chủ dự án.
