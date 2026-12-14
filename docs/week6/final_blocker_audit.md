# FireWatch Tuần 6 — Kiểm toán blocker và phân công xác minh

Source đã kiểm toán `1e353dfa88bbe4566da4c144249262eba45afb2a`, nhánh `week6/technical-closure-20261208`. Tại thời điểm kiểm toán, SHA local và SHA GitHub trùng nhau. Parent `86a942615e23af5b71ea3849673638c48249afcc`. Merge base với `main` là `3f9ee7d8858c18059e56915224c8f3715382bdb3`. Báo cáo dùng source và artifact đã commit. [Kiểm kê bằng chứng, run ID, hash và log](final_evidence_inventory.md)

**Tuần 6 `BLOCKED` về nghiệm thu. Scientific Gate `BLOCKED`, `phase_3_eligible=false`.** Recovery V1 ghi **0/5** positive event đồng thuận, **0/13** negative video xác minh và **0/18.000 giây** exposure hợp lệ. Artifact nằm tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0`, source lượt audit `b20872ef840af780098cb5658d22fabf24fc4fc2`, SHA-256 receipt `8d65ed34b24e315ca0bd7665b76c683b5afb3c6f9d9d69febd2571dcf2ecb2de`. Receipt 68 regression test có phạm vi kỹ thuật riêng. [Gate Recovery V1](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) · [Regression](targeted_regression_68_evidence.md)

## P0 — MT1 và việc cần con người xác nhận

### Positive event

Cả năm event đều `PENDING_REVIEW`. Gate ghi `annotator_01`, còn slot `annotator_02` trống. Bốn AVI và bốn MP4 pin trong worksheet có SHA khác nhau. Frame và PTS ở bảng mô tả stream MP4, chưa xác minh biên event. Giá trị SHA đầy đủ có trong CSV nguồn và worksheet. [Worksheet](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv) · [Source SHA-256](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv) · [Đối chiếu timeline](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/POSITIVE_TIMELINE_INVESTIGATION.md)

| Event | AVI lịch sử / MP4 trong worksheet, SHA rút gọn | Interval lịch sử | Mốc cần xác minh |
| --- | --- | --- | --- |
| `VAL_POS_07_FIRE` | `posVideo5.874.avi` `dd0461b4…` / `VN_POS_07.mp4` `60d119f2…` | 0,10–80,28 s | AVI 80,2802 s, 2.406 frame. MP4 73,88 s, frame cuối 1846 tại PTS 73,84 s. Offset vượt MP4 6,40 s. |
| `VAL_POS_08_FIRE` | `posVideo6.875.avi` `94bd37ea…` / `VN_POS_08.mp4` `ecdccc49…` | 0,40–25,80 s | AVI 25,80 s, 258 frame. MP4 10,706089 s, frame cuối 320 tại PTS 10,672778 s. Offset vượt MP4 15,093911 s. |
| `VAL_POS_08_SMOKE` | Cùng cặp nguồn POS_08 | 8,80–25,80 s | Cùng sai lệch offset. Hai reviewer cần đánh dấu SMOKE độc lập với event FIRE. |
| `VAL_POS_17_SMOKE` | `testpos06.822.avi` `fb28263a…` / `VN_POS_17.mp4` `12b05572…` | 0,40–20,10 s | AVI 20,10 s, 201 frame. MP4 1.500,44 s, frame cuối 37510 tại PTS 1.500,40 s. Cần xác nhận nguồn và biên. |
| `VAL_POS_18_SMOKE` | `testpos07.823.avi` `f6d26e5c…` / `VN_POS_18.mp4` `beb07e78…` | 11,20–70,10 s | AVI 70,10 s, 701 frame. MP4 4.425,00 s, frame cuối 132749 tại PTS 4.424,966667 s. Cần xác nhận nguồn và biên. |

Điều phối viên xác nhận nguồn có thẩm quyền và provenance của bản cắt nếu có. Hai reviewer độc lập ghi nhãn, frame index, onset/offset PTS, timebase và bằng chứng trên đúng SHA nguồn. Điều phối viên phân xử khi khác nhãn, nguồn hoặc biên thời gian. Các mốc lịch sử được giữ để đối chiếu.

### Negative cohort

Các file nằm dưới `datasets/negative_videos/`, tên file theo ID cộng `.mp4`. Cả 13 dòng đều `HASH_MATCH` trong Gate, `UNKNOWN_SOURCE`, `PENDING_HUMAN_CHECK` về quyền riêng tư, `PENDING_HUMAN_REVIEW` về nội dung và đóng góp 0 giây exposure. Chưa có receipt inference coverage đủ điều kiện gắn đúng run cho từng dòng. [Video inventory](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_INVENTORY_SUMMARY.csv) · [Decode CSV](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv) · [Exposure summary](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/NEGATIVE_EXPOSURE_SUMMARY.json)

| Video | SHA-256 | Giây / FPS / frame decode Recovery V1 | Decode Recovery V1 |
| --- | --- | --- | --- |
| `VN_NEG_03` | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | 35,10 / 30 / 1.053 | `NORMAL_EOF` |
| `VN_NEG_42` | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` | 321,52 / 25 / 8.038 | `NORMAL_EOF` |
| `VN_NEG_43` | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | 48,70 / 30 / 1.461 | `NORMAL_EOF` |
| `VN_NEG_44` | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | 322,00 / 25 / 8.050 | `NORMAL_EOF` |
| `VN_NEG_45` | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | 187,80 / 25 / 4.695 | `NORMAL_EOF` |
| `VN_NEG_46` | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` | 432,36 / 25 / 10.809 | `NORMAL_EOF` |
| `VN_NEG_47` | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | 3.286,766667 / 30 / 98.603 | `NORMAL_EOF` |
| `VN_NEG_48` | `d1d098b094d507acf1247a25af855d8ee2cd518cb27363f282b774de31354942` | 86,566667 / 30 / 2.534 | `DECODE_ERROR`, Gate `FAIL_TRUNCATED_STREAM` |
| `VN_NEG_49` | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` | 52,96 / 25 / 1.324 | `NORMAL_EOF` |
| `VN_NEG_50` | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` | 132,20 / 25 / 3.305 | `NORMAL_EOF` |
| `VN_NEG_51` | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | 67,48 / 25 / 1.687 | `NORMAL_EOF` |
| `VN_NEG_52` | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | 84,92 / 25 / 2.123 | `NORMAL_EOF` |
| `VN_NEG_53` | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` | 75,08 / 25 / 1.877 | `NORMAL_EOF` |

