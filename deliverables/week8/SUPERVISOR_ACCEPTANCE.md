# Phiếu nghiệm thu dành cho giảng viên hướng dẫn

## Phiên bàn giao hiện tại

Ứng viên là working tree trên base `week8/final-integration-closure@f07ce6838dfe420ce11df3a881add24dbf56e491`. Điền SHA cuối khi được duyệt commit. Dùng [receipt hồi quy](validation/HANDOVER_REGRESSION.json) cho thay đổi vòng đời webcam. Benchmark và soak giữ phạm vi runtime lịch sử `cd404ea4`. Docker `BLOCKED_ENVIRONMENT`, video `PENDING_RECORDING`, Telegram `DEFERRED_BY_USER`. MT5 giữ `PARTIAL` và tiêu chí ảnh tới điện thoại ≤5 giây chưa nghiệm thu. Phiếu dưới đây chờ người duyệt ký.

## Nội dung phiếu và bằng chứng lịch sử

**Đề nghị xem xét bản bàn giao kỹ thuật PARTIAL.** Bản nghiên cứu, bản thảo bài báo, slide và kế hoạch demo dùng chung các ID trong [sổ bằng chứng](EVIDENCE_REGISTRY.md).

Ứng viên đề nghị review là nhánh `week8/final-integration-closure@521d01fd31aff0b028dda9fa3e3cf4365065d1bf` (CI xác nhận trên `1fb3ce73`, runtime soak/EXE kiểm chứng trên `cd404ea4`; thay thế các mốc lịch sử V3 `7d6cb0ac` và V8 `4dab524f`). Hồ sơ gồm [báo cáo khoa học](FINAL_SCIENTIFIC_REPORT.md), [IEEE tiếng Anh 6 trang](IEEE_MANUSCRIPT.pdf), [slide](DEFENSE_PRESENTATION.html), [biên nhận closure](validation/CLOSURE_INTEGRATION_RECEIPT.json), [khoảng trống](validation/WEEK8_DELIVERABLE_GAP_REPORT.md) và [manifest](RELEASE_FILE_MANIFEST.csv). Bản ghi demo, cho phép tái phân phối và ký duyệt là các mục riêng.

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

## Lịch sử V8 (`4dab524f` / `ecd122bb` — chỉ dùng đối chiếu lịch sử)

- Hồi quy lịch sử V8 ghi `773` test đạt, `5` skip, `4` deselect; soak V8 `7200.26s` đạt `20.42 FPS` nhưng còn `7.270` dòng lỗi H.264 và `7.020` sự kiện slow-reader; GPU nguồn 30 FPS đạt `16.91–17.41 FPS`. Các kết quả này chỉ dùng để đối chiếu lịch sử trước khi tích hợp với `main@5b0034ae`. [Biên nhận V8 lịch sử](validation/FINAL_DEPLOYMENT_RECEIPT.json).

## Bản bàn giao cuối (`week8/final-integration-closure@521d01fd`)

- **Hồi quy cuối cùng (CUDA + ONNX overlay):** `781 passed, 5 skipped, 4 deselected` (`exit 0`); targeted `46 passed, 1 skipped` (`exit 0`). `test_missing_dependencies_reported_accurately` mock có kiểm soát cả `MISSING_PACKAGE` và `AVAILABLE`.
- **Khắc phục H.264 & Soak 7.200 giây:** Bỏ `time.sleep` trên luồng RTSP trực tiếp (`src/camera_manager.py`) loại bỏ hoàn toàn tình trạng `reader is too slow` (`0` sự kiện, `0` frame bị MediaMTX loại bỏ, `0` dòng lỗi H.264 qua `7200.384s` soak liên tục). Luồng chậm nhất trong soak đạt `21.036 FPS` (tổng `84.311 FPS`), `sqlite_quick_check = ok`, `worker_cleanup_ok = true`.
- **Benchmark 4 RTSP sau sửa (30s warm-up, 60s đo, 3 lượt):** GPU FP16 nguồn 30 FPS đạt `20.74–20.97 FPS/luồng` (đạt `>= 15 FPS/luồng`); ONNX CPU (`imgsz=416`) đạt `10.65–10.72 FPS` (30 FPS) và `10.74–10.86 FPS` (15 FPS, đạt `>= 5 FPS/luồng`).
- **EXE & Docker:** Bản build `FireWatch.exe` kiểm chứng lại trực tiếp trên revision `cd404ea4` (`VERIFIED_LOOPBACK_DASHBOARD`, HTTP `200`, `41` delta frames, `sqlite_exists = true`, `children_stopped = true`, chi tiết tại [CLOSURE_INTEGRATION_RECEIPT.json](validation/CLOSURE_INTEGRATION_RECEIPT.json)). Docker giữ `BLOCKED` do thiếu engine.
- **Trạng thái nghiệm thu giữ nguyên:** `Gate = BLOCKED`, `phase_3_eligible = false`, `OP = PROVISIONAL`, `official_far = undefined`, `MT5 = PARTIAL`, chưa chạy Phase 3, demo `PENDING_RECORDING`, phone receipt `USER_CONFIRMED` (đã có schema/công cụ kiểm chứng [TELEGRAM_DELIVERY_ACCEPTANCE_REPORT.md](validation/TELEGRAM_DELIVERY_ACCEPTANCE_REPORT.md), chờ cấp quyền chạy thử 5 lượt trên thiết bị thật), MediaMTX `PRODUCTION_NOT_APPLICABLE (USER_CONFIRMED)` & `local_unused_key_cleanup = COMPLETED` (`NOT_FOUND_LOCALLY`, còn chờ kiểm tra `external_member_devices`), và chữ ký GVHD chờ xác nhận.
