# VN_NEG_49 — kiểm toán human review, Ground Truth và Validation Gate

**Kết luận `BLOCKED`.** Artifact đã commit xác nhận FFmpeg và ffprobe giải mã đủ 1.324 frame trên nguồn pin. Gate vẫn dùng probe chưa xác minh EOF. Chưa thấy bằng chứng Git về lượt review của người dùng, lượt độc lập thứ hai hoặc chữ ký. Video đóng góp **0 giây** vào negative exposure đủ điều kiện FAR. Gate ghi `phase_3_eligible=false`.

## I. Phạm vi và Git provenance

Kiểm toán ngày 13/12/2026 (+07:00) trên `week6/technical-closure-20261208` tại `d612873e92cbe02430045cc76a31e189f190e33f`, parent `fca996d895b20d3ee07c1b77b73e8f66ec54e8ea`. Working tree sạch trước và sau khi thu thập bằng chứng. Kiểm toán chỉ đọc commit và artifact. Báo cáo này được công bố bằng một commit tài liệu sau đó.

| Commit | Parent | Thời điểm (+07:00) | Bằng chứng liên quan |
|---|---|---|---|
| [`256065e7`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/256065e7e54c35c335e6953d0bc373829ac94997) | `fd06eaf4` | 11/11 21:23:52 | `data/video_dataset_list.csv`, split manifest và frame/nhãn frame `val`. |
| [`fe6e2299`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/fe6e22998adb1269ec4b0be081fa1815ea94714a) | `6ec06e40` | 13/11 19:04:11 | Receipt Week 4, log FFmpeg, ffprobe và timeline cho `VN_NEG_49`. |
| [`49e62b2e`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/49e62b2e95f5e3740f44ca107b655aa66d8413f2) | `e26ae167` | 26/11 13:28:03 | Video Git lịch sử `VN_NEG_49.mp4.webm`, SHA khác nguồn pin. |
| [`0275afeb`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/0275afeb5456428fe88ea9ca71021404f7ad8a67) | `e26ae167` | 29/11 13:27:25 | Báo cáo kỹ thuật, preview và `cohort12_ffmpeg_decode_audit.csv`. |
| [`e44d85e4`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e44d85e46a36de2374e3b872f5c54e8142ded856) | `3f9ee7d8` | 07/12 21:34:07 | Worksheet điều phối `negative_videos_coordinator.csv`. |
| [`a127fd78`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/a127fd78d11a8ebecdbe93ede7f39e926a0c77a9) | `ae30901a` | 10/12 15:55:53 | Bảng decode forensic Week 6 và receipt JSON theo SHA nguồn. |
| [`ee5bcd3f`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ee5bcd3f275a07209e9f565219e55e4482a70cd0) | `b20872ef` | 12/12 10:32:21 | Recovery V1 gồm inventory, provenance, review queue, technical integrity và Gate result. |
| [`d612873e`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/d612873e92cbe02430045cc76a31e189f190e33f) | `fca996d8` | 13/12 17:22:32 | Báo cáo kiểm kê Git có đối chiếu SHA của `VN_NEG_49`. |

## II. Bằng chứng theo hạng mục

| Hạng mục | Bằng chứng | Trạng thái |
|---|---|---|
| Nguồn pin | `datasets/negative_videos/VN_NEG_49.mp4`, 18.447.363 byte, SHA-256 `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74`. Manifest, receipt và Gate khớp SHA. Provenance ghi `UNKNOWN_SOURCE`. | SHA pin xác minh từ commit. Nguồn upstream và SHA bản người dùng đã xem chưa xác minh. |
| Human review | Queue ghi `PENDING_HUMAN_REVIEW`. Worksheet để trống reviewer, timestamp và ghi `attest_full_video_viewed=FALSE`. | Chưa tìm thấy Draft, submission hoặc chữ ký của lượt này trong Git. SQLite ngoài phạm vi. |
| Reviewer 2 | Chưa thấy submission độc lập thứ hai hoặc adjudication. | Cần review độc lập. |
| Evidence reference | Chuỗi đề xuất `FULL_VIDEO_REVIEW_VN_NEG_49` đáp ứng kiểm tra khác rỗng của Studio. Tìm kiếm chính xác tại HEAD và trong lịch sử Markdown, JSON, CSV, JSONL chưa thấy bản lưu. | Hợp lệ với kiểm tra chuỗi. Chưa xác minh đã lưu. |
| Semantic | Người dùng đề xuất `UNCERTAIN`. Gate đang ghi `PENDING_HUMAN_REVIEW`. | Đề xuất phù hợp với mức bất định được báo. Chưa xác nhận đã lưu. |
| Fire/Smoke interval | Người dùng báo không thấy lửa, chưa thấy khói rõ ràng và chưa xác định ranh giới sự kiện. | Chưa tìm thấy interval `FIRE` hoặc `SMOKE` cho lượt này trong Git. |
| Decode | FFmpeg và ffprobe exit `0`. Log có `progress=end`, 1.324 frame và packet, PTS liên tục, không có gián đoạn frame hoặc DTS lùi. | Receipt xác minh `NORMAL_EOF` trên SHA pin. |
| Technical verdict | Gate ghi `PROBED_OPENCV_OK_UNVERIFIED_EOF` và `PASS_OPENCV_PROBE_UNVERIFIED_EOF`, rồi báo lỗi trạng thái decode và cặp verdict. | Gate chưa chấp nhận bằng chứng kỹ thuật. |
| Exposure và Phase 3 | Cohort `val`, `admissible_far=false`. Gate Recovery V1 ghi `BLOCKED`, `0/13` negative verified, `0/5` positive agreed, `0/5 giờ` FAR, `phase_3_eligible=false`. | 0 giây đóng góp. Phase 3 bị chặn. |

