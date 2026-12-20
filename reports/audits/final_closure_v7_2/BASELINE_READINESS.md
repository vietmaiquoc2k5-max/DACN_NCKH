# MT2 và MT4

|Đối tượng|Đường chạy|Bằng chứng và giới hạn|
|---|---|---|
|B1|baselines/baseline_b1.py, evaluate_b1.py|Luật màu + MOG2 theo thứ tự, reset giữa video. test_b1_motion đạt trong TARGET.log. Cần chuỗi validation hợp lệ.|
|B2|baselines/train_b2.py, evaluate_b2.py|MobileNetV3, chọn trên validation, kiểm permit. [Preflight Tuần 6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/fa705cf668b3f19a3c9e6c6eac4bf6a4c7787153/reports/audits/week6/v12_7_production_execution/WEEK6_V12_7_PRODUCTION_EXECUTION_REPORT.md) xác minh 9.037 train và 1.793 val cùng forward tổng hợp. Chưa merge bản hỗ trợ hai layout. Báo cáo mức ảnh riêng.|
|YOLOv8n/s, YOLO11n/s|scripts/train_benchmarks.py, evaluate_benchmarks.py|Có 4 cấu hình. [Tìm checkpoint](RUN_SEARCH.csv) thấy v8n 42/123/456 và 11n 123/456 trong các thư mục đã quét. Các bản sao không tăng số run độc lập.|
|R18|scripts/rtdetr_r18.py|[Đã kiểm tra trọng số và fixture](RTDETR_R18_READINESS.md). Chưa duyệt giao thức.|
|Full, freeze, freeze + replay|scripts/run_week5_domain_adaptation.py, src/domain_adaptation/contracts.py|Cùng M0 f3631798…, khóa gradient và BN backbone, kiểm optimizer, neck/head và resume bằng fixture. Kiểm chứng trainer thật của Tuần 6 tách nhánh.|

Dùng [ma trận V7.1](../final_closure_v7_1/TRAINING_EXECUTION_MATRIX.csv) cho seed và các khóa cũ, thay trạng thái công cụ R18 theo hồ sơ này. RUN_SEARCH chỉ tìm best.pt có tên run tương ứng và tệp liền kề. M0 có args.yaml và results.csv. Hai best seed42 full và freeze có SHA lần lượt 0a670b35… và 280511cd…. Thiếu ràng buộc với commit, bộ dữ liệu và quyền. Không tìm thấy strategy_c_best.pt tại máy. Hash trong week6_protocol.yaml 356a288f… chưa đủ để xác nhận nguồn hoặc chọn người thắng. Không gắn nhãn VERIFIED_PROVENANCE cho pilot.

Hai định nghĩa replay tồn tại. Runner so sánh dùng ceil(N_VN/4) ảnh train D-Fire không hoàn lại, gần 20% hỗn hợp. prepare_replay_data.py cũ lấy round(0,20 × N_DFire). Không dùng hai đầu ra thay thế nhau. Cần ghim mẫu số, số lượng, seed và hash membership trong permit. Không sửa membership hiện có.
