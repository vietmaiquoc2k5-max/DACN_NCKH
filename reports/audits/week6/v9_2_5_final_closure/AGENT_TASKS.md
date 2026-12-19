# Công việc kỹ thuật và đầu vào cần thiết

- Đã đối chiếu kho bbox chỉ đọc, kiểm tra pin ảnh/nhãn và lập triage 149 ảnh cùng inventory 27 Test. Tận dụng manifest V9.1; giữ nguyên dataset và quyết định reviewer.
- Sau khi được phê duyệt nguồn mới, kiểm tra SHA-256, continuity PTS, EOF, trùng nguồn và đối chiếu chữ ký trước khi tính hợp các interval hợp lệ; chỉ chạy Gate trên đầu vào có provenance.
- Có thể tái lập benchmark kỹ thuật độc lập trên runtime phù hợp khi được cấp phần cứng và checkpoint đã xác định. So sánh export/parity theo ngưỡng đã chốt và ghi tốc độ từng stream, drop, p50/p95. Benchmark khoa học và lựa chọn operating point tiếp tục phụ thuộc Gate.
- Lập hồ sơ người phê duyệt cho split, replay và Test; xác minh lineage từ manifest đến loader/checkpoint. Chỉ materialize hoặc huấn luyện khi được cho phép rõ ràng.
- Sau khi có Gate receipt đủ điều kiện và phê duyệt, chạy ablation Validation và đánh giá FAR, Recall, Delay trên paired coverage. Lưu logs, exit code, source/config/checkpoint hash và raw receipts.
- Với M0, tiếp tục chuẩn hóa bằng chứng provenance và PTS, chuẩn bị A/B mù. Quyết định nhãn và phân xử thuộc reviewer.
