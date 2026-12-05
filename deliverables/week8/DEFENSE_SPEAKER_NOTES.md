# Ghi chú thuyết trình FireWatch

| Slide | Ý chính trình bày | Nguồn đối chiếu |
|---|---|---|
| 1 · FireWatch | Nêu bài toán hỗ trợ người trực camera và phạm vi kết quả PARTIAL. | E01 · Đề cương gốc |
| 2 · Từ frame đến sự kiện | Theo luồng RTSP, webcam hoặc file đến detector, ByteTrack, xác nhận theo thời gian, rồi tới sự kiện. Giải thích mAP theo frame và Event Recall theo sự kiện đã khớp GT. | E07 · web_app.py và camera manager |
| 3 · Dữ liệu và Ground Truth | Phân biệt 3.121 dòng manifest trên 143 ID video, 1.361 cờ review ở bảng riêng và 0 giờ hợp lệ trong cohort của gate. Cờ review chưa chứng minh kiểm chéo 10% hoặc quyền phát hành. | E01–E03 · split_manifest.csv, review_status.csv, validation_gate_result.json |
| 4 · So sánh detector | Trình bày mean ± SD mẫu từ cache D-Fire test lịch sử. YOLOv8n có 3 seed, YOLO11n có 2 seed. B1 dùng màu/chuyển động, B2 là MobileNetV3 cấp frame. Giữ kết quả baseline theo giao thức riêng của từng báo cáo. | E08 · docs/benchmark_eval_cache.json và báo cáo B1/B2 |
| 5 · Xác nhận theo thời gian | Gắn mức giảm FAR 57,39% với exposure lịch sử 7,2026 giờ. Phân biệt CI của FAR với mức giảm FAR, và Event Recall với video recall. Exposure hợp lệ của gate bằng 0 nên FAR chính thức chưa xác định. | E02–E03 · validation_gate_result.json, operating_point.json |
| 6 · Thích nghi miền | Đọc ba cặp delta theo điểm phần trăm mAP50. Nhấn mạnh replay tăng 1,58 điểm VN và giảm 3,05 điểm D-Fire, dưới cả hai tiêu chí đồng thời của MT4. Kết quả thuộc một seed và lineage còn thiếu bằng chứng. | E05 · comparison.csv |
| 7 · Benchmark 4 RTSP | Đọc FPS xử lý của luồng chậm nhất mỗi lượt. Nguồn 30 FPS và 15 FPS là hai cấu hình khác nhau. Ba lượt mỗi tải, khoảng 60 giây đo sau 30 giây warm-up. CUDA FP16 và ONNX Runtime CPU có receipt riêng. | E20 · CLOSURE_BENCHMARK_RESULTS.csv, bench_gpu_final/receipt.json, bench_onnx-cpu_final/receipt.json |
| 8 · Soak test staging | Soak 7.200,384 giây, luồng chậm nhất đạt 21,036 FPS. Phân biệt frame drop trong pipeline với discard do MediaMTX slow-reader. End-to-end p95 47 ms là số lấy mẫu trong staging. Biên nhận Git gắn kết quả với runtime cd404ea4. | E20 · soak_7200/receipt.json, CLOSURE_RAW_ARTIFACT_HASHES.json |
| 9 · Tổng hợp MT1–MT5 | Nêu từng trạng thái. Docker chưa xác minh. Telegram DEFERRED_BY_USER và tiêu chí ảnh tới điện thoại ≤5 giây chưa nghiệm thu. | E01–E05, E08, E20 và FINAL_RELEASE_GATE.json |
| 10 · Demo | Dùng footage được duyệt và ghi rõ nguồn giả lập nếu có. Ghi lại Connect, 1/4/9, xác nhận sự kiện, lịch sử và Disconnect. Video cần dài 180–300 giây. | DEMO_VIDEO_PLAN.md |
| 11 · Kết luận và bàn giao | Chốt các việc thực sự còn mở cho nội bộ và đề cương. Khi được hỏi về test hồi quy, trích receipt đúng SHA và ghi rõ phạm vi đã chạy, skip và deselect. | SUPERVISOR_ACCEPTANCE.md, FINAL_RELEASE_GATE.json, CLOSURE_INTEGRATION_RECEIPT.json |

**Câu hỏi dự kiến**

- **Tại sao FAR chính thức chưa xác định?** Cohort hiện có 0 giờ âm tính hợp lệ. Số 58,4511/giờ thuộc kết quả lịch sử provisional.
- **Tại sao GPU cho FPS khác nhau giữa hai nguồn?** Mỗi tải có số lần xử lý thực tế riêng. Luồng chậm nhất ở nguồn 15 FPS đạt 12,85–12,87 FPS, trong khi ở nguồn 30 FPS đạt 20,74–20,97 FPS.
- **Có thể dùng replay pilot làm kết quả cuối?** Pilot có một seed và chưa đạt hai ngưỡng đồng thời. Nghiệm thu cần lineage, tập độc lập và giao thức đã duyệt.
