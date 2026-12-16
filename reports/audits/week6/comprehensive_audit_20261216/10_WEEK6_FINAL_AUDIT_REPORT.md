# Báo cáo tổng hợp kiểm toán FireWatch Tuần 6

Thời gian đề cương 19/10–13/12/2026. Tuần 6 từ 23–29/11/2026. Evidence closure tháng 12 được ghi nhận là hậu kỳ. Đề cương DOCX được đọc trực tiếp từ Git và các mục sản phẩm ở đoạn 176–179. Nhánh đầy đủ nhất `week6/technical-closure-20261208`, source `d31cd09d6c241950742b2a9e9d23910af944ac79`. Kết luận **BLOCKED** và **2/14 VERIFIED** trong phạm vi kỹ thuật đã nêu. Các điều kiện Tuần 7–8 như soak và cảnh báo điện thoại được nêu khi liên quan MT5, nằm ngoài số đếm 14.

## Yêu cầu trực tiếp

| ID | Yêu cầu | Kết quả | Mục tiêu | Trạng thái | Bằng chứng | Còn thiếu |
|---|---|---|---|---|---|---|
| W6-01 | Thực nghiệm đầy đủ trên bộ video | Runner và kết quả lịch sử; Phase 3 chưa được cấp quyền | Đủ cấu hình, full-duration và so sánh ghép cặp | BLOCKED | [validation_gate_result.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) | Hoàn tất P0 và measured receipt |
| W6-02 | Ablation kích thước ảnh | Kế hoạch 416/640/960; chưa thấy kết quả khoa học theo protocol | Kết quả từng kích thước trên Val | BLOCKED | [week6_experiment_plan.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/973970918e97cad6ac91d180fb455959601fae67/configs/research/week6_experiment_plan.json) | Chạy sweep sau Gate, lưu log và hash |
| W6-03 | Ablation confidence | Kế hoạch 0.25/0.35/0.50 và Val pilot lịch sử | Kết quả matched scope và khóa OP | PARTIAL | [validation_recall_ablation.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/df4305c2008fd2052dbdad4da67dd97857cfcc9c/runs/benchmarks/week4_scientific/validation_recall_ablation.json) | Hoàn thành sweep trên verified Val và khóa config |
| W6-04 | Ablation k/N | Val pilot 2.266 frame, K2/N8 được chọn từ all-GT | Sweep verified Val với FAR, Recall, Delay | PARTIAL | [validation_recall_ablation.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/df4305c2008fd2052dbdad4da67dd97857cfcc9c/runs/benchmarks/week4_scientific/validation_recall_ablation.json) | Sửa selection và thu measured receipt |
| W6-05 | Phân tầng ngày/đêm | Kế hoạch cần human metadata; chưa thấy exposure và metrics hợp lệ từng nhóm | Có nhãn nguồn và metrics từng nhóm | BLOCKED | [week6_experiment_plan.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/973970918e97cad6ac91d180fb455959601fae67/configs/research/week6_experiment_plan.json) | Xác nhận nhãn và coverage từng nhóm |
| W6-06 | ONNX export và native inference | CPU B1/B4 FP32, 48/48 frame ở parity pilot | Native inference trên checkpoint xác định | VERIFIED | [cpu_after_export.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/cpu_after_export.json) | Lưu ONNX bytes và manifest bền vững để tái lập |
| W6-07 | OpenVINO export và native inference | CPU B1/B4 FP32, parity pilot có receipt | Native inference trên checkpoint xác định | VERIFIED | [cpu_after_export.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/cpu_after_export.json) | Lưu XML/BIN và manifest bền vững để tái lập |
| W6-08 | TensorRT export | Receipt ghi thiếu module TensorRT; chưa thấy engine/native result | FP16 native khi môi trường hỗ trợ | BLOCKED_ENVIRONMENT | [cpu_after_export.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/cpu_after_export.json) | Xác nhận môi trường được duyệt hoặc quyết định phạm vi |
| W6-09 | CPU benchmark | OpenVINO file replay 4 luồng, lần chậm nhất 4.833 FPS/luồng | ≥5 FPS ở luồng chậm nhất | FAIL | [cpu_after_bench_60s.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/cpu_after_bench_60s.json) | Đạt ngưỡng nhất quán với input và profile ghép cặp |
| W6-10 | GPU benchmark | ORT CUDA file replay ≥20.795 FPS/luồng; điều kiện camera thật chưa xác minh | ≥15 FPS/luồng trên scope MT5 | PARTIAL | [ort_cuda_parity.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/ort_cuda_parity.json) | Xác nhận GPU end-to-end trên scope nghiệm thu |
| W6-11 | Phân tích ≥50 lỗi | Receipt ghi 60 candidate, 0 human-verified | ≥50 lỗi verified | FAIL | [catalog.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/catalog.json) | Truy xuất evidence và review ≥50 lỗi |
| W6-12 | FAR–Delay trade-off | Exposure admissible 0 giây, FAR khoa học UNDEFINED | Biểu đồ từ run hợp lệ và traceable | BLOCKED | [validation_gate_result.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) | Tạo từ các run đã bind nguồn, OP và exposure |
| W6-13 | Bảng tổng hợp đầy đủ | Có báo cáo kỹ thuật và bảng lịch sử, thiếu measured evidence cho các ô Gate-dependent | Bảng đầy đủ có raw provenance | PARTIAL | [WEEK6_ABLATION_REPORT.md](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e44d85e46a36de2374e3b872f5c54e8142ded856/reports/audits/week6/WEEK6_ABLATION_REPORT.md) | Hợp nhất evidence khi các ô còn thiếu hoàn tất |
| W6-14 | Phân loại lỗi | Validator và taxonomy có; phân bố quyết định/taxonomy verified rỗng | Phân loại có review và evidence | PARTIAL | [catalog.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/catalog.json) | Chốt taxonomy từ review độc lập |

