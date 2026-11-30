# Model card — checkpoint demo FireWatch

**Mục đích.** Detector khói/lửa chạy thử trên camera RGB và file được duyệt. Hộp và confidence đi vào pipeline xác nhận sự kiện. Không dùng để tự động điều khiển chữa cháy hoặc thay quy trình PCCC.

**Định danh.** Điểm vào dashboard ở HEAD 0275afeb dùng `best.pt`. Xem SHA-256 thực đo ở [readiness](validation/SKILL_READINESS_REPORT.md). Các phép đo lịch sử dùng checkpoint theo từng receipt. Không gộp mô hình demo, M0 và Strategy C khi chưa đối chiếu hash. Xác nhận thứ tự smoke/fire từ metadata trước khi cung cấp mô hình. Bản này không xác nhận được lineage huấn luyện đầy đủ của checkpoint demo.

**Đánh giá.** Tách score cấp ảnh và cấp sự kiện. Kết quả MT2 và MT4 theo [E04/E05/E08](EVIDENCE_REGISTRY.md). Kết quả MT3 chỉ ở OP provisional. Giới hạn gồm domain shift, ánh sáng chói, hơi nước, phản chiếu, che khuất, thiếu mẫu và biến động độ trễ theo backend hoặc số luồng.

**Phân phối.** Chỉ phát hành checkpoint, ảnh cảnh báo và metadata khi đã kiểm nguồn, quyền và băm. Ghi checkpoint SHA, input size, backend, phiên bản thư viện và mapping lớp khi chạy.

| Tệp gốc cục bộ | SHA-256 | Phạm vi |
|---|---|---|
| best.pt | `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` | Demo tại baseline |
| yolo26n.pt | `9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef` | Provenance và quyền cần đối chiếu |
| yolov8n.pt | `f59b3d833e2ff32e194b5bb8e08d211dc7c5bdf144b90d2c8412c47ccfc83b36` | Provenance và quyền cần đối chiếu |

Cả ba tệp có tên trong cây ứng viên. SHA-256 trên là tệp cục bộ, chưa dùng để chứng nhận giấy phép của bất kỳ trọng số nào. Metadata dependency cục bộ ghi Ultralytics 8.4.198 AGPL-3.0, Streamlit 1.66.1 và OpenCV 5.0.0.93 Apache 2.0; torch và NumPy có nhiều giấy phép cấu phần. Duyệt bộ license/NOTICE và phạm vi phân phối trước khi đưa runtime hoặc weights vào gói phát hành.
