# Kết quả triển khai FireWatch Tuần 6 V3

Baseline `7299b3cb385d13e2dcef2536f547f210e6da5bce` trên `week6/technical-closure-20261208`. GitHub khớp HEAD. Không có commit sau bản bàn giao audit tại lúc bắt đầu. Code kiểm thử là working tree có thay đổi, ghi SHA theo file trong [test source fingerprint](raw/final_test_source.json).

| Nhóm | Thay đổi và bằng chứng |
|---|---|
| Positive Phase 1 | Đọc SQLite immutable khi WAL vắng và kiểm SHA bốn AVI. Cả năm event có draft theo video nhưng chưa có onset/offset, submission độc lập hoặc adjudication. Tiến độ người dùng được ghi riêng với trạng thái Ingestion trong receipt. [Positive verification](POSITIVE_REVIEW_VERIFICATION.json) |
| P0 scientific integrity | Ngừng các đường legacy ghi canonical GT, manifest, consensus, promotion và Test theo mặc định. Ablation legacy chỉ phát báo cáo diagnostic trong thư mục mới và không chọn winner. Tách diagnostic FAR theo inferred duration khỏi scientific FAR. Event evaluator từ chối scope trùng, exposure không hữu hạn và để mức giảm FAR là undefined khi baseline bằng 0. Week 6 vẫn yêu cầu trusted permit. |
| Negative và day/night | Hàng đợi 13 video, danh sách 104 ứng viên cùng SHA và snapshot split, proposal phê duyệt, mẫu ghi interval và nhãn ánh sáng chờ reviewer. [Quickstart](NEGATIVE_REVIEW_QUICKSTART.md) |
| Model và native export | Xác minh SHA checkpoint M0, chạy export và parity B1/B4 ONNX Runtime CPU và OpenVINO CPU. Model bytes ở thư mục tạm riêng. Split lineage và training source đầy đủ vẫn chưa xác minh. [Checkpoint](CHECKPOINT_MANIFEST.json) · [Export](EXPORT_MANIFEST.json) |
| Hiệu năng | Đo CPU hai cấu hình 11/8 threads trên cùng workload, mỗi cấu hình 3 × 60 s. Cả hai dưới mục tiêu. CUDA strict đạt 48/48 sau NMS nhưng vượt tolerance tọa độ, replay strict dừng trước khi chạy. [CPU](CPU_BENCHMARK_REPORT.md) · [CUDA](CUDA_PARITY_REPORT.md) |
| M0 catalog | Local manifest khớp checksum lịch sử. 60/60 source/ảnh khớp, 0 lỗi verified. Phân biệt 14 mismatch được nêu và 38 V5 HOLD. Thêm CLI đọc case, đối chiếu checksum và mở ngữ cảnh video; hoàn tất review bằng SOP/validator sẵn có. [Error quickstart](ERROR_REVIEW_QUICKSTART.md) |
| Thực nghiệm | Dry-run cuối ghi 9 kế hoạch. Official selection, lock, Test và full experiment chờ trust và review. [Readiness](EXPERIMENT_READINESS_REPORT.md) |

Gate trước và sau triển khai dựa trên cùng receipt hợp lệ gần nhất. Chưa có receipt mới để validator tích hợp vì local evidence dừng ở draft. Scientific Gate `BLOCKED`, `phase_3_eligible=false`, 0/18.000 giây admissible trong receipt. FAR khoa học UNDEFINED.