## Điều kiện hỗ trợ

| Điều kiện hỗ trợ | Trạng thái | Bằng chứng và phần còn thiếu |
|---|---|---|
| Scientific Gate | BLOCKED | 0/5 sự kiện dương đồng thuận, 0/13 video âm verified, 0/18.000 giây admissible, `phase_3_eligible=false`. [validation_gate_result.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L1-L13) |
| MT1 | PARTIAL | Recovery phân biệt 104 negative identity vật lý, 102 ứng viên kỹ thuật và 0 admissible. Bộ ≥20 video dương đã nghiệm thu, ≥1.000 frame VN với ≥10% cross-review, source authority, split sạch và near-duplicate chưa đủ chuỗi bằng chứng. [NEGATIVE_EXPOSURE_SUMMARY.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/NEGATIVE_EXPOSURE_SUMMARY.json) · [DUPLICATE_SPLIT_AUDIT.md](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/DUPLICATE_SPLIT_AUDIT.md) |
| MT2 | PARTIAL | Run `week6_mt2_test_eval_20261208_r1` tại source `ec6656eb4ef029188ae33c481a21aa94cbec41cd` báo test mAP50/50–95 YOLOv8n 3 seed 0.76670±0.00051 / 0.43596±0.00664; YOLO11n 2 seed 0.76856±0.00038 / 0.44310±0.00194. Chỉ hai kiến trúc YOLO có số liệu trong receipt. Còn coverage YOLO11n seed 42, RT-DETR và các detector theo protocol, B2 checkpoint, log/exit và ledger split bound vào checkpoint. [mt2_standardized_eval_20261208.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/559412965dc98e6134c652fa1e514e6e21c15598/deliverables/week6/mt2_standardized_eval_20261208.json) |
| MT3 | BLOCKED | ByteTrack, verifier k/N, event matching và guard có implementation. FAR ≥50%, recall drop ≤5 pp và delay ≤10 s chưa xác minh trên tập đủ điều kiện. Historical selection có pending GT. [event_eval.py](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/d31cd09d6c241950742b2a9e9d23910af944ac79/src/event_eval.py#L695-L724) · [validation_recall_ablation.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/df4305c2008fd2052dbdad4da67dd97857cfcc9c/runs/benchmarks/week4_scientific/validation_recall_ablation.json) |
| MT4 | FAIL trong pilot; nghiệm thu NOT VERIFIED | Seed 42, Val VN/D-Fire mAP50: M0 0.47723/0.83877, A 0.47598/0.79857, B 0.47187/0.81272, C 0.49304/0.80832. C thay đổi +1.58/−3.05 pp so với +5/−2. Thiếu receipt hoàn tất replay 20%, provenance freeze/split đầy đủ, seed 123/456 và đánh giá độc lập. Đây là mục tiêu kế thừa, cần cho Tuần 6 khi dùng checkpoint thích nghi miền trong kết quả. [comparison.csv](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/d4b3bdca7c6fce964b06355303fd13f1ea42071c/runs/benchmarks/week5_domain_adaptation/gpu_training/comparison/comparison.csv) · [mt2_mt4_read_only_check.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/mt2_mt4_read_only_check.json) |
| OP, checkpoint và parity | PARTIAL | OP lịch sử provisional, chưa đủ Val lock/Test lineage. Export receipt ghi M0 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, không dùng checkpoint Strategy C `356a288f…`. Receipt parity kỹ thuật có scope giới hạn. [operating_point.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/7b9f90893ef37464a709bb806a00ade22786ef8a/runs/benchmarks/week4_final/operating_point.json#L1-L18) · [cpu_after_export.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/cpu_after_export.json) |
| Regression | PARTIAL | Recovery log có 163 passed và báo cáo exit 0 ở `b20872ef840af780098cb5658d22fabf24fc4fc2`. Receipt lịch sử khác có 110 targeted pass, broad suite 1.030 passed/11 failed/5 skipped/4 deselected, exit 1. Run #123 fail tại `e3c72f72dbc5347bc789cca8e3f80099751637c9`; evidence cục bộ V3 không bind chắc source. Không suy rộng thành full PASS hiện tại. [GT_STUDIO_TEST_REPORT.md](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/GT_STUDIO_TEST_REPORT.md) · [week6_full_regression_receipt_20261208.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/87f8db3033fd8ccacb6863edff3107c82ce554ab/deliverables/week6/week6_full_regression_receipt_20261208.json) · [02_GITHUB_ACTIONS_RUN_123.md](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/d31cd09d6c241950742b2a9e9d23910af944ac79/reports/audits/week6/evidence_v3_collection/02_GITHUB_ACTIONS_RUN_123.md) |
| Main integration | PARTIAL | Main có một số blob chung và tổ tiên của các nhánh selective, vẫn thiếu một số hardening và receipt. Đây là trạng thái tích hợp, tách khỏi kết luận nghiên cứu. https://github.com/vietmaiquoc2k5-max/DACN_NCKH/compare/cdb403f8a04036c33702c6ac0b8f73de0d707e0b...d31cd09d6c241950742b2a9e9d23910af944ac79 |

## Chất lượng phần mềm và evidence cấp run

Guard fail-closed ở Week 6 runner, EOF auditor, Gate validator, review revision và parity harness là các phần đã triển khai. History ghi receipt fixture/targeted, không gộp current regression hoặc acceptance từ targeted test. F01–F08 và F12 còn xác nhận từ mã, F09/F10 giảm rủi ro một phần, F11 thiếu OP lock receipt. P0 cần xử lý trước measured execution. [f01_f12_commit_audit.md](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/d31cd09d6c241950742b2a9e9d23910af944ac79/docs/week6/f01_f12_commit_audit.md) · [ci.yml](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/d31cd09d6c241950742b2a9e9d23910af944ac79/.github/workflows/ci.yml#L49-L145)

| Artifact tracked | Commit archive | SHA-256 blob |
|---|---|---|
| [validation_gate_result.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) | `ee5bcd3f275a07209e9f565219e55e4482a70cd0` | `8d65ed34b24e315ca0bd7665b76c683b5afb3c6f9d9d69febd2571dcf2ecb2de` |
| [NEGATIVE_EXPOSURE_SUMMARY.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/NEGATIVE_EXPOSURE_SUMMARY.json) | `ee5bcd3f275a07209e9f565219e55e4482a70cd0` | `b11cbe3f47b486647e128e71fa3325f48a3063f9d8609f4edd0738cc977e27d4` |
| [catalog.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/catalog.json) | `b20872ef840af780098cb5658d22fabf24fc4fc2` | `566a0c0310c055d83f882818f5f7c3ebfb00b21b42444d5432b73fc669f700fc` |
| [cpu_after_export.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/cpu_after_export.json) | `b20872ef840af780098cb5658d22fabf24fc4fc2` | `9e9665a165aa86dd1e9f875315166a0ee9c72773404ceef2b995489b41305ab5` |
| [cpu_after_bench_60s.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/cpu_after_bench_60s.json) | `b20872ef840af780098cb5658d22fabf24fc4fc2` | `52424ca3d6d2a3276a086ca740a4c3a9524d995b175e9ee8ca513e0025117c9e` |
| [ort_cuda_parity.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/ort_cuda_parity.json) | `b20872ef840af780098cb5658d22fabf24fc4fc2` | `789fa1b5c94d9c727b37081fd9dc7ff8f9d55ee36407c65812af616ddbfce92e` |
| [mt2_standardized_eval_20261208.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/559412965dc98e6134c652fa1e514e6e21c15598/deliverables/week6/mt2_standardized_eval_20261208.json) | `559412965dc98e6134c652fa1e514e6e21c15598` | `8375ef11dba69ffc26cfc51fe26b40ef69b3953a7a2e6bdefd99a411792a50ee` |
| [comparison.csv](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/d4b3bdca7c6fce964b06355303fd13f1ea42071c/runs/benchmarks/week5_domain_adaptation/gpu_training/comparison/comparison.csv) | `d4b3bdca7c6fce964b06355303fd13f1ea42071c` | `5394a5c203d95887335c8af6aac2dc994fa352e1869d6e5f0d62d20a6b323d65` |
| [validation_recall_ablation.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/df4305c2008fd2052dbdad4da67dd97857cfcc9c/runs/benchmarks/week4_scientific/validation_recall_ablation.json) | `df4305c2008fd2052dbdad4da67dd97857cfcc9c` | `f3d971435b1bb1e9571bd17f98e35b68f5dc6b6d69cc2048d371acb997ba39b1` |
| [week6_full_regression_receipt_20261208.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/87f8db3033fd8ccacb6863edff3107c82ce554ab/deliverables/week6/week6_full_regression_receipt_20261208.json) | `87f8db3033fd8ccacb6863edff3107c82ce554ab` | `841b063ac3e0f2b406fbb7ca3a1d73ecb5951833b94e40d1006f72262f346d10` |
| [GT_STUDIO_TEST_REPORT.md](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/GT_STUDIO_TEST_REPORT.md) | `ee5bcd3f275a07209e9f565219e55e4482a70cd0` | `2f137e5df04baf9fa021ecc350c77c52cdef74eb975c2e6ba46a6b88497d2ca0` |
| [camera_metrics.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/rtsp_v6/rtsp_metrics_20261212_084652_5231074c/camera_metrics.json) | `b20872ef840af780098cb5658d22fabf24fc4fc2` | `2122103fae4abf0d6b6a0ee08a3d7e54f1a1ad87cc735e2f65d4c16e13d71180` |

Hash là của artifact text đã đọc, khác checksum của video/model được artifact dẫn chiếu. Các nguồn lớn chỉ kiểm metadata. Export binaries tham chiếu và canonical M0 manifest không tìm thấy ở đích Git đã tra. Dữ liệu nằm ngoài Git và LFS payload chưa được tính làm bằng chứng. Không cài dependencies hoặc chạy pytest. Chronology, scope và flags phải đọc theo từng receipt.

## Tích hợp và điều kiện kết thúc

Current main `cdb403f8a04036c33702c6ac0b8f73de0d707e0b` có một số blob dùng chung, còn 21 commit riêng về phía main. Technical closure ahead 89, gồm Gate/EOF follow-up và audit receipts. Chọn tích hợp theo diff, regate source và API contract. Bằng chứng kỹ thuật đủ để giữ các kết quả export/native CPU và các benchmark đúng scope. Thu hồi pending/LEGACY claims khỏi mọi dùng làm kết quả chính thức cho đến khi có receipt.

Để hoàn tất Tuần 6 cần đủ các mục trực tiếp, quyết định phạm vi TensorRT nếu thiếu môi trường, đủ evidence ≥50 lỗi, đủ bảng và trade-off hợp lệ, Gate/permit cho measured run và hồ sơ mốc 2 với GVHD. Owner và reviewer chịu trách nhiệm review, trust và phê duyệt nguồn. Engineer xử lý guard, package evidence, benchmark và regression theo scope được duyệt. Các việc trong báo cáo 09 được xếp P0 → P1 → P2.

## Phạm vi đọc test source

Đã đọc và phân tích cú pháp 41 module test đã commit theo các nhóm Gate, EOF, runtime và Tuần 4–6. Có 592 định nghĩa test trong phạm vi này. Raw log Recovery V1 xác nhận 163 passed và 6 subtests passed trong 508,11 giây. Các kết quả đã chạy thuộc SHA trong receipt.

| Test module đã đọc | Số định nghĩa |
|---|---:|
| tests/test_bbox_integrity_recovery.py | 4 |
| tests/test_camera_preview_performance.py | 2 |
| tests/test_camera_tracker_isolation.py | 6 |
| tests/test_domain_adaptation.py | 29 |
| tests/test_dynamic_camera_selection.py | 25 |
| tests/test_fix4_evidence_gates.py | 10 |
| tests/test_gt_studio_integrity.py | 6 |
| tests/test_negative_video_audit.py | 46 |
| tests/test_onnx_cpu_backend.py | 2 |
| tests/test_scientific_validation_integrity.py | 21 |
| tests/test_temporal_verifier_bytetrack.py | 13 |
| tests/test_validation_gate.py | 78 |
| tests/test_video_audit_and_consistency.py | 59 |
| tests/test_video_audit_v2.py | 26 |
| tests/test_week45_acceptance.py | 10 |
| tests/test_week4_comprehensive.py | 18 |
| tests/test_week4_consistency_fix.py | 13 |
| tests/test_week4_critical_acceptance.py | 10 |
| tests/test_week4_event_eval.py | 13 |
| tests/test_week5_comparison.py | 15 |
| tests/test_week5_readiness.py | 13 |
| tests/test_week5_unblock.py | 1 |
| tests/test_week6_ablation_execution_guard.py | 11 |
| tests/test_week6_cohort.py | 16 |
| tests/test_week6_collector_eof.py | 3 |
| tests/test_week6_event_metrics.py | 13 |
| tests/test_week6_export_parity_unit.py | 15 |
| tests/test_week6_export_safety.py | 4 |
| tests/test_week6_failure_catalog.py | 5 |
| tests/test_week6_failure_catalog_validator.py | 12 |
| tests/test_week6_gate_fail_closed.py | 14 |
| tests/test_week6_human_review_package.py | 8 |
| tests/test_week6_infrastructure.py | 16 |
| tests/test_week6_m0_catalog_rebuild.py | 10 |
| tests/test_week6_manifest_hash_parity.py | 5 |
| tests/test_week6_model_inputs.py | 1 |
| tests/test_week6_mt2_checkpoint_discovery.py | 2 |
| tests/test_week6_phase2.py | 11 |
| tests/test_week6_recovery_readiness.py | 2 |
| tests/test_week6_validation_verification.py | 10 |
| tests/test_week7_camera.py | 14 |
