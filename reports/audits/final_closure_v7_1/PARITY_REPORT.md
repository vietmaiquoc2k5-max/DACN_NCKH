# Kiểm tra parity và video · V7.1

Nguồn tích hợp `231d26a8a5398d8ab1bb163d8fd4bf8e8bb14230`, run `v71-parity-01`. Đây là kiểm tra kỹ thuật M0, không đánh giá khoa học, không mở Test, không thay đổi cấu hình production. Tất cả đầu ra bên dưới dùng cùng M0 SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`. Đồ thị B1 mới `2f2746737aae6b9e59d5e7012a238884cba2cb5a14fc2ea6cccda1ae1675ad0d` qua onnx.checker. [PARITY.json](PARITY.json) lưu phiên bản, pin video, frame index, tensor SHA, provider options, SHA XML/BIN, raw vector có sai lệch lớn nhất từng mẫu, hộp sau NMS và SHA từng head. [PARITY_ARCHIVE.csv](PARITY_ARCHIVE.csv) định vị các tensor, profile và model ngoài Git theo run trong thư mục .tools của checkout chính.

## Phạm vi và tiêu chí

Hai AVI dương đầu trùng SHA [biên nhận V3](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/2d96ab620cf0a417c5ee8ae928328d849b44223a/reports/audits/week6/final_blocker_closure_v3_20261216T155930Z/raw/native_cpu_export.json). Không tìm thấy negsVideo1.858.avi và negsVideo10.1072.avi trong vùng đọc được. Hai clip âm kiểm tra bổ sung VN_NEG_08 và VN_NEG_11 tạo bộ mới, không thay đổi split. Lấy 12 frame cách đều mỗi video. Mẫu 19 giữ cùng video và chỉ số như V3. RTX 3060 Laptop, PyTorch 2.7.1+cu126 và đồ thị mới khác V3 (RTX 4050, PyTorch 2.5.1). Không thể kết luận tái tạo chính xác mức vượt cũ hoặc xác nhận B4 từ phép đo B1.

Giữ nguyên phép so sánh Tuần 6. Letterbox 640 vuông, pad 114, BGR→RGB NCHW FP32 /255. Đầu ra [1,6,8400], xywh, 0 smoke và 1 fire. NMS từng lớp với conf ≥0,35, IoU 0,70, tối đa 25. So với PyTorch CPU FP32 yêu cầu đúng toàn bộ frame và ghép cùng lớp IoU ≥0,99, chênh lệch tối đa trên **mọi** anchor trước NMS ≤0,01 px và ≤0,001 điểm tin cậy. Không bỏ anchor dưới ngưỡng.

| Backend | Khớp sau NMS | Max px | Max score | Theo ngưỡng FP32 |
|---|---:|---:|---:|---|
| OpenVINO 2025.4 CPU FP32 | 48/48 | 0,00555420 | 0,000005782 | PASS |
| ORT 1.20.2 CUDA TF32 EXHAUSTIVE | 48/48 | 8,256958 | 0,003385 | FAIL |
| CUDA TF32 tắt EXHAUSTIVE | 48/48 | 0,01135254 | 0,000003591 | FAIL |
| CUDA TF32 tắt HEURISTIC | 48/48 | 0,01135254 | 0,000003591 | FAIL |
| CUDA TF32 tắt DEFAULT | 48/48 | 0,00878906 | 0,000005692 | PASS |
| PyTorch CUDA FP16, chỉ chẩn đoán | 44/48 | 6,006042 | 0,009770 | FAIL |

OpenVINO thực thi CPU với precision hint f32. CUDA cấm CPU EP fallback, tắt Python fallback và kiểm tra mỗi profile chỉ có CUDAExecutionProvider. DEFAULT sinh cảnh báo `Conv running in Fallback mode. May be very slow` bên trong CUDA EP. Đó là nhánh convolution CUDA, profile không ghi node chạy CPU. Chỉ coi DEFAULT là ứng viên cần benchmark riêng. TensorRT bindings, trtexec và nvinfer DLL không tìm thấy trong môi trường đã kiểm tra. Tên EP không chứng minh có engine native. TensorRT FP16 BLOCKED.

## Cơ chế gây sai lệch

[DFL.json](DFL.json) lưu hai dãy 16 logits cho khoảng cách trên/dưới tại anchor 7998. Tái dựng chiều cao bằng tổng hai kỳ vọng softmax FP64 nhân stride 16. Sai số tái dựng dưới 0,00004 px, các raw head của lần truy vết trùng tuyệt đối với lần đo. Sai lệch đã có ở logits hồi quy trước giải mã và NMS. Đổi thuật toán tích chập cuDNN khi giữ nguyên tensor, graph và no-TF32 làm thay đổi logits. TF32 khuếch đại sai lệch. Không quy được đến một kernel cụ thể của máy cũ.

Mẫu 19 chênh 0,0098876953125 px trên EXHAUSTIVE no-TF32 ở máy này. Mẫu 20 cùng anchor sai 0,0113525390625 px, chiều cao 90,6632080 so với 90,6518555. Điểm tối đa anchor này dưới 0,000001 nên không qua NMS, vẫn bị tính FAIL. DEFAULT giảm sai số mẫu 20 còn 0,00805664 px. V3 chỉ ghi độ lệch cực đại và hộp NMS, thiếu logits để quy kết cùng một anchor. Không công nhận V3 đạt.

## Bốn file có nội dung thực

[VIDEO_FRAMES.csv](VIDEO_FRAMES.csv) và [VIDEO_BENCHMARK.json](VIDEO_BENCHMARK.json), run v71-video-01, 20,072 s kể cả chờ kết quả cuối. Bốn decoder đọc tuần tự song song, khởi động 8 frame mỗi luồng. Mỗi luồng chờ kết quả trước khi đọc tiếp, không ép theo đồng hồ camera. Dùng SharedFireSmokeDetector trên GPU với imgsz 640, conf 0,35, IoU 0,70, batch tối đa 4. Soak RTSP đồng thời chia sẻ tài nguyên. [DTYPE.json](DTYPE.json) xác nhận bằng forward hook riêng, wrapper FP32 nhưng đầu vào predictor FP16 CUDA. Trường torch_dtype trong receipt video là tham số wrapper.

| Luồng | Hoàn tất/đọc sau warmup | Frame có hộp | FPS | Queue+lock p50/p95 ms | Đọc xong→kết quả p50/p95 ms |
|---|---:|---:|---:|---:|---:|
| posVideo1 |189/189|134|9,416|31,82/84,77|84,43/201,85|
| posVideo10 |189/189|189|9,416|31,97/84,79|84,71/202,06|
| VN_NEG_08 |189/189|0|9,416|32,79/91,65|69,77/167,98|
| VN_NEG_11 |189/189|0|9,416|34,95/97,14|71,62/177,52|

37,664 FPS tổng dưới tải đồng thời. Không luồng nào đạt 15 FPS. 756/756 yêu cầu hoàn thành, không có rate limit hay ghi đè hàng đợi ở harness này. Không suy ra coverage camera live. CPU tiến trình trung bình 110,33% theo psutil (100% một lõi), RSS đỉnh 2 106 118 144 byte. GPU toàn máy trung bình 39,82%, VRAM toàn máy đỉnh 845 MiB. Không có trình duyệt, tracker, cảnh báo hay xác minh sự kiện trong phép đo này. Display FPS và browser latency không áp dụng. Hộp dự đoán không chứng minh cháy hoặc FAR.

## Tái lập

Chạy PowerShell từ worktree, Python 3.11.9, Git checkout chính cách hai cấp. Dùng thư mục đầu ra mới. Bản đo cài dependency cô lập bằng pip sau khi sandbox từ chối kết nối (exit 1), lần được cấp quyền exit 0. OpenVINO báo không ghi được thư mục telemetry, không cản thực thi CPU. Bốn script đều exit 0, mã này xác nhận harness chạy xong, từng cấu hình có kết luận riêng trong bảng.

```powershell
python -m pip install --target ../v71-native --no-deps openvino==2025.4.0 onnxruntime-gpu==1.20.2 openvino-telemetry --disable-pip-version-check
$d='D:/workspace/DACN_NCKH_week8_rc/temp_pytest'; $o='reports/audits/final_closure_v7_1'; $env:PYTHONPATH="$(Resolve-Path ../v71-native);$d/v6_cuda_3643d511;$d/v6_backends_3643d511;$(Resolve-Path ../v7deps);$(Resolve-Path ../v7more)"; $env:YOLO_CONFIG_DIR=(Resolve-Path ../v7yolo).Path; $env:YOLO_AUTOINSTALL="False"; $env:PATH="$d/v6_cuda_3643d511/torch/lib;"+$env:PATH;
../../.venv/Scripts/python.exe "$o/check_parity.py" ../.. ../v71-parity-01
../../.venv/Scripts/python.exe "$o/trace_dfl.py" ../.. ../v71-parity-01
../../.venv/Scripts/python.exe "$o/video_benchmark.py" ../.. ../v71-video-01
../../.venv/Scripts/python.exe "$o/check_dtype.py" ../..
```
