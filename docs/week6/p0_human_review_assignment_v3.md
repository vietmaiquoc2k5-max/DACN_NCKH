# FireWatch Tuần 6 — Gói giao việc Human Review P0 V3

Snapshot kiểm toán `8fc5829e6318531482175616f3cc488654838bdb` trên `week6/technical-closure-20261208`. Parent `9a271eb177e58577a73e88694f8c99626f324aea`, main `469992308dae646d37ae2036fb9741ec5338d02e`, merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`, ahead 77 và behind 20 tại snapshot này.

**Gate `BLOCKED`, `phase_3_eligible=false`.** Recovery V1 ghi 0/5 positive events, 0/13 negative videos và 0/18.000 giây exposure hợp lệ. FAR `UNDEFINED`. Gói này giao 18 mục cho điều phối viên. Các SHA nguồn dưới đây là bằng chứng đối chiếu để chốt nguồn trước khi giao A/B. [Gate receipt](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## Positive · 5 event trên 4 video

AVI nằm trong `FireSmokeLabeler/videos/`. MP4 nằm trong `datasets/negative_videos/`. Metadata đọc theo thứ tự duration stream / FPS / frame count. Recovery V1 liên kết annotation lịch sử với AVI; coordinator worksheet pin các MP4 dưới đây. Cả bốn cặp còn thiếu phê duyệt source authority và quyền sử dụng. [Đối chiếu timeline](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/POSITIVE_TIMELINE_INVESTIGATION.md) · [Coordinator worksheet](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv)

| Video | AVI · metadata · SHA-256 | MP4 · metadata · SHA-256 |
| --- | --- | --- |
| POS_07 | `posVideo5.874.avi` · 80,2802 s / 29,97 / 2406 · `dd0461b4fc585efa27c7dd632b642a93cfbddced1acb25a6c3462618aa188454` | `VN_POS_07.mp4` · 73,88 s / 25 / 1847 · `60d119f204a1da65f641e46d5774c5452711e0d1d0f5977fe41622a6ff5339e7` |
| POS_08 | `posVideo6.875.avi` · 25,80 s / 10 / 258 · `94bd37ea4a952fab0d76028c199607d0f42c2b58df312ab53bea5954599e7912` | `VN_POS_08.mp4` · 10,706089 s / 29,9829 / 321 · `ecdccc494555a09ae60bedfd4fe67100be90446316fe083a914ac4ff4a654870` |
| POS_17 | `testpos06.822.avi` · 20,10 s / 10 / 201 · `fb28263a6215465aaa617ddc52e4f08d498f37dcbc7a80687282f0722fa4975b` | `VN_POS_17.mp4` · 1.500,44 s / 25 / 37511 · `12b0557237d1f68acf667f8574011b4ff542d3241305fd4efab8d06bf541408e` |
| POS_18 | `testpos07.823.avi` · 70,10 s / 10 / 701 · `f6d26e5c3a9552819590ece4e9acd1c7d160e6ab66ec3985d8999390b7d41c4f` | `VN_POS_18.mp4` · 4.425,00 s / 30 / 132750 · `beb07e78c7e95e21530f6b64018ef6538935b4d1b9709ed0bb108e558eea303f` |

Gate ghi cả năm event `PENDING_REVIEW`. Reviewer A/B của mỗi dòng là `UNASSIGNED / UNASSIGNED`. Chữ ký, adjudication và biên event trên nguồn chính thức vẫn `NOT_VERIFIED`.

| Event · GT ID | Khoảng GT gốc | Việc điều phối viên cần chốt |
| --- | --- | --- |
| `VAL_POS_07_FIRE` · `GT_EV_11` | 0,10–80,28 s | AVI có thẩm quyền và quyền sử dụng không? Nếu chọn MP4, bằng chứng nào giải thích và ánh xạ offset vượt duration MP4 6,40 s? |
| `VAL_POS_08_FIRE` · `GT_EV_12` | 0,40–25,80 s | Chốt SHA và hai biên FIRE theo native PTS. Offset lịch sử vượt duration MP4 khoảng 15,094 s. |
| `VAL_POS_08_SMOKE` · `GT_EV_13` | 8,80–25,80 s | Trên SHA đã duyệt, xác nhận hai biên SMOKE trong event riêng. |
| `VAL_POS_17_SMOKE` · `GT_EV_27` | 0,40–20,10 s | Chọn nguồn có thẩm quyền. Nếu dùng MP4, cần bằng chứng nối khoảng AVI với khoảng MP4 tương ứng. |
| `VAL_POS_18_SMOKE` · `GT_EV_28` | 11,20–70,10 s | Chọn nguồn có thẩm quyền và xác nhận hai biên. Nếu dùng MP4, cần chứng cứ ánh xạ trước khi dùng timestamp lịch sử. |

Receipt PTS POS_07 và POS_08 tại `639eb06a7e251ec6e1be937b66222d2b7e055e9a` pin SHA của MP4. PTS cuối kỹ thuật lần lượt là `945152` ở `1/12800` và `960550` ở `1/90000`. Biên event đã review trên nguồn chính thức vẫn cần receipt riêng. [Native PTS receipts](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/639eb06a7e251ec6e1be937b66222d2b7e055e9a/reports/audits/week6/human_review_evidence_20261210_152610/receipts)

## Negative · 13 video

Nguồn pin có đường dẫn `datasets/negative_videos/<ID>.mp4`. Cả 13 SHA khớp giữa technical ledger và Gate. Recovery V1 ghi `UNKNOWN_SOURCE` và privacy `PENDING_HUMAN_CHECK` cho từng ID. Quyền sử dụng, classification âm tính và paired PTS coverage chưa xác minh. Gate ghi `PENDING_HUMAN_REVIEW` và **0 giây đủ điều kiện cho từng dòng**. Reviewer A/B đều `UNASSIGNED / UNASSIGNED`, chữ ký và adjudication `NOT_VERIFIED`. [Technical ledger](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv) · [Source provenance](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv) · [Coordinator worksheet](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv)

| Video | SHA-256 | Stream / container, giây · FPS · frames | Decode · việc giao |
| --- | --- | --- | --- |
| VN_NEG_03 | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | 35,10 / 35,10 · 30 · 1053 | `NORMAL_EOF`. Review A/B toàn nguồn sau khi duyệt. |
| VN_NEG_42 | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` | 321,52 / 321,636372 · 25 · 8038 | `NORMAL_EOF`. Review A/B toàn nguồn sau khi duyệt. |
| VN_NEG_43 | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | 48,70 / 48,795238 · 30 · 1461 | `NORMAL_EOF`. Review A/B toàn nguồn sau khi duyệt. |
| VN_NEG_44 | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | 322,00 / 322,100771 · 25 · 8050 | `NORMAL_EOF`, coordinator `HOLD`. Xác minh nghi vấn sai nguồn, scene và SHA. |
| VN_NEG_45 | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | 187,80 / 187,912653 · 25 · 4695 | `NORMAL_EOF`, coordinator `HOLD`. Đối chiếu ghi chú lịch sử 04:10–06:20 vượt duration. |
| VN_NEG_46 | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` | 432,36 / 432,465215 · 25 · 10809 | `NORMAL_EOF`. Review A/B toàn nguồn sau khi duyệt. |
| VN_NEG_47 | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | 3.286,766667 / 3.286,980454 · 30 · 98603 | `NORMAL_EOF`. Review A/B và ghi đoạn chưa chắc chắn. |
| VN_NEG_48 | `d1d098b094d507acf1247a25af855d8ee2cd518cb27363f282b774de31354942` | 86,566667 / 281,505624 · 30 · 2533 strict | `DECODE_ERROR`. Gate `FAIL_TRUNCATED_STREAM`. Chờ disposition. |
| VN_NEG_49 | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` | 52,96 / 53,051156 · 25 · 1324 | `NORMAL_EOF`. Review A/B và ghi đoạn chưa chắc chắn. |
| VN_NEG_50 | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` | 132,20 / 132,300862 · 25 · 3305 | `NORMAL_EOF`. Review A/B toàn nguồn sau khi duyệt. |
| VN_NEG_51 | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | 67,48 / 67,586848 · 25 · 1687 | `NORMAL_EOF`. Review A/B toàn nguồn sau khi duyệt. |
| VN_NEG_52 | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | 84,92 / 85,048254 · 25 · 2123 | `NORMAL_EOF`. Review A/B toàn nguồn sau khi duyệt. |
| VN_NEG_53 | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` | 75,08 / 75,202993 · 25 · 1877 | `NORMAL_EOF`. Review A/B toàn nguồn sau khi duyệt. |

