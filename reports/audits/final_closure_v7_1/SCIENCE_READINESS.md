# Bảo vệ ghi, huấn luyện và đối chiếu hồ sơ V7.1

**BLOCKED** cho nghiệm thu khoa học. Không huấn luyện, không chạy Phase 3, không mở Test, không ghi vào nhãn, manifest, OP hay checkpoint thật.

## Task 2

V7 đã bỏ ghi trực tiếp trong update_negative_manifest nhưng vẫn trả cohort từ manifest cũ hoặc quét lại khi lỗi. Không tìm thấy caller Python khác trong cây tích hợp. Nay gọi trực tiếp bị từ chối cả khi thiếu file, JSON lỗi hoặc JSON hợp lệ. Đóng các lệnh cũ register_negative_videos, update_negative_manifest_full_sha256, sync_week4_metrics, export_locked_test_evaluation và reconcile_scientific_operating_point. Benchmark Week 4 chuyển kết quả sang thư mục chẩn đoán riêng. Script GT chỉ tạo candidate mới ở thư mục được chỉ định. Kiểm tra tĩnh theo đường dẫn canonical và tên hàm, kiểm thử import, CLI và gọi trực tiếp. Không chứng minh mọi trình ghi tệp tùy ý bên ngoài các entry point đã kiểm tra.

## Task 7

Đối chiếu bảng TRAINING_EXECUTION_MATRIX.csv với manifest V7 qua config_sha256. Checkpoint detector là SHA lịch sử khớp tên run, chưa xác nhận đủ lineage. Các hàng DA ghi SHA M0. Không suy ra khả năng sử dụng từ việc có tệp. RT-DETR-R18 chưa có bộ huấn luyện hay nguồn trọng số được xác nhận. L là cấu hình bổ sung. Dry-run detector chỉ kiểm tra cấu hình. Không dùng kết quả dry-run để xác nhận có đủ dữ liệu.

B1 dùng MOG2 theo từng chuỗi frame đánh số và đặt lại trạng thái khi đổi video. Số liệu là cấp frame. B2 bỏ chọn checkpoint trên Test, dùng val, bắt buộc có checkpoint khi đánh giá. Detector chỉ đánh giá val, không dùng cache theo thời gian sửa đổi. Dữ liệu chính thức còn cần xác nhận quyền, nguồn, split theo video, đối soát nhãn và các cặp gần trùng.

Tích hợp permit từ Tuần 6, bổ sung dấu vân tay cặp ảnh và nhãn train/val cho B2 và detector. FIREWATCH_TRAINING_PERMIT và FIREWATCH_TRAINING_PERMIT_SHA256 do người vận hành cung cấp ngoài Git. Không có cấp phép tự động. Permit kiểm tra thời hạn, operation, đường dẫn đích, resume, tham số, SHA đầu vào. Đây là kiểm tra phạm vi với môi trường người vận hành tin cậy. Chưa kiểm chứng quy trình cấp phép thật. Cần môi trường dữ liệu bất biến và phân tách quyền khi triển khai.

## Task 8

[Đợt đối chiếu sau soak](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/dc45de4fe175e600ce25c613f561df0e184d0e76/reports/audits/week6/scientific_technical_closure/) bổ sung bb707205 và dc45de4f vào ma trận theo thứ tự thời gian. Các commit trước giữ HEAD tại lần đọc đầu. Nhóm D-Fire đạt 95/95 CONFIRM tại snapshot mới. Đã loại toàn bộ 40 mục từng chờ tại 67769c2f khỏi hàng đợi. Nhóm hình học 149 chỉ mở sau quyết định riêng, 27 Test vẫn khóa.

