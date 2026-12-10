# FireWatch Week 6 Video Forensic Audit & Acceptance

Run 20261210_160045 · HEAD a127fd78d11a8ebecdbe93ede7f39e926a0c77a9 · 2026-12-10T16:25:40+07:00

## A. Executive Summary

- 347 đường dẫn kiểm kê, 337 file đọc và băm được, 217 SHA video khác nhau. 115 POS, 113 NEG và 119 class chưa rõ theo các manifest đã nối.
- Theo SHA, strict FFmpeg trước đó exit 0 với 214/217 nội dung khớp byte. Audit nguồn hiện tại xác minh NORMAL_EOF 89, UNKNOWN_EOF 125, DECODE_ERROR 3, TRUNCATED_STREAM 0. OpenCV mở và duyệt tuần tự 217/217 nội dung. Có 27188.692180 giây native trên các SHA được xác minh NORMAL_EOF.
- Gate BLOCKED, Phase 3 ineligible. Negative đủ điều kiện 0/18.000 giây. Cohort 13 video đang chờ xác nhận của con người, 60 ca M0 có 0 human approval.

## B. Git Provenance

Nhánh fix/week6-eof-auditor-closure-20261208, HEAD a127fd78d11a8ebecdbe93ede7f39e926a0c77a9. Working tree sạch. Local main 2f768050edb8e5bbd062ff20747df1df2673de51, remote main 469992308dae646d37ae2036fb9741ec5338d02e; hai mốc phân kỳ khác nhau. GIT_PREFLIGHT.md có merge base, ahead/behind, lệnh, refs và mười commit mới nhất.

## C. Video Integrity

- Theo đường dẫn có 144 NORMAL_EOF, 189 UNKNOWN_EOF, 4 DECODE_ERROR, 0 TRUNCATED_STREAM, 10 ACCESS_ERROR và 0 TIMEOUT. Có 223 đường dẫn trong nhóm SHA trùng, 39 đường dẫn thiếu khai báo manifest, 0 SHA mismatch được ghi và 10 nguồn thiếu.
- 279 đường dẫn có ít nhất một cờ duration/frame/packet cần đối chiếu. PTS theo thứ tự packet có thể đảo ảnh B-frame. Decode strict toàn corpus được buộc lại bằng SHA. Sáu video trọng điểm được chạy strict mới, có kết quả tại targeted_strict_recheck.json. FFprobe headers/packet và OpenCV được chạy mới toàn corpus. Thời lượng theo FPS OpenCV chỉ là chẩn đoán. Lệnh, tool versions, exit và nguồn có trong receipts.
- CMD lịch sử báo 177/174/3 và chưa có CSV lỗi theo file. Metadata 178 dòng có 177 tên và SHA khớp hiện tại; VN_POS_51 thiếu và metadata ghi SHA bằng VN_POS_50. Ba lỗi forensic VN_NEG_10, VN_NEG_48, VN_POS_28 được xác định riêng. Cohort lịch sử 12 có 12 SHA nối được, phạm vi giữ riêng.
- Cross-split cùng SHA có 0 nhóm. Phân loại theo nhóm có nguồn tại duplicate_and_overlap_audit.csv. dHash/pHash/scene candidates cần quyết định của người phụ trách dataset.

## D. Positive Timestamp

Đã kiểm 35 sự kiện JSONL và ghi các nguồn POS chưa có event gắn SHA. 3 lỗi vượt biên có media-SHA binding từ worksheet. POS_17/POS_18 được đối chiếu theo worksheet cùng POS_07/POS_08. Các dòng chỉ nối bằng catalog là mốc tham chiếu. Tất cả sự kiện giữ nguyên giá trị; chưa xác minh đồng hồ annotation gốc và parent timeline.

- GT_LINE_5 POS_03 FIRE · offset 11.87 s, span 11.86666666666666666666666667 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_6 POS_04 FIRE · offset 17.02 s, span 17.017 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_7 POS_04 SMOKE · offset 17.02 s, span 17.017 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- VAL_POS_07_FIRE POS_07 FIRE · offset 80.28 s, span 73.88 s, OUTSIDE_PROBED_STREAM.
- VAL_POS_08_FIRE POS_08 FIRE · offset 25.8 s, span 10.70608888888888888888888889 s, OUTSIDE_PROBED_STREAM.
- VAL_POS_08_SMOKE POS_08 SMOKE · offset 25.8 s, span 10.70608888888888888888888889 s, OUTSIDE_PROBED_STREAM.
- GT_LINE_15 POS_10 FIRE · offset 17.12 s, span 17.1171 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_18 POS_12 FIRE · offset 16.96 s, span 16.95833333333333333333333333 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_19 POS_12 SMOKE · offset 16.96 s, span 16.95833333333333333333333333 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_20 POS_13 FIRE · offset 57.66 s, span 57.6576 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_21 POS_13 SMOKE · offset 57.66 s, span 57.6576 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_22 POS_14 FIRE · offset 21.47 s, span 21.466774 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_23 POS_14 SMOKE · offset 21.47 s, span 21.466774 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_31 POS_21 FIRE · offset 49.05 s, span 49.01568234901568234901568235 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_32 POS_21 SMOKE · offset 49.05 s, span 49.01568234901568234901568235 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_33 POS_22 SMOKE · offset 27.12 s, span 27.08 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_34 POS_23 SMOKE · offset 12.12 s, span 12.09084836339345357381429526 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.
- GT_LINE_35 POS_24 SMOKE · offset 15.48 s, span 15.44878211544878211544878212 s, POTENTIAL_OUTSIDE_CATALOG_REFERENCE.

