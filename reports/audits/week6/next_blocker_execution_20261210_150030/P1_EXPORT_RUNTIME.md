# P1 · Export và runtime

Run \`20261210_150030\` · commit \`5b81e5e244073f3498a61597c026334592a005cf\`


**MT5 PARTIAL.** Đối chiếu và chạy lại FP32 parity bằng đúng 48 tensor đã ghim từ run V5, so với raw PyTorch CPU đã lưu. SHA M0, input tensor, ONNX, OpenVINO IR, raw bundle, output và node profile tại \`export_artifact_reconciliation.json\` và \`fresh_export_parity.json\`. Input NCHW FP32 \`[1, 3, 640, 640]\`, output \`[1, 6, 8400]\`. Receipt export ghi resize/letterbox, chuẩn hóa và NMS, class 0 smoke/1 fire. Chạy parity dùng cùng quy tắc NMS và mapping. Lượt này dùng tensor đã ghim; đường giải mã và preprocessing live có scope V5.

| Backend | Kiểm tra mới | Bằng chứng |
| --- | --- | --- |
| ONNX Runtime CPU FP32 1.20.1 | VERIFIED · exit 0 | 48/48 frame, 42/42 detections, đối chiếu raw |
| ONNX Runtime CUDA FP32 1.20.2 | VERIFIED · exit 0 | 48/48 frame, 42/42 detections. 8.352 node events đều CUDA. CPU EP xuất hiện trong danh sách phiên, kiểm tra thực thi yêu cầu node CUDA và đặt disable CPU fallback. |
| OpenVINO CPU 2024.6.0 | VERIFIED · exit 0 | 48/48 frame, 42/42 detections, compile CPU với FP32 |
| OpenVINO GPU 2024.6.0 | BLOCKED_ENVIRONMENT · exit 1 | Chỉ tìm thấy CPU. Compile GPU báo context chưa khởi tạo cho device 0. |
| TensorRT qua ORT 1.20.2 | BLOCKED_ENVIRONMENT · exit 3 | EP được liệt kê. Khởi tạo native TensorRT thiếu thư viện. ORT thử retry CPU và cấu hình phiên từ chối, không ghi số inference. |

RTX 4050 Laptop, driver 617.42. Probe venv mặc định exit 1 do thiếu \`onnxruntime\` trong môi trường mặc định của lượt này. Các probe và parity sau dùng thư mục dependency cô lập đã có từ V5/V6, không cài thêm gói. Các lệnh, stdout/stderr và SHA raw log tại \`command_receipts.json\`.

## Benchmark và ngưỡng MT5

Dùng dữ liệu lịch sử V6 tại \`../final_closure_20261210_144000/week6_benchmark_summary.csv\` (SHA-256 \`e033bee260e192a15f3af22017dd427b1e7368942f5bda88c8ad202c0d5a1490\`) và \`week6_performance_blockers.md\` cùng thư mục. CSV lưu model-only, pipeline file và ứng dụng local end-to-end theo backend và từng stream, độc lập với RTSP. Chỉ số gồm repeats, thời lượng, warm-up, FPS chậm nhất, p50/p95, queue, accounting, CPU/GPU và RAM/VRAM khi receipt có trường tương ứng. Dòng chưa đo để trống. Bốn luồng ứng dụng có hai repeat, warm-up 8 frame mỗi stream, mục tiêu 6 giây/repeat. FPS chậm nhất 5,65 CUDA và 1,50 CPU, thấp hơn 15/5 FPS mỗi luồng. Lượt V2 chạy parity và probe, tái sử dụng phép đo hiệu năng file. RTSP thật \`NOT_RUN\`.
