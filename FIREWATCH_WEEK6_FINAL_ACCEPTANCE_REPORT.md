# FireWatch — Báo cáo nghiệm thu khoa học Tuần 6

**Giai đoạn:** 23–29/11/2026 · **Phiên thực thi:** 29/11/2026, Asia/Jakarta (UTC+07:00)\
**Repository:** `D:\DACN_NCKH` · `fix-4` · HEAD `cbb0ad362633f6fb0c117695a9a9d3458e8487de`\
**Run ID:** `run_20261129_cbb0ad36` · **Trạng thái tổng thể:** `PARTIAL`

## 1. Tóm tắt điều hành

Gate đã được kiểm tra lại chỉ đọc và trả `BLOCKED`, `phase_3_eligible=false`, **0/5** sự kiện dương tính đồng thuận, **0/13** video âm tính được xác nhận trong gate và **0/18.000 giây** FAR có thể tính. Hoàn tất truy nguyên PTS của 5 sự kiện, kiểm bằng chứng MT4, đo PyTorch CPU/CUDA độc lập, truy vết catalog lỗi và chạy kiểm thử guarded. Ba nhánh không đủ điều kiện nghiệm thu là Phase 3/ablation, export backend và catalog 50 lỗi xác minh. [Snapshot gate](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_gate_readonly_snapshot.json)

## 2. Đối chiếu MT1–MT5

| Mục tiêu | Mục tiêu đề cương | Bằng chứng hiện tại | Trạng thái |
|---|---|---|---|
| MT1 | ≥20 video dương, ≥5 giờ âm tính nhiễu và ≥1.000 frame VN gán nhãn tay | FAR hợp lệ 0/18.000 giây. Audit trước ghi 1.222 tệp nhãn bbox không rỗng, cần kiểm chất lượng/phạm vi nghiệm thu. 3/5 event Validation có mốc vượt biên nguồn pin. | BLOCKED |
| MT2 | ≥4 detector, 2 baseline, D-Fire mAP50 ≥0,75 | 5 run YOLO across 2 kiến trúc và baseline B1/B2 lịch sử. M0 có weight SHA xác thực. Chưa đủ detector theo đề cương. | PARTIAL |
| MT3 | FAR giảm ≥50%, recall giảm ≤5 điểm, mean delay ≤10s | Có kết quả Tuần 4 ở phạm vi lịch sử. Không có temporal ablation thực đo Tuần 6 vì gate chưa PASS. | NOT_RUN |
| MT4 | VN mAP50 tăng ≥5 điểm, D-Fire giảm ≤2 điểm | Ba pilot thực tế. Replay +1,58 điểm trên VN và −3,05 điểm trên D-Fire. | FAIL |
| MT5 | ≥4 luồng, GPU ≥15 FPS/luồng, CPU backend phù hợp ≥5 FPS/luồng, ảnh tới điện thoại ≤5s | Đo 24 lượt PyTorch cục bộ. 4 luồng có mean FPS luồng chậm nhất 5,05 CUDA và 1,39 CPU. Chưa có RTSP, CPU sau export hay cảnh báo điện thoại. | PARTIAL |

Đề cương dùng làm căn cứ. Nhãn tự sinh từ `best.pt` trong FireSmokeLabeler không được dùng làm GT. [Đề cương](DeCuong_NCKH_PhatHienChay_Camera.docx) · [Post audit](FIREWATCH_CODEX_POST_AUDIT_ACTION_REPORT.md)

## 3. Repository và preflight

Branch và HEAD khớp yêu cầu. Snapshot ghi trạng thái Git lúc bắt đầu và 244 hash nguồn/báo cáo/artifact được bảo vệ. Ryzen 5 7535HS, RAM 16,44 GB, RTX 4050 Laptop GPU 6.141 MiB, driver 617.42, PyTorch 2.5.1+cu121, Python 3.10.11, Ultralytics 8.4.190, OpenCV 5.0.0, FFmpeg 9.0.2 trong `.venv/Scripts`. `ffprobe`, ONNX/ORT, OpenVINO và TensorRT vắng mặt. Ổ D còn khoảng 10,94 GB đầu phiên. Không phát hiện AGENTS.md áp dụng hoặc graphify graph, đã đọc chỉ dẫn nghiên cứu `.agents/rules/de_cuong_nckh.md`. [Snapshot](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_preflight_snapshot.json) · [Cấu hình phần cứng](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_hardware_profile.json)

Sáu giá trị OP khớp yêu cầu `conf=.35, K=3, N=8, feat=.02, cooldown=5, gap=2`. Artifact khóa ghi `PROVISIONAL`, protocol Tuần 6 ghi `UNLOCKED`. Bảo toàn cả tham số và trạng thái artifact, không nâng lên `OFFICIAL`. Benchmark dùng mốc kỹ thuật thử nghiệm 0,35 / 3/8 / 0,02 / 5 s. Gộp sự kiện 2 s không tham gia bài đo latency xử lý từng frame. [Artifact Tuần 4](runs/benchmarks/week4_final/operating_point.json) · [Protocol](configs/experiments/week6_protocol.yaml)

