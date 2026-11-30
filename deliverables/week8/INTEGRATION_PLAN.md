# Kế hoạch tích hợp an toàn

Ứng viên V3 sau fetch là `7d6cb0ac38006d9028e0ce0fdc85c8297f766916`, chứa cả main (41 commit trước) và fix-4 (24 commit trước). Snapshot cũ nằm trong [readiness](validation/SKILL_READINESS_REPORT.md). Xem [ma trận xung đột và kiểm thử](validation/INTEGRATION_CANDIDATE_REPORT.md) trước khi chọn ứng viên để tiếp nhận.

| Giai đoạn | Cách triển khai | Điều kiện ra |
|---|---|---|
| 1. Baseline | Pin SHA và registry. Sau khi được cấp quyền tạo bản tích hợp cô lập, kiểm tra `git diff --name-status <baseline> <candidate>`. | Lưu danh mục tệp, xác nhận nguồn checkpoint, OP, membership, GT, artifacts. |
| 2. Phân nhóm | Review Camera lifecycle và queue riêng khỏi API, Telegram, DB, dashboard và các module đánh giá. Đọc hunks trong các test bị sửa. | Assertion nghiệp vụ còn nguyên. Bằng chứng candidate chạy gắn cùng SHA. |
| 3. Smoke | Dùng file đã làm mờ, DB fixture, notifier mock. Kiểm tra nguồn chỉ mở khi bấm kết nối, chuyển 1/4/9 ô, dừng worker, mất nguồn và hồi phục, ACK/dismiss, cô lập tracker. | Log và test đầu-cuối nội bộ. Không dùng DB/tệp nghiên cứu thật. |
| 4. Staging | Sau phê duyệt, bố trí ≥4 RTSP, soak ≥2 giờ, đo per-stream FPS, latency p95, drop/queue, RAM/VRAM, reconnect và thời gian ảnh đến thiết bị. | So ngưỡng MT5 với đo thực tế; nếu thiếu, trạng thái PARTIAL. |
| 5. Release | Kiểm manifest chỉ chứa artifact được duyệt. Chụp receipt và checksum, xác nhận bản chạy/pin phiên bản trong README. | Giảng viên duyệt, maintainer cho phép thao tác Git. Rollback trỏ về baseline kỹ thuật, khôi phục DB staging từ bản sao nếu cần. |

Phase 3 mở bằng biên nhận gate mới và phê duyệt khoa học riêng. Kế hoạch tích hợp không cấp quyền chạy Phase 3.

## Cập nhật V5

PR #4 đã merge vào 1f4fd02b. Main và 7d6cb0ac cùng tree. RC e7962431 có đúng ba thay đổi ngoài tài liệu: .gitignore, tests/test_scientific_validation_integrity.py, tests/test_week6_model_inputs.py. Hash diff ba tệp trùng patch V4. Fixture RTSP chuyển output vào temp và vẫn check trạng thái thiếu nguồn. Fixture ModelInputs giữ guard, thêm ca từ chối bên trong protected root và chạy Train/Val bên ngoài. Báo cáo benchmark tracked khớp blob HEAD.

Giữa fix-4 và RC trùng 23 path tài liệu. 15 giống, 8 khác: EVIDENCE_REGISTRY.json, EVIDENCE_REGISTRY.md, FINAL_SCIENTIFIC_REPORT.md, README.md, RELEASE_FILE_MANIFEST.csv, WEEK8_COMPLETION_REPORT.md, validation/INTEGRATION_CANDIDATE_REPORT.md, validation/REGRESSION_RESULTS.json. Chọn bản RC/V5 trên cùng path vì có thêm biên nhận, không tạo bản thứ hai. Raw evidence giữ kho hạn chế theo manifest. Khi có phép tích hợp: dựng nhánh từ main, chọn ba thay đổi hygiene/fixture và tài liệu được duyệt theo nhóm A–E, kiểm scoped diff và replay các ca liên quan nếu mã hoặc môi trường đổi. Không merge RC nguyên trạng chỉ để lấy tài liệu.
