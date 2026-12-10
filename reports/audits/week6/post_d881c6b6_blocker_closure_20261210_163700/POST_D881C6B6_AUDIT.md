
# FireWatch Week 6 · Post-D881C6B6 blocker closure audit

Run 20261210_163700 · 2026-12-10T16:43:25+07:00 · fix/week6-eof-auditor-closure-20261208 · d881c6b669b4c8ac48fb6ef4521076289007fab7

**Week 6 BLOCKED. Gate BLOCKED, phase_3_eligible=false.** Đây là audit chỉ đọc. Không chạy inference, FAR tuning, Test, scientific ablation hoặc Gate mới trong lượt này.

## Git và khả năng truy nguyên

- GitHub branch và main đã xác minh. Main 469992308dae646d37ae2036fb9741ec5338d02e, merge base 3f9ee7d8858c18059e56915224c8f3715382bdb3, ahead 35 và behind 20. Working tree sạch trước và sau.
- 250 file đối chiếu đúng blob của commit. Shareable manifest xác minh 249 payload. Full-pack manifest liệt kê 253 payload. Kiểm đủ 6/6 contact sheet local theo checksum; chúng không thuộc commit. evidence_index.json và command_receipts.json ghi run 20261210_160045 trên source HEAD a127fd78d11a8ebecdbe93ede7f39e926a0c77a9, là parent của commit công bố.
- 217 per-video receipt, 217 SHA video duy nhất; kiểm cả binding với strict receipt cũ. Số reference trong index sau khi bỏ lặp theo đường dẫn + digest gồm MATCH 536. Xem EVIDENCE_GAPS.csv để xác định các đường dẫn hoặc digest còn thiếu. Các đường dẫn ngoài repo được đọc từ gói local đã xác định, khi hiện diện.

## P0, MT1 và M0

- VAL_POS_07_FIRE · offset 80.28 s, stream 73.88 s, vượt 6.40 s.
- VAL_POS_08_FIRE · offset 25.8 s, stream 10.7060888888 s, vượt 15.0939111111 s.
- VAL_POS_08_SMOKE · offset 25.8 s, stream 10.7060888888 s, vượt 15.0939111111 s.

- POS_17/POS_18 nằm trong media stream đã ghim SHA. Hai ca vẫn cần annotator thứ hai, attestation và nguồn annotation. 15 cảnh báo khác chỉ nối theo catalog, cần SHA của media tại lúc gán nhãn.
- Cohort 13 video còn 1 NORMAL_EOF, 11 UNKNOWN_EOF, 1 DECODE_ERROR theo forensic receipt. Gate có 0/5 positive và 0/13 negative verified. 35,1 giây kỹ thuật, 0/18.000 giây admissible. FAR NOT_ESTIMABLE.
- MT1 có 1222 cặp image/label có format/số box khớp và 1361 legacy review flags. Source-frame attestation và mẫu cross-check độc lập ≥10% chưa xác minh. Có 0 nhóm SHA video exact cross-split trong phạm vi link; source, near-duplicate/scene và split approval còn thiếu.
- M0 có 60 ứng viên với source video/frame SHA và M0 SHA đối chiếu được, 46 ca có bằng chứng frame liên kết kỹ thuật, 14 HOLD, 0 được phê duyệt. Để đạt ≥50 ca, cần class, hai reviewer, decision/cause, time và adjudication theo SOP. HUMAN_ACTION_REQUIRED.csv ghi từng ca, trường còn thiếu và người phụ trách.

## MT2, MT3, MT4

- Năm run có checkpoint, config và epoch-log SHA khớp: yolov8n_seed42, yolov8n_seed123, yolov8n_seed456, yolo11n_seed123, yolo11n_seed456. Mỗi run thiếu receipt hoàn chỉnh về training commit, argv/exit, môi trường, dataset và split lineage. Thiếu yolo11n_seed42, yolov8s_seed42, yolov8s_seed123, yolov8s_seed456, yolo11s_seed42, yolo11s_seed123, yolo11s_seed456, rtdetr-l_seed42, rtdetr-l_seed123, rtdetr-l_seed456; RT-DETR-R18 seed 42/123/456 chưa có locator. Các run RT-DETR-L trong mô tả legacy là variant riêng.
- Báo cáo D-Fire cũ có mean ± SD YOLOv8n 0.76670 ± 0.00051 (3 seed) và YOLO11n 0.76856 ± 0.00038 (2 seed), cùng per-class metrics. Chưa có split-to-training lineage được duyệt. B1 thiếu receipt color + motion cùng coverage; B2 thiếu MobileNetV3 checkpoint và classification evaluation gắn split.
- MT3 và ablation khoa học NOT_RUN do Gate; OP lịch sử PROVISIONAL. Image size/confidence có code runner trên Val, chưa có experiment đủ điều kiện. K/N và day/night bị image runner từ chối; cần event runner, day/night labels và protocol có provenance.
- MT4 giữ trạng thái pilot validation từ V2: +1,58 pp VN, −3,05 pp D-Fire ở replay seed 42. Nghiệm thu independent Test chưa chạy.

## Export, benchmark và CI

- V2 parity dùng chung FP32 M0 và tensor bundle. ONNX CPU, ONNX CUDA và OpenVINO CPU ghi 48/48 frame, 42/42 detection. Đã kiểm SHA của 7/7 artifact/log đã ghim. Preprocessing là letterbox 640, RGB/NCHW FP32 và /255, NMS theo lớp, class 0 smoke/1 fire, input [1,3,640,640], output [1,6,8400]. TensorRT thiếu thư viện native; OpenVINO GPU thiếu plugin/device trong receipt.
- V6 application narrow local có bốn luồng với FPS chậm nhất 5.65 CUDA và 1.50 CPU. Model-only, staged file, application end-to-end và RTSP có phạm vi riêng. COMMAND_RECEIPTS.json liệt kê các cột thiếu theo scope, backend và checkpoint/config SHA. Soak phục hồi thuộc scope khác; RTSP hiện tại và alert latency chưa xác minh.
- Targeted trên HEAD hiện tại exit 0, 299 passed, 11 skipped, 0 failed. Skip Windows gồm 5 symlink rights, 5 handle mutation WinError 5 và 1 WinError 32. GitHub Actions 48514878816 success, gồm bước full checkout regression, loại private_catalog theo workflow. Raw job log HTTP 403, thiếu số test/skip hosted chi tiết; full local NOT_RUN. Receipt V2 246/11 thuộc lần chạy trước.

## Kết luận

MT1 BLOCKED, MT2 PARTIAL, MT3 BLOCKED/NOT_RUN, MT4 pilot FAIL, MT5 PARTIAL. Bảng WEEK6_REMAINING_BLOCKERS.csv có điều kiện đạt và lệnh retest. Tổng hợp khoảng trống hiện có: {'LOCAL_ONLY': 1, 'NOT_VERIFIED': 6, 'MISSING': 11, 'NO_LOCATOR': 3}.