**Quan sát do người dùng cung cấp.** Đã xem hết video, không tua, không thấy lửa hoặc khói rõ ràng. Sương mù duy trì cả khi trời nắng, có mưa và chưa xác định được liệu khói có bay từ nguồn khác sang hay không. Người dùng thấy video phát bình thường. Các quan sát này chưa có bằng chứng lưu trong Git. Kiểm toán không phát video.

## III. Findings

- **HIGH — Danh tính nguồn.** Blob lịch sử tại `49e62b2e` có SHA-256 `0781b63a889d6cdf7e2d2c15b04ffe382b29b932eb31deb2548ffbf07613c443`, khác SHA pin. Xác nhận SHA của bản đã xem trước khi gắn review. [Manifest dòng 1649](../../data/negative_videos_manifest.json#L1649) · [Provenance dòng 72](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv#L72) · [Đối chiếu blob](vn_neg_commit_inventory_audit.md#iv-đối-chiếu-sha-256)
- **HIGH — Thiếu review khoa học.** Studio chấp nhận `UNCERTAIN` và cho phép để trống interval khi chưa xác định được sự kiện. Submit còn yêu cầu evidence ref khác rỗng, xác nhận xem hết và kiểm tra SHA nguồn. Luồng A/B cần hai submission từ hai người khác nhau, cùng SHA, với xác nhận xem hết và xem độc lập. `PENDING_HUMAN_REVIEW` là trạng thái Gate đang chờ. `VERIFIED_NEGATIVE` là một quyết định nội dung riêng của Studio. [Queue dòng 63](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv#L63) · [Worksheet dòng 10](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv#L10) · [Validator](../../ground_truth_studio/annotation_service.py#L27) · [Điều kiện A/B](../../ground_truth_studio/independent_review.py#L44)
- **HIGH — EOF và duration chưa đồng bộ với Gate.** Receipt Week 4 ghi `CONTAINER_FRAME_COUNT_MISMATCH_BUT_DECODE_VERIFIED`. OpenCV báo 1.326 frame từ metadata, giải mã 1.324 frame và khớp FFmpeg/ffprobe. Stream dài 52,96 giây ở 25 fps, bắt đầu 0,04 giây, time base `1/12800`. ffprobe ghi container 53,051156 giây, còn Gate dùng 53,04 giây. Audit ngày 10/12 ghi `UNKNOWN_EOF` vì `DECLARED_FRAME_COUNT_MISSING_OR_DIFFERENT` dù FFmpeg exit `0` và hoàn tất. Recovery V1 ghi `NORMAL_EOF` cho cùng SHA và số frame. Đối chiếu receipt theo SHA pin và trường duration được Gate dùng. [Receipt Week 4](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_49/record.json) · [FFmpeg stdout](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_49/ffmpeg.stdout) · [Audit ngày 10/12](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a127fd78d11a8ebecdbe93ede7f39e926a0c77a9/reports/audits/week6/human_review_evidence_20261210_152610/video_decode_audit.csv) · [Technical integrity dòng 74](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L74)
- **HIGH — FAR bị chặn.** Nếu `UNCERTAIN` được lưu và chuyển vào Gate, validator loại video khỏi exposure đủ điều kiện. Split và membership không bị đổi bởi quyết định này. Gate còn thiếu trust root và attestation ký, ledger khoảng thời gian đủ điều kiện, cùng receipt inference coverage gắn với lần chạy. [Logic Gate](../../scripts/validate_week6_gate.py#L1463) · [Gate result dòng 230](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L230)

## IV. Kết luận và việc cần người phụ trách thực hiện

**`BLOCKED`** cho nghiệm thu Ground Truth và Validation Gate. Bằng chứng kỹ thuật đã commit xác nhận full decode của nguồn pin. Trạng thái lưu review, reviewer thứ hai và liên kết giữa receipt EOF với đầu vào Gate còn thiếu.

1. Reviewer xác nhận SHA file đã xem và kiểm tra review ID/revision nếu đã lưu. Nếu giữ quan sát hiện tại, ghi `UNCERTAIN`, evidence reference và ghi chú. Để trống Fire/Smoke interval khi chưa xác định được sự kiện và ranh giới.
2. Reviewer thứ hai xem hết đúng nguồn pin bằng lượt độc lập. Điều phối viên đối chiếu hai lượt và ghi adjudication theo quy trình.
3. Maintainer đối soát receipt EOF và duration theo nguồn pin, sau đó xử lý các yêu cầu về chữ ký, eligible intervals và inference coverage trước khi đánh giá lại Gate.