### Quyết định cần custodian thực hiện cho VN_NEG_48

Strict FFmpeg trả exit `3199971767` và 2533 frame. Nonfatal trả exit `0` và 2534 frame, stderr có lỗi NAL. Ledger có trường `last_frame_pts_sec=84.466667`. PTS cuối của strict run chưa được xác minh từ trường đó. Nguyên nhân gốc chưa xác định. [Ledger và logs tại `0651856e…`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/0651856ef013695612ed80ccbbae53be8c14f00f/reports/audits/week6_final_closure_20261208)

Custodian ghi nguồn gốc và lịch sử bàn giao, xác nhận có bản nguyên vẹn khác hay không, ghi SHA đầy đủ và quyền dùng nếu có, rồi trình quyết định có bằng chứng cho người được giao quyền phê duyệt. Receipt disposition cần SHA, quyết định, lý do, người ký và timestamp UTC. Exposure hiện tại bằng 0.

## Quy trình bàn giao A/B

1. Điều phối viên giao đúng video/event ID, nguồn và SHA-256 đã duyệt, quyền truy cập, metadata/timebase và biểu mẫu receipt riêng. Giữ ghi chú điều tra nội bộ cho đến khi khóa hai lượt độc lập.
2. Hai principal xem độc lập và khóa kết quả riêng. Mỗi receipt có video/event ID, source SHA, reviewer ID, timestamp UTC, attestation full-view và độc lập, class hoặc quyết định, onset/offset hay interval loại trừ, frame/native PTS, evidence reference, payload hash và chữ ký đúng signer policy.
3. Điều phối viên đối chiếu SHA, quyền ký và tính độc lập. Nếu bất đồng về nguồn, class, biên hoặc interval, adjudicator lưu quyết định cùng ID của hai receipt gốc. Các receipt hợp lệ đã có được dùng lại sau đối chiếu.
4. Gói P0 local được báo cáo có 54 dòng worksheet, 17 Draft và 16 bản lưu khớp audit. Payload và worksheet gốc `NOT_IN_GIT`, nên các số liệu này là `REPORTED_NOT_VERIFIED` trong phạm vi commit-only. [Handoff](p0_human_review_handoff.md)

