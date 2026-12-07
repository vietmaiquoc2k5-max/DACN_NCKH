# FireWatch · Nghiệm thu Tuần 6 sau finalization sprint

**WEEK6_PARTIAL – SCIENTIFIC_ACCEPTANCE_BLOCKED.** Ngày 30/11/2026 (UTC+7). Chuẩn là [đề cương NCKH](../../../DeCuong_NCKH_PhatHienChay_Camera.docx). Sprint tái lập export, parity và hiệu năng bốn AVI, chuẩn bị dữ liệu để người duyệt quyết định và giữ Validation Gate **BLOCKED**, `phase_3_eligible=false`, OP **PROVISIONAL/UNLOCKED**. Chưa chạy Phase 3, MT3 khoa học, Grid Search, tuning OP, Test khoa học hoặc training.

## 1. Snapshot và môi trường

- Repo `D:\DACN_NCKH`, `fix-4`, HEAD `81ba629b061edc80d3743960b33fd9386a4ff9f8`. Remote GitHub `0275afeb5456428fe88ea9ca71021404f7ad8a67`, trùng merge-base và remote-tracking. Ahead/behind **6/0**. Sáu commit local là `49e62b2e`, `93cecfe6`, `73c60ce6`, `cbb0ad36`, `1589253b`, `81ba629b`. [Remote commit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/0275afeb5456428fe88ea9ca71021404f7ad8a67)
- Trước sprint, index và tracked diff trống, hai báo cáo audit untracked có sẵn. Sau sprint, thay đổi tracked chỉ ở [runner ablation](../../../scripts/run_week6_ablation.py) và [test guard](../../../tests/test_week6_ablation_execution_guard.py). Index trống. Run mới ở `runs/week6_finalization/week6_final_20261130_113259_308_81ba629b`. SHA của input bảo vệ và artifact nằm trong manifest. Brief nhắc `FIREWATCH_WEEK6_FINAL_COMPLETION_REPORT.md`, path đó vắng. Đã đối chiếu [audit gần nhất](../PROJECT_PROGRESS_AND_WEEK6_ACCEPTANCE_AUDIT.md), [báo cáo nghiệm thu hiện có](../../../FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md) và log gốc.
- Windows build 26300, `.venv\Scripts\python.exe` 3.10.11 x64, Ryzen 5 7535HS (6C/12T), RAM 15,31 GiB, đĩa trống 5,45 GiB tại preflight. RTX 4050 Laptop 6.141 MiB, SM 8.9, driver 617.42, CUDA PyTorch 12.1. PyTorch 2.5.1+cu121, Ultralytics 8.4.190, OpenCV 5.0.0.93, pytest 9.2.0. Package cô lập ONNX 1.17.0, ORT 1.20.1, OpenVINO 2024.6. [Environment](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/environment.json) · [ABI smoke](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/runtime_smoke.json)

## 2. MT1–MT5 và 10 tiêu chí

| Mục tiêu | Kết luận |
| --- | --- |
| MT1 | **PARTIAL.** Gate 0/5 positive consensus, 0/13 negative verified, 0/18.000 s FAR exposure. Còn 2.547 SHA trùng Train–Val vật lý, 26 SHA lệch handoff và lineage nhãn tay VN chưa đủ. [Audit dữ liệu](../../../runs/week6_master_completion/master_20261129_cbb0ad36/04_FIREWATCH_DATASET_COMPLETION_REPORT.md) · [Gate](../../../runs/audits/week6/validation_gate_result.json) |
| MT2 | **PARTIAL.** Hai detector có checkpoint và log, YOLOv8n và YOLO11n, mục tiêu ≥4. B1/B2 có báo cáo lịch sử. [Bằng chứng MT2](../../../runs/week6_master_completion/master_20261129_cbb0ad36/MT2_MODEL_EVIDENCE.md) |
| MT3 | **VERIFIED kỹ thuật, BLOCKED khoa học.** Logic temporal và guard được chạy trên fixture. Chưa đủ Gate/dataset để so baseline với temporal, giữ OP provisional. [Gói ablation](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/ABLATION_EXECUTION_PACKAGE.md) |
| MT4 | **FAIL ngưỡng pilot**, independent Test **NOT_VERIFIED**. Kiểm trực tiếp tensor, checkpoint và replay ở mục 6. |
| MT5 | **PARTIAL.** Runtime B4 CPU và OpenVINO B1 đã chạy. Hai ngưỡng FPS đạt trên bốn AVI theo phép đo mới. TensorRT, RTSP thật, ảnh đến điện thoại và soak còn mở. |