## 4. Timestamp dương tính

Cả 4 nguồn clip đã pin SHA và giải mã. Offset vượt biên video **6,400 s** ở `VAL_POS_07_FIRE` và khoảng **15,094 s** ở `VAL_POS_08_FIRE` và `VAL_POS_08_SMOKE`. `VAL_POS_17_SMOKE` và `VAL_POS_18_SMOKE` nằm trong biên, nội dung chưa được đồng thuận. Tất cả 5 chờ người xác nhận. Không cắt mốc, thay hệ giờ hoặc loại sự kiện khỏi tập nghiên cứu. [Báo cáo forensic](FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md)

## 5. Phụ thuộc Tuần 5

Ba pilot 30 epoch seed42 đầy đủ receipt, log, best/last và hash export. Train/Val VN là 585/201 ảnh, D-Fire là 12.409/2.547. 84 nguồn VN khác nhau, không có giao split theo path hoặc SHA trong manifest, 0 SHA hình ảnh trùng cross-split. Thư mục vật lý A/B có 585 ảnh train, C có 732, cả ba có 201 validation và 0 ảnh test trong dataset materialized. C thêm 147 D-Fire mỗi epoch (20,08%). M0 là 47,72% VN/83,88% D-Fire, C là 49,30%/80,83%. Chỉ chứng minh phiên pilot đã chạy và đối chiếu metric lịch sử, không suy ra kết quả trên tập test độc lập hoặc tái lập trên nhiều seed. [Audit MT4](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_mt4_dependency.json) · [Số tệp vật lý](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_mt4_materialized_audit.json)

## 6. Ablation

`NOT_RUN`. 9 dry-run lịch sử, 7 hash cấu hình, 0 metric. Giao thức 6 lựa chọn temporal đã chuẩn bị ở mức đề xuất và giữ metric trống. Runner cũ đo image mAP, chưa sẵn sàng nghiệm thu temporal event. Đã thêm guard trước bước tạo output/nạp model. [Báo cáo ablation](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/WEEK6_ABLATION_REPORT.md)

## 7. Export và parity

`BLOCKED_ENVIRONMENT` cho ONNX, OpenVINO, TensorRT FP16. Venv và Python nền đều thiếu runtime, pip hiện offline không tìm thấy wheel ONNX. PyTorch CPU sanity chạy được 1×3×640×640 → 1×6×8400, max absolute diff lặp lại bằng 0 trên cùng input. Parity cross-runtime để `NOT_RUN`. [Báo cáo export](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/WEEK6_MODEL_EXPORT_REPORT.md)

## 8. Hiệu năng

24 lượt, 3 lần × ≥60 giây, warm-up 30 frame/luồng. Model-only CUDA **29,01 ± 1,53 FPS**, CPU **5,72 ± 0,74 FPS**. Cấu hình bốn luồng có FPS tổng **20,26 ± 1,83 CUDA**, **5,57 ± 0,07 CPU**. FPS luồng chậm nhất đo trực tiếp là **5,05 ± 0,48 CUDA** và **1,39 ± 0,02 CPU**. GPU không đạt 15 FPS/luồng trong phép đo local này. CPU sau export, RTSP và thời gian gửi cảnh báo chưa được kiểm chứng. [Benchmark](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/WEEK6_PERFORMANCE_BENCHMARK_REPORT.md)

## 9. Phân tích lỗi

60/60 ứng viên được nối với video và event log lịch sử, 60/60 có đường dẫn ảnh trên đĩa. Catalog ghi Strategy C còn run manifest của prediction ghi M0 cho 60/60. 40 Train, 19 Test, 1 Val. 0 verified, thiếu 50. Không lấy nhãn mặc định của extractor làm GT hoặc suy luận nguyên nhân từ confidence. [Báo cáo lỗi](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/WEEK6_ERROR_ANALYSIS_REPORT.md)

## 10. Hồi quy

Suite rộng: **576 passed, 3 failed, 10 skipped, 1 deselected**, exit 1. Kiểm lại sau các sửa: **44 passed**, exit 0. Các lỗi RTSP ghi báo cáo cũ và timeout fixture đã được xử lý trong suite kiểm lại. Windows named-pipe (WinError 5) còn chặn test đa tiến trình; 10 skip cần FFprobe. Chưa chạy lại full suite sau các sửa. [Báo cáo test](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/WEEK6_REGRESSION_TEST_REPORT.md)

Code mới gồm harness `scripts/benchmark_week6_runtime.py` và test guard `tests/test_week6_ablation_execution_guard.py`. Code đã chỉnh gồm `scripts/run_week6_ablation.py` (fail-closed), `scripts/benchmark_multicamera_scientific.py` (RTSP status và đầu ra an toàn), `scripts/extract_week6_error_cases.py` (provenance và status không xác minh), cùng các test `tests/test_scientific_validation_integrity.py`, `tests/test_week6_infrastructure.py` và `tests/test_video_audit_v2.py`.

## 11. Liêm chính nghiên cứu

