# Week 6 — nghiệm thu sau Geometry149

Baseline nhánh `week6/technical-closure-20261208` là `839105c01a8157c08ae184101e27518354742e02`. Source backend đo là `c144fe52e77b1a5a15c632a528cab17dcc218738`. V10.6 là commit detached, được truy xuất riêng để đối chiếu bằng chứng trước khi khép hồ sơ.

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Geometry149 và Rounding95 | PASS | 149/149 CONFIRM đã xuất Train, 95/95 hash nhãn và revision khớp bằng chứng cũ |
| Test27 PA1 | PASS | Chủ dự án đã duyệt PA1, 27/27 pin nguồn khớp, 0 label Test xuất |
| Full regression đã có | PASS | Snapshot V10.4 `c144fe52`, 1.317 passed, 15 skipped, 83 subtests passed, exit 0. Tái sử dụng bằng chứng, không chạy lại toàn kho |
| V10.6 browser | PARTIAL | 3/3 trên Chrome và Edge. Bộ đủ 10 Edge đạt 9/10 và 8/10. Lỗi còn lại tại thời điểm V10.6 nằm ở manual confirm và cleanup fixture V7 |
| Regression kỹ thuật liên quan | PASS theo từng ca đã xác minh | Nhóm 6 ca: 1 failed, 5 passed in 310.37s (0:05:10), exit 1. Sau đồng bộ rerun của ca V7, chạy riêng V7: 1 passed in 30.02s, exit 0. Phạm vi 6 ca, chưa có lượt full browser 10/10 mới |
| ONNX Runtime CPU, OpenVINO CPU, TensorRT | PASS theo fixture/precision đã pin | `geometry149_technical_execution/raw/NONEMPTY_PARITY.json`, và native V10.4 c144fe52. TensorRT FP32/FP16 batch 1–4 có parity đã xác minh. Không chạy lại suite này |
| Checkpoint lineage | PARTIAL | Đối chiếu SHA-256 M0 và Strategy C trong `READ_ONLY_REVIEW_STATUS.json`. Pin byte và binding dataset/training run là hai điều kiện riêng |
| Ground Truth video và FAR exposure | BLOCKED | Receipt Gate xác thực được qua Git. 0/5 positive accepted, 0/13 negative accepted, 0/18.000 giây FAR đủ điều kiện |
| M0 FP/FN | BLOCKED | 22 ca có ít nhất một head SUBMITTED trong kho riêng. Hồ sơ nghiệm thu có 0/50 lỗi đã xác minh theo protocol |
| Scientific Gate | BLOCKED | `phase_3_eligible=false`. Không có đầu vào video được duyệt mới từ đợt xuất nhãn ảnh Train |
| Operating Point, ablation, FAR/Recall/F1/Delay và biểu đồ trade-off | NOT_RUN | Chờ Gate và permit. Không có số liệu chính thức mới để lập biểu đồ |

## Benchmark snapshot cuối

Ba lượt theo backend, bốn luồng AVI cục bộ, mỗi lượt ít nhất 60 giây. Đo tuần tự trên cùng danh sách video, checkpoint M0 và artifact đã pin. `BENCHMARK_SUMMARY.csv` và các receipt raw ghi FPS từng luồng, tổng, latency và các bộ đếm.

| Backend | Kết quả | Lượt đạt | FPS chậm nhất theo lượt | FPS tổng theo lượt |
| --- | --- | --- | --- | --- |
| cpu | FAIL (exit 0) | 0/3 | [1.9, 1.65, 1.966] | [7.816, 7.016, 8.265] |
| fp32 | PASS (exit 0) | 3/3 | [28.795, 21.13, 15.693] | [117.211, 90.452, 74.817] |
| fp16 | FAIL (exit 0) | 1/3 | [14.164, 15.346, 14.931] | [65.887, 72.33, 68.673] |

Mục tiêu CPU là 5 FPS trên mỗi luồng, GPU là 15 FPS trên mỗi luồng. CPU exit 0 cho biết quy trình đo hoàn thành. Tiêu chí FPS được tính riêng. Các lượt AVI không nghiệm thu camera RTSP, dashboard, cảnh báo hoặc soak.

Profile CPU giới hạn theo batch 4 tuần tự, median ms {'decode_ms': 25.966849992983043, 'letterbox_and_stack_ms': 55.088450011680834, 'openvino_raw_ms': 596.6106499981834, 'nms_ms': 3.3568000071682036}. Đây là đo từng pha để định vị chi phí, không gồm thời gian chờ scheduler và không thay số FPS chính thức của lượt replay.

CPU nền trước đo 66.8%. Tải CPU hệ thống theo lượt [99.6, 99.7, 99.6]%, phần tiến trình benchmark quy đổi toàn máy [23.9, 20.8, 25.9]%. Số đo ghi nhận tranh chấp tài nguyên trên host. Chưa tách ảnh hưởng này khỏi giới hạn intrinsic của backend để chọn cách tối ưu. Giữ nguyên cấu hình 12 threads và 4 streams của protocol.

Snapshot video local có 13 negative head `SUBMITTED` ở mỗi slot. Slot đầu có 4 positive `DRAFT`, slot hai có 4 positive `SUBMITTED`. Các số này đo tiến độ ghi nhận trên SQLite; không chứng minh đồng thuận, chữ ký hoặc exposure hợp lệ. Snapshot M0 có 21 head FP, 0 head FN và 1 head AMBIGUOUS đã Submit ở mức reviewer. Chưa có verdict chính thức để tính mốc 50.

Đối chiếu ghép nhãn với tập Replay đã pin cho thấy 0/463 ảnh D-Fire Train được chọn trùng với lớp nhãn Geometry149 mới. `READ_ONLY_REVIEW_STATUS.json` ghi danh sách và hai pin nhãn. Nếu có giao nhau, cập nhật pin ở manifest phiên bản mới sau khi phê duyệt. Số lượt Replay đã đo trước đây được giữ theo receipt cũ.

Các bước có thẩm quyền còn lại ở `HUMAN_ACTION_REQUIRED.md`.