Đếm đúng phạm vi từng dòng như audit trước. **1 PASS, 4 PARTIAL, 5 BLOCKED.** BLOCKED ghi lý do không chạy khoa học, không tính thêm một cột vào tổng 10.

| # | Tiêu chí | Trạng thái | Bằng chứng và điều còn thiếu |
| --- | --- | --- | --- |
| 1 | Image size | **BLOCKED / NOT_RUN_GATE_BLOCKED** | 3 config đã kiểm, 416/640/960. Cần Validation đủ chuẩn. [Config](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/ablation_image_size.json) |
| 2 | Confidence | **BLOCKED / NOT_RUN_GATE_BLOCKED** | 3 config 0,25/0,35/0,50. Cần Validation và approval. [Config](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/ablation_confidence.json) |
| 3 | K/N | **BLOCKED / NOT_RUN_GATE_BLOCKED** | 2/8, 3/8, 4/10. Cần runner cấp sự kiện đã duyệt và Gate. [Config](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/ablation_k_n.json) |
| 4 | Day/night | **BLOCKED / NOT_RUN_GATE_BLOCKED** | 2 strata, cần metadata/PTS và đủ exposure cũng như positive count từng nhóm. [Config](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/ablation_day_night.json) |
| 5 | Export | **PARTIAL** | ONNX và OpenVINO export mới PASS. TensorRT BLOCKED_ENVIRONMENT. [Export receipt](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/model_exports.json) · [B1/B2](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/batch_exports.json) |
| 6 | Parity/runtime | **PARTIAL** | ORT và OpenVINO PASS 96/96 frame, 61/61 detection đối chiếu PyTorch. TensorRT parity NOT_RUN. [Parity raw](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/cross_backend_parity.jsonl) |
| 7 | CPU/GPU benchmark | **PASS kỹ thuật trên tệp** | OpenVINO tối ưu 5,623/5,625 FPS/luồng, CUDA FP16 15,64/16,73. [Log](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/performance_retry_console.log) |
| 8 | FPS/latency/queue/drop/tài nguyên | **PARTIAL** | Có model-only và file end-to-end, p50/p95, zero file skips có guard, tài nguyên và độ sâu in-flight. Thiếu RTSP/queue network. [Raw](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/performance_retry.jsonl) |
| 9 | ≥50 lỗi khoa học | **BLOCKED** | 60 reviewable theo nguồn/PTS và archive, 0 reviewed, 0 verified. [Phiếu](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/error_review_form.csv) · [View](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/error_review_view.html) |
| 10 | Tái lập | **PARTIAL** | Có config, hash, output, log, command và hồi quy mới. Dataset khoa học và coverage mọi dependency của suite còn mở. [SHA manifest](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/artifact_manifest.json) |

## 3. Export và parity

M0 là YOLOv8n seed 42 từ [checkpoint D-Fire](../../../runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt), SHA `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`. Hai runtime CPU dùng FP32, ONNX opset 17. Input `images` NCHW B×3×640×640 và output `predictions` B×6×8400, kích thước tĩnh. B4 dùng cả hai backend, OpenVINO B1 cũng inference thật qua bốn request, B2 có export/checker. LetterBox, BGR→RGB, /255, class 0 SMOKE/1 FIRE. Confidence 0,35, NMS IoU 0,70 theo class. Chọn matching cùng class, IoU ≥0,98, chênh confidence ≤0,01. Ngưỡng raw ≤0,1 tọa độ và ≤0,0001 score.