So sánh **244/244 SHA-256** khớp, gồm Ground Truth, worksheet, manifest, checkpoint, OP và báo cáo lịch sử. Git diff chỉ có thay đổi code đã xác định và tệp mới, index rỗng, HEAD/branch giữ nguyên. Không chạy Phase 3, không thực hiện thao tác Git đổi lịch sử, không ghi đè artifact nghiên cứu. [Kiểm tra cuối](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_integrity_check.json)

## 12. Hạn chế

Các clip Forensics xác minh đúng timeline bản pin, chưa có nguồn bố mẹ và ánh xạ cắt. FAR Validation chưa có giờ admissible, các số Tuần 4 áp dụng phạm vi lịch sử riêng. Pilot MT4 chỉ một seed. Bench local file kéo frame tối đa qua các worker, không đo live RTSP/real-time dropping, ROI theo camera, render dashboard, ghi DB hay gửi ảnh. Thông số GPU utilization/RAM/VRAM là snapshot hoặc peak PyTorch, không phải trace toàn bộ hệ thống. Chưa so backend tăng tốc do thiếu runtime. Test multiprocessing Windows cần môi trường cho phép tạo named pipe.

## 13. Các quyết định cần người phụ trách

1. Xác nhận nguồn Annotator 01 đã xem và hệ thời gian của POS_07/POS_08. Sau đó chấm mù đủ 5 mục và phân xử.
2. Xác nhận nguồn SHA chính thức cho Cohort 12, hoàn tất review và giải quyết HOLD 44/45. Phê duyệt cách loại VN_NEG_48 và tập âm tính độc lập đạt ≥18.000 s. Hook gate hiện hardcode 13 ID và VN_NEG_48 trái điều kiện. Cần chứng nhận đã duyệt membership và khả năng tái kiểm trước khi gate có thể PASS khoa học.
3. Xác minh checkpoint/PTS và nhãn của catalog ứng viên, rồi xét case đầy đủ. Chốt phạm vi temporal variants, khóa OP theo quy trình đã duyệt và phê duyệt Phase 3 riêng sau gate PASS.
4. Cấp wheel/runtime cô lập được duyệt cho export, và nguồn staging/credential được duyệt để đo RTSP, gửi ảnh và soak.

## 14. Sẵn sàng Tuần 7

`PARTIAL`. Đã rà các phụ thuộc, chưa đủ dữ liệu live RTSP/MediaMTX và chưa xác minh Telegram, email, Docker hay soak 2 giờ. [Readiness Tuần 7](FIREWATCH_WEEK7_READINESS_REPORT.md)

## 15. Ma trận nghiệm thu và bước tiếp theo

| Hạng mục | Mục tiêu | Kết quả | Bằng chứng | Status | Blocker và việc tiếp theo |
|---|---|---|---|---|---|
| A / Preflight | Đúng baseline, snapshot | SHA cbb0ad36, 244 fingerprint | [Snapshot](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_preflight_snapshot.json) | PASS | Giữ HEAD và theo dõi diff |
| B / Forensics | Đối soát 5 mục | 3 offset ngoài biên, 0 đồng thuận | [Timestamp](FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md) | PENDING_HUMAN_CONFIRMATION | Xác nhận timeline nguồn và chấm độc lập |
| C / MT4 | +5 VN, −≤2 D-Fire | Replayed +1,58 / −3,05 điểm | [MT4](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_mt4_dependency.json) | FAIL | Pilot seed42 dưới ngưỡng, cần protocol bổ sung trước thực nghiệm tiếp |
| D / Temporal ablation | Đo event trên Val đã duyệt | 0 run đo mới | [Ablation](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_ablation_results.csv) | NOT_RUN | Gate và phê duyệt Phase 3 |
| E / Export | Graph, load và parity | PyTorch sanity, 0 export target | [Export](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_export_manifest.json) | BLOCKED | Wheel/runtime được cấp |
| F / Benchmark | Đo 1/2/4 luồng, per-stream | 24 lượt, 48 dòng per-stream. GPU 4 luồng chậm nhất mean 5,05 FPS. | [CSV](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_benchmark_results.csv) | PARTIAL | Cần đo backend được duyệt + live/alerts |
| G / Lỗi | ≥50 lỗi xác minh | 60 ứng viên, 0 verified | [Catalog](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_error_cases.csv) | BLOCKED | SHA checkpoint không khớp và chờ semantic review |
| H / Regression | Test an toàn, sửa đúng phạm vi | Suite rộng còn 3 fail, kiểm lại 44/44 đạt | [Test](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/WEEK6_REGRESSION_TEST_REPORT.md) | PARTIAL | Làm rõ Windows named pipe và ffprobe |
| I / Reproducibility | Ghi command, fingerprint, exit code, raw | Artifact run và integrity ledger | [Manifest](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/WEEK6_REPRODUCIBILITY_MANIFEST.json) | PASS | Dùng run ID riêng khi đo lại |
| J / Nghiệm thu | Hoàn thành mục tiêu Tuần 6 | Đo kỹ thuật local, các ngưỡng khoa học còn chặn | Báo cáo này | PARTIAL | Thực hiện các mục HUMAN REQUIRED trước khi mở Phase 3 |
