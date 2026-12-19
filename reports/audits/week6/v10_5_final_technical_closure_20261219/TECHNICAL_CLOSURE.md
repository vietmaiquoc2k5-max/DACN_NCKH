# FireWatch V10.5 — bàn giao kỹ thuật

Baseline và source được dùng cho kiểm thử là `c144fe52e77b1a5a15c632a528cab17dcc218738` trên `week6/technical-closure-20261208`. Phạm vi bàn giao V10.5 gồm báo cáo và evidence. Trace tại `RUN_MANIFEST.json` đối chiếu năm fingerprint source và 52 artifact của V10.4. Tái sử dụng kết quả CUDA stream safety, scheduler safety, trainer freeze, native parity và regression vì source liên quan khớp. Working tree trước lượt chạy không có tracked/index changes.

| Mục | Trạng thái | Evidence |
| --- | --- | --- |
| Regression `tests/` trên Windows | `PASS` ở V10.4, 1.317 passed, 15 skipped, 83 subtests passed, exit 0 | V10.4 `raw/FULL_FINAL.log` và `raw/FULL_FINAL.exit` |
| Cấu hình CI và conftest | 1.332 node giống nhau trong hai lệnh collection có đối số `tests`, exit 0 cả hai | `REGRESSION_CONFIGURATION.md`, `raw/COLLECT_*.log` |
| OpenVINO opt-in | `PASS` riêng ở V10.4, source fingerprint khớp | V10.4 `raw/OPENVINO_RETRY.log` |
| Browser acceptance | `PARTIAL`. Chrome 5/10, Edge retry đạt 2/5. Còn 3 ca D-Fire lỗi trên cả hai trình duyệt | `BROWSER_FINDINGS.md`, `SKIPPED_TEST_DISPOSITION.csv`, `raw/BROWSER*.log` |
| RTSP và hardware | 4 ca `NOT_RUN_WEEK7` | `WEEK7_BACKEND_HANDOFF.md` |
| Benchmark OpenVINO CPU, TensorRT FP32/FP16 trên source cuối | `NOT_RUN_ACTIVE_REVIEW_SESSION` | `BENCHMARK_SUMMARY.csv`, `BENCHMARK_STATUS.json` |
| Scientific Gate | `BLOCKED`, `phase_3_eligible=false` | `SCIENTIFIC_READINESS.md` |

Chủ dự án xác nhận đang kiểm định ảnh và yêu cầu hoãn benchmark. Thiết lập hiệu năng, tải nền và kết quả benchmark mới sẽ được ghi khi có khoảng máy rảnh. Lịch sử benchmark từ commit Antigravity được tham chiếu cùng SHA và báo cáo riêng. Bản bàn giao kỹ thuật này không nâng trạng thái nghiệm thu hệ thống hoặc khoa học.