| Backend | Input/frame khớp | Detection khớp | Max abs tọa độ | Max abs score |
| --- | --- | --- | --- | --- |
| ONNX Runtime CPU B4 | 96/96 | 61/61 | 0,005257 | 3,76e−6 |
| OpenVINO CPU B4 | 96/96 | 61/61 | 0,005264 | 5,72e−6 |
| OpenVINO CPU B1 / 4 requests | 96/96 | 61/61 | 0,005264 | 5,72e−6 |

Phép đo AVI có 59 frame detection và 37 frame rỗng. Fixture kỹ thuật riêng xác nhận box 3 px, confidence filter, NMS cùng lớp, giữ hộp khác lớp và đầu ra rỗng. Bốn input synthetic cho sai số ORT–OpenVINO tối đa 0,002060 tọa độ/1,37e−7 score. Không có labeled negative độc lập được chạy. Lượt export đầu exit 1 vì thiếu ABI smoke receipt, chạy lại sau smoke exit 0. [Fail đầu](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/export_console.log) · [Log thành công](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/export_retry_console.log) · [Synthetic parity](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/synthetic_parity.json)

**TensorRT BLOCKED_ENVIRONMENT.** GPU Ada SM 8.9 và driver hiện hữu. Không có Python package TensorRT, SDK/trtexec, CUDA Toolkit/nvcc hoặc DLL runtime được xác nhận. Yêu cầu Windows amd64 SDK tương thích driver/Toolkit, wheel cp310 và runtime/parser DLL. Sau khi cấp runtime, build engine FP16/FP32, deserialize và chạy lại parity cùng input. [NVIDIA Windows ZIP](https://docs.nvidia.com/deeplearning/tensorrt/10.x.x/installing-tensorrt/install-zip.html) · [Ma trận tương thích](https://docs.nvidia.com/deeplearning/tensorrt/10.x.x/getting-started/support-matrix.html)

## 4. Hiệu năng

Cùng M0 và bốn AVI đã pin SHA, 640, decode theo thứ tự, một frame trên mỗi stream mỗi vòng, không pacing. Model-only dùng batch bốn đã chuẩn bị, thời lượng ~3 s sau 12 lần warm-up, báo throughput tổng, có transfer runtime. End-to-end gồm decode, chuẩn hóa, inference, NMS, ByteTrack và temporal verifier với **2 lượt ≥12 s, 12 vòng warm-up/lượt**. Dữ liệu in-flight tối đa bốn, backlog ứng dụng 0, số frame bỏ qua quan sát 0 trên mọi lượt. Reconnect và network drop chỉ được đo khi có RTSP. Bảng báo p50/p95 trung bình giữa các stream cho từng lượt.

| Backend | Model-only FPS tổng | FPS tổng 2 lượt | FPS từng stream / chậm nhất 2 lượt | Latency p50 / p95 (ms) |
| --- | ---: | --- | --- | --- |
| PyTorch CPU FP32 B4 | 13,57 | 13,50 / 13,79 | 3,37 / 3,45 | 275,9 / 351,9 · 272,9 / 346,4 |
| ONNX Runtime CPU FP32 B4 | 18,11 | 16,05 / 16,70 | 4,01 / 4,17 | 233,4 / 287,3 · 231,4 / 240,7 |
| OpenVINO CPU FP32 B4 | 14,95 | 15,65 / 16,24 | 3,91 / 4,06 | 239,5 / 332,2 · 240,9 / 306,0 |
| PyTorch CUDA FP16 B4 | 170,55 | 62,56 / 66,93 | 15,64 / 16,73 | 49,0 / 62,7 · 46,0 / 56,8 |
| OpenVINO CPU FP32 B1 / 4 requests | 25,06 | 22,49 / 22,50 | 5,623 / 5,625 | 165,8 / 197,4 · 165,0 / 202,7 |

Phép đo B4 xác nhận bottleneck CPU trong forward. Đo lại cùng tải với OpenVINO FP32 bốn request song song, 12 thread/4 stream runtime, kiểm parity 96 frame trước khi đo. So OpenVINO B4, lượt chậm nhất tăng từ 3,91 lên 5,62 FPS/luồng. Optimized CPU RSS 1.612 MiB và RAM hệ thống ~79,3–79,4%, CPU hệ thống ~84,6–84,7% sau tải. GPU VRAM snapshot 1.042–1.065 MiB, utilization cuối hai lượt 21%/39%. Raw có số theo stream, thời lượng, 12 warm-up batch và thời gian wall gồm warm-up. Lượt khởi tạo benchmark đầu exit 1 ở đọc metadata wrapper, retry exit 0 toàn bộ. [Benchmark raw](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/performance_retry.jsonl) · [Benchmark runner](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/benchmark_sprint.py) · [Log đầu](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/performance_console.log)

**RTSP localhost và camera thật NOT_RUN.** Không thấy MediaMTX, biến cấu hình nguồn hoặc listener TCP 554/8554 tại preflight. Chưa có video/network queue/drop, one-camera disconnect/reconnect, timeout, worker cleanup trên bốn RTSP trong sprint. [Preflight RTSP](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/rtsp_local_preflight.log)

## 5. Ablation và phân tích lỗi

- Runner ảnh legacy từng gắn event-level `MEASURED` khi GT đủ và xử lý K/N như ảnh mAP. Bản sửa tách trạng thái event, chặn trục không hỗ trợ, khóa resume vào mode/protocol/data YAML/Gate/checkpoint và hash config hiện tại. Hai test hồi quy mới PASS. Dry-run legacy ghi **9 hàng** với số đo null; gói mới kiểm **11 cấu hình** trên 4 trục. Tất cả trạng thái khoa học `NOT_RUN_GATE_BLOCKED`. Runner chuyên biệt cho K/N/ngày-đêm và dataset đã duyệt là phần còn thiếu trước phép đo. [Log config](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/ablation_package.log) · [Gói thực thi](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/ABLATION_EXECUTION_PACKAGE.md)
- **60 ứng viên, 60 reviewable kỹ thuật, 0 human reviewed, 0 verified, 0 rejected/duplicate/invalid hoặc hold** theo audit archive/source. 60/60 archive gắn M0; 60/60 legacy manifest gắn Strategy C. Preview có SHA và giải mã được, provenance frame/checkpoint của ảnh chưa xác minh, dùng nguồn video ở PTS khi review. Đối chiếu 17 source SHA, episode, class, confidence, PTS tick/bounds và packet rank trong receipt. [Summary](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/error_review_summary.json) · [Review view](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/error_review_view.html)

## 6. MT4

| Chiến lược | Seed, config | Thay đổi so M0 | VN Val / D-Fire Val chênh lệch mAP50 |
| --- | --- | --- | --- |
| A Full | 42, 30 epoch, 640, SGD, freeze null | 135/162 state keys backbone thay đổi, 102 key tham số neck/head thay đổi | −0,12 / −4,02 pp |
| B Freeze | 42, 30 epoch, 640, SGD, freeze 10 | 0/162 backbone thay đổi, 102 key neck/head thay đổi | −0,54 / −2,60 pp |
| C Freeze + replay | 42, 30 epoch, 640, SGD, freeze 10 | 0/162 backbone thay đổi, 102 key neck/head thay đổi. 147 D-Fire Train +585 VN Train =20,08% | +1,58 / −3,05 pp |

Kiểm checkpoint A/B/C và SHA, training receipts, config optimizer, và replay membership. Handoff có 61 video Train và 23 Val không trùng ID. Kết quả vẫn là số đo pilot VN Val 201 và D-Fire Val 2.547, với vấn đề 26 SHA handoff. Test VN 630 ảnh không nằm trong manifest pilot. Mốc ≥+5 pp và quên ≤2 pp chưa đạt. Sprint tái lập byte/parameter và integrity, chưa tái chạy mAP khi cần xác nhận corpus. [Tensor audit](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/mt4_tensor_audit.json) · [Receipt](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/mt4_checkpoint_audit.json) · [Verifier](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/mt4_verifier.log) · [Metric gốc](../../../WEEK5_AUDIT_REPORT_REVISED.md)

## 7. Hồi quy

| Lượt | Collection / kết quả | Exit và thời lượng |
| --- | --- | --- |
| Cô lập concurrency trong sandbox | 1 collected, 1 fail WinError 5 | 1, 2,41 s pytest |
| Module annotations trong sandbox | 7 collected, 6 pass, 1 fail cùng lỗi | 1, 11,69 s pytest |
| Tích hợp trước sửa | 73 collected, 73 pass +37 subtests | 0, 29,91 s pytest |
| Guard và recovery sau sửa | 9 collected, 9 pass | 0, 0,90 s pytest |
| Suite trước sửa trong sandbox | 595 collected, 583 pass, 1 fail, 10 skip, 1 deselected, 78 subtests pass | 1, 231,82 s pytest |
| Suite sau sửa trong sandbox | 597 collected, 585 pass, 1 fail, 10 skip, 1 deselected, 78 subtests pass | 1, 240,67 s pytest |
| Suite sau sửa ngoài sandbox | **597 collected, 586 pass, 0 fail, 10 skip, 1 deselected, 0 collection errors, 78 subtests pass** | **0**, 242,27 s pytest / 245,08 s wall |

**Hồi quy PARTIAL về độ phủ.** Lượt ngoài sandbox exit 0 cho tập được chạy. Mỗi lượt full dùng timeout 420 s, đều kết thúc trước hạn. [Suite ngoài sandbox](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/outside_sandbox_full.log) · [Suite trong sandbox](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/post_fix_full.log) · [Targeted trước sửa](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/targeted_integration.log) · [Targeted sau sửa](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/post_fix_targeted.log)

Đã loại đúng một test thực hiện `git checkout` theo ràng buộc Git của sprint. Mười ca phụ thuộc FFprobe được ghi trong log khi thiếu dependency. Không đổi assertion ở ca multiprocessing. Tái lập WinError 5 ngay tại `spawn.Queue()` với CPython `-I`, và ca ứng dụng đó chạy riêng ngoài sandbox **1 passed, exit 0, 3,23 s**. Lỗi phân quyền của lượt bị giới hạn được xác định trước khi code ghi ứng dụng chạy. [Probe](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/standalone_named_pipe.log) · [Lượt cô lập](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/isolated_concurrency.log) · [Tái kiểm ngoài sandbox](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/outside_sandbox_single_receipt.json)

## 8. Tái lập và hồ sơ bàn giao

Từ root chạy wrapper sau để tạo một thư mục sprint mới. Wrapper được kiểm cú pháp, từng stage đã chạy riêng. Dùng đúng venv hiện tại và export deps đã pin.

```powershell
powershell -NoProfile -File ./runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/reproduce_technical.ps1
powershell -NoProfile -File ./runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/reproduce_technical.ps1 -IncludeRegression
.venv/Scripts/python.exe -B runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/prepare_ablation.py
```

- [SHA-256 và dung lượng artifact](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/artifact_manifest.json) gồm hash file ONNX/XML/BIN, scripts, CSV/JSON, log và bảy input bảo vệ. B4 ONNX `35ad5933449bbdb8f3b0d145f7e72fc51402b8e36f1be0772fe4d6c54bbc96ef`. IR XML `00498db2044023786c867465952a85f0c30256b1feb1295554e8d01b3d63ef74`, BIN `1cf35cf36b6b858b9383427069cf9035178e6849bb7d346a7d963265953ae7f4`.
- **Người phụ trách** cần quyết định 5 GT dương, duyệt âm tính và bổ sung đủ 18.000 s, review ≥50 lỗi, chốt corpus/phân tầng và ký protocol/OP. [Hồ sơ bàn giao](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/HUMAN_HANDOFF.md)
- **Môi trường** cần SDK TensorRT, FFprobe, MediaMTX/bốn RTSP thật, vị trí thử an toàn và quyền/credentials gửi email/Telegram. Thiết lập regression dưới tài khoản được phép dùng named pipe. Đo soak 2 giờ và thời gian ảnh đến điện thoại ở staging sau khi có quyền.

**Quyết định:** `WEEK6_PARTIAL – SCIENTIFIC_ACCEPTANCE_BLOCKED`. Kỹ thuật trên file và runtime CPU đã tiến thêm với số đo mới. Nghiệm thu khoa học phụ thuộc các hồ sơ bắt buộc, Gate và dữ liệu độc lập.
