# FireWatch V7.1 · Báo cáo tích hợp

**Kỹ thuật PARTIAL · Scientific Gate BLOCKED · phase_3_eligible=false**

Từ [V7](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/f918eb0eeee177fea0433525fc90c9ecefdf1bb9) trên nhánh `integration/firewatch-final-closure-20261218`. [Ma trận nghiệm thu](FINAL_ACCEPTANCE_MATRIX.csv) gắn từng nhiệm vụ với commit và bằng chứng. [Các điều kiện còn thiếu](REMAINING_BLOCKERS.md) phân biệt phần cần con người với giới hạn kỹ thuật.

## Kết quả kiểm chứng

1. [Đối chiếu](RECONCILIATION.md) kiểm tra 181 tham chiếu khác SHA checkout và 8.743 tham chiếu ngoài. Khớp byte không chứng minh run hoặc nguồn. Giữ nguyên hai index fix4-clean và dữ liệu reviewer.
2. [Bảo vệ khoa học](SCIENCE_READINESS.md) chặn đường ghi cũ, tách candidate và yêu cầu bằng chứng EOF. Không sửa GT, OP hoặc split. Không mở huấn luyện hay Phase 3.
3. [Parity](PARITY_REPORT.md) xác định sai lệch số học trước NMS. OpenVINO CPU FP32 và ONNX CUDA DEFAULT tắt TF32 đạt 48/48 trên bộ chẩn đoán batch 1. EXHAUSTIVE vẫn vượt 0,01 px khi tắt TF32. Không đổi tolerance. TensorRT chưa kiểm chứng.
4. [Soak](RUNTIME_COVERAGE_REPORT.md) đạt PASS_STAGING_2H. Bốn RTSP tổng hợp chạy 7.200,140 giây, chậm nhất 22,876 FPS, coverage trung bình 76,88%. Cảnh báo half giảm từ 317.735 dòng xuống 0. [Đo video tệp](VIDEO_BENCHMARK.json) tách riêng. Không quy đổi box thành sự kiện.
5. [Phục hồi RTSP](RTSP_RECOVERY_REPORT.md) thử ba gián đoạn có kiểm soát. [Compose](DOCKER_E2E_REPORT.md) kiểm tra cập nhật hình sau sửa heartbeat, API, mount, SQLite và tái tạo container.
6. [Hồi quy](REGRESSION_REPORT.md) trên nguồn e3a04c7e có 916 pytest đạt, 9 bỏ qua. Unittest chạy 394 lượt gồm 3 bỏ qua. Bốn bài bật riêng đạt. Không cộng các bộ chồng lặp. [Lệnh và mã thoát](COMMANDS_AND_EXIT_CODES.md).

## Nghiên cứu và bàn giao

Snapshot Tuần 6 dc45de4f ghi 0/5 sự kiện dương đồng thuận, 0/13 video âm được chấp nhận và 0/18.000 giây hợp lệ. FAR/giờ và CI 95% chưa xác định. Không kết luận MT3 từ FPS. Pilot không phải kết quả so sánh chính thức. [Hàng đợi](HUMAN_REVIEW_QUEUE.csv) chỉ dành cho điều phối viên.

[Báo cáo 7 trang](../../../deliverables/week8/FINAL_SCIENTIFIC_REPORT.pdf) · [IEEE 6 trang](../../../deliverables/week8/IEEE_MANUSCRIPT.pdf) · [12 slide](../../../deliverables/week8/DEFENSE_PRESENTATION.pptx). Đã đọc lại PDF, kiểm tra số trang và tham chiếu chưa giải quyết, mở lại PPTX bằng python-pptx. Chưa xác minh hiển thị PowerPoint trên máy trình chiếu.

[Chỉ mục GitHub](GITHUB_EVIDENCE_INDEX.json) và [SHA-256](ARTIFACT_SHA256SUMS.txt) dùng byte Git trước chuyển đổi CRLF. Chỉ mục loại chính nó và tệp checksum. Checksum loại chính nó. Xem CI theo đúng SHA trên [Actions](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions?query=branch%3Aintegration%2Ffirewatch-final-closure-20261218).
