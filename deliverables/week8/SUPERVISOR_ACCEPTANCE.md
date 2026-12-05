# Phiếu nghiệm thu dành cho giảng viên hướng dẫn

**Đề nghị xem xét bản bàn giao kỹ thuật PARTIAL.** Bản nghiên cứu, bản thảo bài báo, slide và kế hoạch demo dùng chung các ID trong [sổ bằng chứng](EVIDENCE_REGISTRY.md).

Ứng viên đề nghị review là `7d6cb0ac38006d9028e0ce0fdc85c8297f766916`. Hồ sơ gồm [báo cáo khoa học](FINAL_SCIENTIFIC_REPORT.md), [IEEE tiếng Anh 6 trang](IEEE_MANUSCRIPT.pdf), [slide](DEFENSE_PRESENTATION.html), [biên bản ứng viên](validation/INTEGRATION_CANDIDATE_REPORT.md), [khoảng trống](validation/WEEK8_DELIVERABLE_GAP_REPORT.md) và [manifest](RELEASE_FILE_MANIFEST.csv). Bản ghi demo, cho phép tái phân phối và ký duyệt là các mục riêng.

| Mục | Đề nghị xem xét | Điều kiện xác nhận |
|---|---|---|
| MT1 / MT3 | Chờ xác nhận khoa học | Xác nhận timeline, chấm độc lập, phê duyệt membership/≥5 giờ admissible, đánh giá validation, khóa OP rồi mới thử test. |
| MT2 | Chấp nhận phần triển khai đã có bằng chứng | Hoàn tất đối chiếu ≥4 detector và 2 baseline trên cùng protocol, báo đúng test/split. |
| MT4 | Ghi nhận pilot dưới ngưỡng | Xác minh raw pilot và phê duyệt thiết kế bổ sung nếu thực hiện. |
| MT5 | Đánh giá demo kỹ thuật | Đo ≥4 RTSP, backend phù hợp, ảnh tới điện thoại ≤5 giây, và lưu kết quả soak ≥2 giờ. |
| Giấy tờ / phát hành | Xem bản nháp | Duyệt nguồn, phiên bản template IEEE, tác giả, quyền công bố dữ liệu, checkpoint và demo. |

Người duyệt: ____________________  
Ngày: ____________________  
Quyết định: ☐ Nhận bản PARTIAL ☐ Yêu cầu bổ sung ☐ Khác: ___________  
Minh chứng cần bổ sung và hạn: ___________________________________

Mỗi quyết định ghi SHA và receipt. Bản phiếu này chưa có chữ ký.

## V8 — cổng ký duyệt

- Hồi quy cuối của ứng dụng có 773 test đạt, 5 skip và 4 deselect. Detector ONNX chính thức qua cả năm fixture. EXE mặc định đã xác minh được gateway Streamlit loopback, phiên giao diện và SQLite. Docker runtime BLOCKED theo xác nhận chưa có runner được phép dùng. [Biên nhận](validation/FINAL_DEPLOYMENT_RECEIPT.json).
- MT5 PARTIAL. GPU ở tải 15 FPS chưa đạt ngưỡng. Soak native đủ 7.200 giây có lỗi H.264 trong log. Cần biên nhận ảnh trên điện thoại, phạm vi công bố, video demo thật và duyệt bản IEEE. Sáu hiện vật đã restore theo byte còn chờ quyết định công bố và untrack.
- Gate BLOCKED, phase_3_eligible=false, OP PROVISIONAL, FAR chính thức undefined. Hồ sơ ghi PARTIAL và chờ chữ ký GVHD.

## Final Handover (`cd404ea4`, nhánh `week8/final-integration-closure`)

- **Hồi quy cuối cùng (CUDA + ONNX overlay):** `781 passed, 5 skipped, 4 deselected` (`exit 0`); targeted `46 passed, 1 skipped` (`exit 0`). `test_missing_dependencies_reported_accurately` mock có kiểm soát cả `MISSING_PACKAGE` và `AVAILABLE`.
- **Khắc phục H.264 & Soak 7.200 giây:** Bỏ `time.sleep` trên luồng RTSP trực tiếp (`src/camera_manager.py`) loại bỏ hoàn toàn tình trạng `reader is too slow` (`0` sự kiện, `0` frame bị MediaMTX loại bỏ, `0` dòng lỗi H.264 qua `7200.384s` soak liên tục). Luồng chậm nhất trong soak đạt `21.036 FPS` (tổng `84.311 FPS`), `sqlite_quick_check = ok`, `worker_cleanup_ok = true`.
- **Benchmark 4 RTSP sau sửa (30s warm-up, 60s đo, 3 lượt):** GPU FP16 nguồn 30 FPS đạt `20.74–20.97 FPS/luồng` (đạt `>= 15 FPS/luồng`); ONNX CPU (`imgsz=416`) đạt `10.65–10.72 FPS` (30 FPS) và `10.74–10.86 FPS` (15 FPS, đạt `>= 5 FPS/luồng`).
- **EXE & Docker:** Bản build `FireWatch.exe` kiểm chứng lại trực tiếp trên revision `cd404ea4` (chi tiết tại `CLOSURE_INTEGRATION_RECEIPT.json`). Docker giữ `BLOCKED` do thiếu engine.
- **Trạng thái nghiệm thu giữ nguyên:** `Gate = BLOCKED`, `phase_3_eligible = false`, `OP = PROVISIONAL`, `official_far = undefined`, chưa chạy Phase 3, demo `PENDING_RECORDING`, phone receipt chưa có từ thiết bị thật, retirement khóa MediaMTX và chữ ký GVHD chờ xác nhận.