## E. Negative Exposure

- Cohort Gate 13 video, EOF {'NORMAL_EOF': 1, 'UNKNOWN_EOF': 11, 'DECODE_ERROR': 1}. Giây native quan sát kể cả luồng dở 5131.320000. Giây kỹ thuật strict 35.100000; human-approved 0.000000; eligible FAR 0.000000.
- Danh mục NEG rộng hơn 113 đường dẫn, 17111.512451 giây kỹ thuật deduplicated. Đã đối chiếu summary inference lịch sử 25.929,53 giây; bảng chứa sampled frames theo đường dẫn nếu có. Actual inference intervals chưa xác minh bằng receipt có source SHA. Inference-covered eligible bằng 0 do tập eligible rỗng. FAR NOT_ESTIMABLE.
- Validator hiện tại exit 0, verdict BLOCKED, positive agreed 0/5, negative verified 0/13.

## F. Week 6 Acceptance

| Mục | Trạng thái | Bằng chứng chính |
| --- | --- | --- |
| MT1 | BLOCKED | Video/box inventory đo được. Còn thiếu 18.000 giây eligible, source/scene và independent review. |
| MT2 | PARTIAL | Hai variant có checkpoint khớp; số detector, seed, B1/B2 và split lineage còn thiếu. |
| MT3 | BLOCKED / NOT_RUN | Gate và OP khoa học chưa đủ điều kiện. |
| MT4 | PARTIAL · FAIL ở pilot | Replay +1,58 pp VN / −3,05 pp D-Fire. Independent Test chưa chạy. |
| MT5 | PARTIAL | Một số receipt parity/benchmark và soak lịch sử có dữ liệu; scope deployment hiện tại còn thiếu, FPS file V6 dưới ngưỡng. |
| Week 6 Engineering | PARTIAL | Parity kỹ thuật ba backend ở scope V2. TensorRT/OpenVINO GPU, ablation khoa học và 50 ca duyệt còn chặn. |

week6_acceptance_matrix.csv có từng chỉ tiêu, ngưỡng, mức chứng cứ, đường dẫn và SHA. Không chạy thêm inference, training, thử nghiệm RTSP hay ablation trong audit này.

## G. Blockers

| Severity | Nguyên nhân · bằng chứng và tác động | Owner · việc cần làm | Retest · điều kiện chấp nhận |
| --- | --- | --- | --- |
| P0 | Annotation POS_07/POS_08 vượt luồng · positive_pos07_pos08_review.csv · chặn positive review | HUMAN · xác nhận export, media SHA và parent timeline | FFprobe packet/frame và Gate · timestamp ràng buộc đúng nguồn, hai attestation độc lập |
| P0 | 0 giây admissible · negative_exposure_audit.csv · FAR chưa ước tính được | HUMAN · ký full-view và đủ 18.000 giây có nhiễu, duyệt split | python -B -m scripts.validate_week6_gate --output-dir NEW_LOCAL_DIR · >=18.000 giây eligible và trust policy |
| P0 | Byte/scene trùng và lineage thiếu · duplicate_and_overlap_audit.csv · hạn chế độc lập | HUMAN · đối chiếu source, cảnh và split binding | Đối chiếu lại SHA và hồ sơ scene · split độc lập được duyệt, loại khỏi exposure các nguồn Train liên quan |
| P1 | Lỗi decoder và nguồn thiếu · video_decode_results.csv · EOF chưa chứng minh | CODEX/ENGINEERING · tái kiểm nguồn do chủ dữ liệu cấp | ffmpeg -nostdin -v error -err_detect +explode -xerror -i VIDEO -map 0:v:0 -f null - · receipt đủ PTS, count, digest |
| P1 | Checkpoint/baseline chưa đủ · week6_acceptance_matrix.csv · MT2 thiếu nghiệm thu | CODEX/ENGINEERING · chốt receipt với chủ dữ liệu | scripts/evaluate_benchmarks.py · ≥4 detector, đủ ba seed, provenance và B1/B2 |
| P1 | 0 phê duyệt catalog + deployment proof thiếu · human_review_required.csv và matrix · chặn nghiệm thu | HUMAN và CODEX/ENGINEERING · hoàn tất hai lượt review, đo đủ RTSP, alert, soak | Kiểm phiếu ký và chạy harness RTSP theo nguồn được duyệt · ≥50 ca, 4 luồng đạt FPS, alert ≤5 giây, soak ≥2 giờ |

## H. Final Verdict

**BLOCKED**. Gói review có 6 contact sheet với SHA, video ID, frame index, native PTS, timestamp và đường dẫn nguồn. 14 ca HOLD giữ nguyên. Các command receipt và checksum cho phép truy nguyên kết luận.
