# Sổ đăng ký bằng chứng

Ngày đối chiếu 30/11/2026. “Đọc” nghĩa là đã xem artifact hoặc báo cáo có sẵn. Kết quả của phiên cũ giữ nguyên phạm vi và SHA của lần đo. Tệp ở `runs/` có thể chỉ tồn tại trên máy bàn giao.

[Registry JSON](EVIDENCE_REGISTRY.json) ghi nguồn, scope và trường FAR/CI chính thức chưa xác định.

| ID | Bằng chứng nguồn | Phạm vi sử dụng và giới hạn |
|---|---|---|
| E01 | [Đề cương](../../DeCuong_NCKH_PhatHienChay_Camera.docx) | Chuẩn nghiệm thu MT1–MT5. Đã đọc đoạn mục tiêu từ DOCX. |
| E02 | [Biên nhận gate](../../runs/audits/week6/validation_gate_result.json), [protocol](../../configs/experiments/week6_protocol.yaml) | Artifact cục bộ ghi `BLOCKED` và `phase_3_eligible=false`. Không chạy lại gate. |
| E03 | [Operating Point](../../runs/benchmarks/week4_final/operating_point.json) | `PROVISIONAL`. Validation + negative exposure lịch sử. Có test provisional trong JSON, chưa phải test khóa. |
| E04 | [Báo cáo Tuần 6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md) | Nguồn thứ cấp nội bộ, run `run_20261129_cbb0ad36` ở HEAD cũ. Đường dẫn raw run trong báo cáo không có ở checkout hiện tại. |
| E05 | [So sánh pilot](../../runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv) | Kết quả pilot, cần giữ run identity khi trích. Không suy ra khả năng tổng quát hóa test. |
| E06 | [Readiness Tuần 7](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/FIREWATCH_WEEK7_READINESS_REPORT.md) | Danh sách phụ thuộc và kịch bản soak, không phải biên nhận chạy. |
| E07 | [Mã dashboard](../../web_app.py), [camera manager](../../src/camera_manager.py), [event evaluator](../../src/event_eval.py) | Bằng chứng về triển khai tại HEAD hiện tại. |
| E08 | [Benchmark detector D-Fire](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/docs/benchmark_detectors_dfire.md), [baseline B1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/docs/baseline_b1_report.md) | Báo cáo lịch sử MT2. Đọc cùng split, số seed và checkpoint tương ứng. |
| E09 | [Readiness Tuần 8](validation/SKILL_READINESS_REPORT.md) | Kiểm tra mới về Git, công cụ, môi trường và graph. |

Khi nhận raw bundle, lưu ở kho nội bộ bằng manifest gồm artifact ID, đường dẫn tương đối, SHA-256, commit nguồn, split, checkpoint, lệnh, exit code và người xác nhận. Số liệu trên slide và paper phải truy ngược được đến ID trong bảng. FAR chính thức và CI ở gate hiện tại để trống.

## Dấu vân tay của nguồn đã đối chiếu

| ID | Artifact | SHA-256 |
|---|---|---|
| E01 | Đề cương DOCX | `768a0d0b6ecd6a4e86fe077296e178303555e226fb80e0e566ab35682b995951` |
| E02 | Gate JSON | `0b5ed84a4c77d63572c35a7628ed4e8db6b06ac54a6a516b350fe81fb9caed56` |
| E03 | Operating Point JSON | `21f11e415f1e521d941f516ad4221f378b2ca472534e2009a390fec4c8e595b8` |
| E05 | Pilot comparison CSV | `5394a5c203d95887335c8af6aac2dc994fa352e1869d6e5f0d62d20a6b323d65` |

## Cập nhật V4

E11 [provenance CI](validation/RC_GIT_PROVENANCE.json), E12 [suite gốc](validation/RC_FULL_REGRESSION_RESULTS.json), E13 [suite sau bản vá fixture](validation/RC_POST_FIX_RESULTS.json), E14 [smoke fixture](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/RC_SMOKE_TEST_REPORT.md). Các đường dẫn E02–E05 đến hiện vật local được giải quyết ở checkout gốc nếu RC thiếu. Không dùng receipt engineering để thay Gate, OP hoặc metrics khoa học.

## V5 — bằng chứng quản trị, riêng với khoa học

E15 [trạng thái sự cố](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/SECURITY_INCIDENT_CLOSURE_REPORT.md), E16 [checksum và custody sáu tệp](validation/APPROVED_STORAGE_MANIFEST.csv), E17 [checklist MT5](validation/DEPLOYMENT_ACCEPTANCE_CHECKLIST.md). Tất cả chờ duyệt riêng. Không thay Gate, OP, dataset hoặc GT.

## V6

E18 [receipt runtime STAGING](validation/V6_STAGING_EXECUTION_RECEIPT.json) gồm TLS loopback, 4 stream mô phỏng, ONNX, CUDA, Telegram mock và snapshot soak. E19 [manifest restore local](validation/APPROVED_STORAGE_MANIFEST.csv). Hai nguồn là biên nhận kỹ thuật, không thay GROUND TRUTH, Operating Point hay khoa học MT3.

## V8 — bằng chứng tích hợp cuối

[Biên nhận deploy](validation/FINAL_DEPLOYMENT_RECEIPT.json) giữ provenance của hồi quy, EXE runtime, benchmark RTSP, soak V6 đã khôi phục và lịch thực thi benchmark/soak V8. [Bảng số đo](validation/MULTICAMERA_PERFORMANCE_RESULTS.csv) ghi từng camera cho các cửa sổ đã kết thúc. Trạng thái khoa học của registry giữ theo biên nhận Gate và OP lịch sử.

## Final Integration Closure

- **E20** [CLOSURE_INTEGRATION_RECEIPT.json](validation/CLOSURE_INTEGRATION_RECEIPT.json) & [CLOSURE_BENCHMARK_RESULTS.csv](validation/CLOSURE_BENCHMARK_RESULTS.csv): hồi quy `781 passed / 0 failed` (exit `0`), sửa H.264 slow-reader (`0` lỗi trong soak `7200.38s` ở `84.31 FPS` tổng / `21.04 FPS` chậm nhất, `sqlite_quick_check=ok`, `worker_cleanup_ok=true`), benchmark 4 RTSP GPU (`20.74–20.97 FPS`) và ONNX CPU (`10.65–10.86 FPS`). Bản làm sạch V8: [WEEK8_V8_SANITIZED_BENCHMARKS.csv](validation/WEEK8_V8_SANITIZED_BENCHMARKS.csv). Gate giữ `BLOCKED`, OP giữ `PROVISIONAL`.