## Exposure và Gate

| Mức | Số giây | Trạng thái |
| --- | ---: | --- |
| Inventory stream của cohort | 5.133,453 | Duration vật lý |
| Technical candidate | 5.046,887 | Chờ quyền nguồn, privacy, review và coverage |
| Admissible exposure | **0** | FAR `UNDEFINED` |
| Thiếu thực tế | **18.000** | Gate `BLOCKED` |
| Thiếu nếu toàn bộ candidate đạt | **12.953,113** | Kịch bản lập kế hoạch |

Đề xuất nguồn Validation bổ sung theo protocol. Trước khi cộng exposure, xác minh SHA, quyền và privacy, split, scene, duplicate/overlap, native PTS và coverage chung của baseline/temporal. Tính hợp các interval đã ký để tránh cộng trùng. [Exposure summary](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/NEGATIVE_EXPOSURE_SUMMARY.json)

Recovery V1 được ghi từ source `b20872ef840af780098cb5658d22fabf24fc4fc2` và lưu ở `ee5bcd3f275a07209e9f565219e55e4482a70cd0`. Gate receipt SHA-256 `8d65ed34b24e315ca0bd7665b76c683b5afb3c6f9d9d69febd2571dcf2ecb2de`. GT và split blobs giữ nguyên đến snapshot. Ba input dưới `runs/audits/week6/` có hash trong receipt, còn payload gốc `NOT_IN_GIT` tại các path đã kiểm tra.