Gate ghi `PASS_OPENCV_PROBE_UNVERIFIED_EOF` cho 12 dòng còn lại. Với `VN_NEG_48`, Recovery V1 ghi lỗi decode dù FFmpeg trả `0`; forensic strict decode ghi dừng ở 2.533 frame. Hai số thuộc hai lượt khác nhau. Cohort có 5.046,887 giây ứng viên kỹ thuật, còn exposure đủ điều kiện vẫn bằng 0. Chủ nguồn cần xác nhận quyền và bản đầy đủ của `VN_NEG_48`. Reviewer cần xem toàn nguồn, đánh dấu interval cần loại trừ và ký xác nhận. [Forensic audit](blocker_resolution_forensic_audit.md) · [Trust policy](../../reports/audits/week6/TRUST_POLICY_V1_DESIGN.md)

## P1 — MT2 detector và MT5 triển khai

| Mục | Bằng chứng | Blocker |
| --- | --- | --- |
| MT2 model coverage | Hai họ detector có bằng chứng. YOLOv8n có seed 42, 123, 456 và mAP50 Test `0.76670 ± 0.00051`. YOLO11n có seed 123, 456 và `0.76856 ± 0.00038`. Cả năm checkpoint khớp SHA. Run `week6_mt2_test_eval_20261208_r1`, source `ec6656eb…`, receipt commit `55941296…`. | YOLO11n thiếu seed 42. RT-DETR-L chưa chạy. Họ thứ tư chưa được duyệt. YOLOv8s và YOLO11s là biến thể của hai họ hiện có. Chưa có image ledger train/eval, raw predictions và log/exit code của đúng lượt eval. [MT2 readiness](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/MT2_READINESS_V6.md) · [Evaluation receipt](../../deliverables/week6/mt2_standardized_eval_20261208.json) |
| MT2 B1, B2 và split | B1 đo bbox IoU 0,5 trên 2.153 ảnh tĩnh D-Fire Test, precision 0,01244 và recall 0,16660. B2 là phân loại đa nhãn theo frame, discovery đã triển khai. Forensic audit ghi 2.547 SHA trùng Train–Val. | Nhánh B1 motion chưa có đánh giá trên video GT. Trọng số B2 đã huấn luyện và evaluation chưa có provenance. Thiếu ledger từng ảnh overlap và manifest loader gắn với checkpoint. Chủ dự án phê duyệt cách xử lý overlap, họ detector thứ tư và nguồn B2. [Receipt B1/B2](../../deliverables/week6/mt2_standardized_eval_20261208.json) · [B2 discovery](../../scripts/week6/eval_mt2_standardized.py) |
| MT5 GPU loopback | Run `20261212_084652_5231074c`, source `ad1a92f9…`, M0 `f3631798…`, config MediaMTX `a24318ae…`, video `25fda9ea…`. Trong 15 s, CAM-10/11/12/13 inference 5,60 / 5,67 / 5,67 / 5,60 FPS, tổng 22,53. Capture-to-processing latency 63 / 79 / 78 / 62 ms. Drop counter 445 / 441 / 441 / 439, reconnect 0. V6 ghi exit 0. | Hụt mục tiêu GPU 15 FPS/camera. Nguồn là một file phát lại qua loopback, alerts tắt. Chưa có nghiệm thu camera vật lý. [Camera metrics](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/rtsp_v6/rtsp_metrics_20261212_084652_5231074c/camera_metrics.json) · [RTSP V6](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/RTSP_READINESS_V6.md) |
| MT5 CPU/Docker | OpenVINO batch 4 replay AVI đo 5,380 / 5,061 / 4,833 FPS/luồng, trung bình 5,091. Docker ONNX staging, source `1805836e…`, model `4b8db0e5…`, đo bốn RTSP tổng hợp tại `imgsz=416`, luồng chậm nhất 9,727–10,044 FPS và tổng 39,024–41,074 FPS. Build/smoke receipt ghi exit 0/0. | AVI replay hụt ngưỡng 5 FPS ở lượt chậm nhất. Docker staging có input và cấu hình khác, chưa xác minh CPU trên bốn camera vật lý. [CPU raw](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/cpu_after_bench_60s.json) · [Docker benchmark](../../deliverables/week8/validation/DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json) · [Docker staging](../../deliverables/week8/validation/DOCKER_ONNX_STAGING_RECEIPT.json) |
| MT5 soak, SQLite và Telegram | Soak lịch sử `b8309c89…`, diff `29ec79eb…`, checkpoint `b9163379…`, ghi 7.200,384 s, tổng 84,31 FPS, luồng chậm nhất 21,04 FPS, có ngắt/khởi động publisher, SQLite quick check `ok`, exit 0. Telegram receipt `pre-live-test-baseline` là `USER_CONFIRMED/BLOCKED`, latency `null`. | `soak_progress.jsonl` có digest khác full log mà receipt tham chiếu. Chưa tìm được full log đúng hash, chưa có đủ ca timeout/disconnect vật lý, tăng trưởng WAL theo run và timestamp ảnh tới thiết bị nhận. Chưa chứng minh giao ảnh trong 5 s. [Soak](../../deliverables/week8/validation/recovered/mt5/soak_7200.json) · [Telegram receipt](../../deliverables/week8/validation/TELEGRAM_RECEIPT.json) · [Deployment receipt](../../deliverables/week8/validation/FINAL_DEPLOYMENT_RECEIPT.json) |