[Hàng đợi](HUMAN_REVIEW_QUEUE.csv) có 270 dòng điều phối. Năm bản khóa trên AVI cần xác định nguồn chuẩn, không tự quy đổi thời gian sang MP4. Trong 13 video âm có 8 NORMAL_EOF với 1.197,36 giây kỹ thuật, 4 NEEDS_REVIEW và một lỗi giải mã. Chưa có giây đủ điều kiện. Dùng BLIND_VIDEO_ROUTING.csv cho reviewer sau phê duyệt nguồn. Chỉ điều phối viên xem bất đồng và đối chiếu revision trước khi giao phần thiếu. Không dùng Test để điều chỉnh mô hình.

### Lịch sử trước lần đối chiếu cuối

Các đường dẫn Tuần 6 trong HUMAN_REVIEW_QUEUE.csv đọc tại [2b206a7d](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/2b206a7d8145fe1b71c72969aede12382bc1f75d/reports/audits/week6). Không xem bảng điều phối là phiếu mù vì chứa trạng thái và lớp. Chỉ điều phối viên đối chiếu revision mới nhất trong Studio trước khi cấp phiếu mù riêng. Không phân công lại phần đã có receipt hợp lệ.

- Receipt targeted_evidence_closure_v9_2_20261218/SCIENTIFIC_GATE_RECEIPT.json có 0/5 sự kiện đồng thuận, 0/13 video âm được chấp nhận, 0 giờ hợp lệ. Năm sự kiện thuộc bốn video. Đối chiếu POSITIVE_BLIND_REVIEW_QUEUE.csv và TARGETED_REVIEW_QUEUE.csv trong controlled_remediation_v9_20261218T085833Z. Tạm giữ phân công dương tới khi xác minh A06 và tính độc lập. Âm tính giữ revision đã khóa, xử lý bất đồng qua người phân xử, riêng VN_NEG_48 vẫn bị loại.
- Receipt final_blocker_closure_v6_20261217T093711Z/PTS_RECONCILIATION_STATUS.csv ghi 38 ca HOLD. Nhóm catalog_pts14 khớp ID và SHA nguồn trong V7 PTS_REPLAY.csv. Thêm 24 ca HOLD và 22 ca cần đối chiếu ngữ cảnh, tổng 60 ca riêng biệt. Không tự xác nhận lỗi.
- Kiểm tra SHA manifest bản xuất BBox riêng khớp a033eb8144b71683466316ac01dbc6b17108f13b10f6474f697995acd600543b và SHA approved_annotations.jsonl khớp 4630b81d77b4928cc303de82c7053d39cc15267a84307a7a668cd667746d998b. Có một định danh duyệt trên 1.919 dòng này. VN10_proposal lấy 192 ảnh đầu tiên sau khi sắp tăng theo SHA256 của chuỗi ASCII ghép SHA manifest với image_sha256, làm tròn lên 10%. Đây là mẫu đề xuất chỉ trên bản xuất đã duyệt. Dữ liệu split, đánh giá Test và trạng thái training không đổi. Không công bố nhãn hoặc danh tính. Không thể kết luận chưa có duyệt chéo ở hệ thống khác.
- D-Fire V9.2.4 tại dfire_review_hotfix_v9_2_4/EXECUTIVE_REPORT.md xác nhận 55 ảnh đã duyệt, 40 ảnh còn chờ tại lúc lập báo cáo. Không cộng vào hàng đợi VN. Chưa đối chiếu được kho riêng bị hạn chế truy cập. Cơ sở Studio cục bộ week4_private_human_review sửa lần cuối ngày 16/11, không dùng để thay dữ liệu tháng 12.

## Kiểm thử

Windows Python 3.11.9. Chạy trên worktree đang tích hợp trước commit khoa học. Xem SCIENCE_TESTS.log. Exit 0, 101 passed, 3 skipped do thiếu dữ liệu trong worktree, 40 subtests passed. Fixture chỉ kiểm tra kỹ thuật.

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONPATH=(Resolve-Path ../v7deps).Path
../../.venv/Scripts/python.exe -m pytest -q -rs --tb=short tests/test_v71_science.py tests/test_final_scientific_guards.py tests/test_b1_motion.py tests/test_domain_adaptation.py tests/test_week5_comparison.py tests/test_week4_event_eval.py
```