| Input | SHA-256 ghi trong receipt |
| --- | --- |
| `validation_gt_review_worksheet.csv` | `470e6110d784e90bf7a9eb537e9fa9709bf52eb8a673d5ebbf0d27759f8b8c2c` |
| `validation_negative_review_manifest.csv` | `1a060fdc6beabfc86ebd36520d9c384ebb92b75a867f82ff0f1a7a6c41773979` |
| `far_exposure_reconciliation.json` | `34c4116f5960b8797d308e238a030a7318b38d2e1aa4e03dc6a2232d48db83a1` |

Để xét lại Gate, cần input lineage, split/checkpoint lineage, review đã ký, trust root và signer policy được duyệt, cùng trusted permit hợp lệ. Guard hiện trả `PHASE3_TRUSTED_PERMIT_REQUIRED`. [Gate guard](../../scripts/run_week6_ablation.py#L47) · [Trust requirements](../../reports/audits/week6/TRUST_POLICY_V1_REQUIREMENTS.csv)

## Builder · static audit

| Gap | Nguyên nhân | Sửa và tiêu chí kiểm thử dự kiến |
| --- | --- | --- |
| F1 · SHA | Builder chỉ so khi Draft có giá trị SHA. Thiếu, `null` hoặc rỗng có thể lọt. | Bắt buộc SHA hợp lệ khớp media pin. Test thiếu, rỗng, sai định dạng, sai hash và đúng hash. |
| F2 · Draft/head | Hai snapshot có thể cùng thiếu ID; builder chọn bản đầu theo slot. | Kiểm 17 video ID và đúng authoritative head. Test thiếu ID ở cả hai snapshot, nhiều session một slot và hai event POS_08 dùng chung video. |
| F3 · Publish | Tạo thư mục đích trước khi kiểm xong DB, receipts và checksum. | Preflight, staging và publish nguyên tử sau khi xác minh. Test lỗi giữa run, source thay đổi và output đã tồn tại. |

Các test là đề xuất. [Builder](../../scripts/week6/build_human_review_package.py#L361) · [Collector](../../scripts/week6/collect_local_closure_evidence.py#L169)

## Thứ tự hoàn thành

1. Chủ dự án và custodian chốt nguồn, quyền, privacy, disposition của VN_NEG_48 và hai mục HOLD VN_NEG_44/45.
2. Điều phối viên giao A/B, thu receipt đã ký và phân xử bất đồng.
3. Nhóm nghiên cứu phê duyệt nguồn bổ sung, exposure và trust policy. Kỹ thuật kiểm đầu vào và coverage trước khi trình Gate mới.
4. Kỹ thuật xử lý F1–F3 khi được cấp quyền. Agent trong chế độ chỉ đọc có thể đối chiếu Git hashes, chứng cứ PTS, provenance và CI.

MT1 `BLOCKED`; MT2 `PARTIAL`; MT3 `BLOCKED / NOT_RUN`; MT4 pilot `PROVISIONAL`; MT5 physical acceptance `NOT_VERIFIED`. Tuần 6 chưa đủ điều kiện đóng. [Inventory MT1–MT5](final_evidence_inventory.md)
