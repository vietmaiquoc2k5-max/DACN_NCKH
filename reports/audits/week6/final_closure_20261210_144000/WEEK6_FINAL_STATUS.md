# FireWatch Tuần 6 — Kết luận kiểm toán blocker

**Tuần 6 PARTIAL. Scientific Gate BLOCKED. Phase 3 không đủ điều kiện.**

Run `20261210_144000`, nhánh `fix/week6-eof-auditor-closure-20261208`, HEAD `6e13ea0b16e7ef8944ec0d5448d33b1d0083ab78`. [CI đúng HEAD](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48491325950) PASS. Targeted local exit 0.

| Mục | Quyết định | Bằng chứng và điều kiện còn thiếu |
| --- | --- | --- |
| MT1 / human review | BLOCKED | 46/60 ca sẵn hồ sơ để review, 14 ca PTS cần đối chiếu ảnh. 0/60 có human approval. |
| MT2 | PARTIAL / NOT_VERIFIED | 5 checkpoint vật lý khớp ở hai họ detector. Thiếu seed, execution lineage, matched B1, B2 và split binding. |
| MT3 | BLOCKED / NOT_RUN | 0/5 positive, 0/13 negative được xác minh và 0/18.000 giây admissible. FAR `NOT_ESTIMABLE`. |
| MT4 | Pilot FAIL; acceptance NOT_RUN | Ba cấu hình có pilot validation seed 42. Replay thiếu mức tăng VN và vượt giới hạn D-Fire retention. Independent Test và ba seed chưa đủ. |
| MT5 | PARTIAL | 3 backend có parity đã đo. TensorRT và OpenVINO GPU thiếu môi trường. 4 luồng app local chậm nhất 5.65 FPS CUDA và 1.50 FPS CPU. RTSP thật chưa được nghiệm thu. |

## Phần vừa xác minh

- Đối chiếu GitHub refs, CI đúng HEAD và raw log. So sánh diff với 6ab44b4e và V6.
- Xác minh lại manifest trong ZIP evidence rerun và SHA hiện tại của các file vật lý đã có. Dùng receipt native FFmpeg/OpenCV theo cùng SHA cho 13 video. Phân loại {'NORMAL_EOF': 1, 'UNKNOWN_EOF': 11, 'DECODE_ERROR': 1} và 35.10 giây kỹ thuật từ nguồn còn khớp.
- Chạy Gate, catalog/gate targeted và D-Fire near-duplicate screen. Exact train/validation là 2.547 SHA. Near-duplicate là danh sách cần xác nhận nguồn, chưa phải kết luận scene leakage.
- Đối chiếu parity và benchmark V5/V6, cùng receipt pilot MT4. Các bài đo cùng nguồn và cấu hình được giữ làm bằng chứng lịch sử.

## Việc cần người dùng hoặc người có thẩm quyền

1. Cung cấp bản annotation gốc và ánh xạ timebase cho POS_07/POS_08. Phân reviewer độc lập, phân xử 14 ca PTS và thu thập ký duyệt theo protocol.
2. Xác minh split source/scene, chọn variant RT-DETR phù hợp đề cương và cung cấp checkpoint, training commit, config và logs còn thiếu.
3. Duyệt nguồn RTSP thật và cấp môi trường OpenVINO GPU/TensorRT tương thích.

## Việc Codex có thể thực hiện sau khi có đầu vào

Kiểm tra chữ ký, manifest và SHA mới rồi chạy lại Gate. Khi split và checkpoint được duyệt, chuẩn hóa receipt MT2 và kiểm tra B1/B2 trên coverage chung. Khi có runtime và RTSP đủ quyền, chạy parity/benchmark tách scope và kiểm tra accounting. Chỉ chạy các phép đo khoa học khi Gate cho phép.