## P2 — MT4 nghiên cứu và MT3 bị chặn

Baseline M0 seed 42 có VN Val / D-Fire Val mAP50 `0.47723 / 0.83877`. Full fine-tune, freeze, và freeze + replay lần lượt thay đổi `−0.12 / −4.02`, `−0.54 / −2.60`, và `+1.58 / −3.05` điểm phần trăm. Cả ba pilot hụt ngưỡng VN tăng ít nhất 5 điểm và D-Fire giảm tối đa 2 điểm. V6 ghi checkpoint A `11f460c7…`, B `0fa658c2…`, C `356a288f…`; receipt phục hồi A/B ghi dataset `e99080a8…` và config `5c3efbf8…`. Chưa xác minh trọn vẹn rằng bảng so sánh dùng cùng M0, loader, split, protocol và log/exit code. V6 báo C dùng 585 lượt VN Train và 147 lượt D-Fire Train, nhưng receipt hoàn tất cùng run còn thiếu. Seed 123, 456 và Test độc lập `NOT_RUN` theo readiness. [Comparison CSV](../../runs/benchmarks/week5_domain_adaptation/gpu_training/comparison/comparison.csv) · [MT4 readiness](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/MT4_READINESS_V6.md)

MT3 chưa có FAR, event recall và delay đủ điều kiện khoa học. Artifact Tuần 4 giữ giá trị chẩn đoán lịch sử. Eligible exposure hiện bằng 0 nên FAR chưa xác định, Operating Point còn `PROVISIONAL`, Phase 3 và ablation phụ thuộc Gate vẫn khóa. [FAR lịch sử](../../runs/benchmarks/week4_final_recovery/far_final.json) · [Recall/Delay lịch sử](../../runs/benchmarks/week4_scientific/validation_recall_ablation.json)

## Phân công và kết luận

- **Chủ dự án:** chốt nguồn, timeline, quyền sử dụng và quyền riêng tư; chỉ định reviewer/điều phối viên; phê duyệt trust root, chính sách chữ ký, split, detector family và nguồn B2; cấp quyền dùng bốn camera thật và thiết bị nhận Telegram.
- **Reviewer:** ghi review độc lập trên đúng SHA, frame/PTS và attestation cho positive event; xem toàn nguồn negative, ký quyết định và ledger interval. Điều phối viên giữ pending/HOLD khi bằng chứng chưa đủ.
- **Kỹ thuật sau khi được cấp phép:** nối manifest loader với checkpoint/config và raw predictions; đối chiếu 14 ca M0 HOLD; thu receipt replay hoàn tất; lưu kết quả FPS, latency, reconnect, SQLite/WAL, soak và nhận ảnh trên cùng lượt chạy vật lý.
- **Gate:** cần đủ GT ký duyệt, 5 giờ exposure hợp lệ, coverage baseline/temporal ghép đúng run và split/checkpoint lineage trước khi mở Phase 3.

**MT1 `PARTIAL/BLOCKED` · MT2 `PARTIAL` · MT3 `BLOCKED/NOT_RUN` · MT4 `FAIL` ở pilot, `PARTIAL` toàn mục tiêu · MT5 `PARTIAL/BLOCKED`. Scientific Gate `BLOCKED`, `phase_3_eligible=false`.**
