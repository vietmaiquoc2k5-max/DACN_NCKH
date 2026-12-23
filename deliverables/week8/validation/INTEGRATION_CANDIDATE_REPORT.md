# Review ứng viên tích hợp — W8V3-20261130-7d6cb0ac

**PARTIAL.** Review tĩnh tại `7d6cb0ac38006d9028e0ce0fdc85c8297f766916`. Local `fix-4@0275afeb5456428fe88ea9ca71021404f7ad8a67`. GitHub main `59ad331b9a47c14cb59d4f1b8736e0c6304eac8b`. Candidate chứa main (0 sau/42 trước) và fix-4 (0 sau/25 trước). Commit merge `ca22a6723869bf229321d8c7396d2a11086e4cc6` có parent `1d9807b2e91619a7b0eaa484dfcd11358c0a61cb` và main `59ad331b…`. Sau merge có `a74415c3` (camera/test fallout) và `7d6cb0ac` (Week 5 API và CI dependency).

| Lệnh | Exit / bằng chứng |
|---|---|
| `git status --short`, `git branch --show-current`, `git rev-parse HEAD` | 0, local fix-4, Week 8 untracked. |
| `git fetch origin`, `git ls-remote --symref origin HEAD refs/heads/main refs/heads/fix-4 refs/heads/publish/week6-hardening` | 0, cập nhật candidate từ ca22a672 đến a74415c3. |
| `git log -1` trên ba ref và `git rev-list --left-right --count` cho hai cặp | 0, SHA và số ở trên. |
| `git ls-files -- deliverables/week8`, `git status --short --untracked-files=all -- deliverables/week8`, `git ls-tree -r --name-only <ref> -- deliverables/week8` | 0, tài liệu Week 8 cục bộ untracked, không có trong cây ứng viên. |
| `git diff ca22a672 a74415c3`, `git grep`, `git show`, parse AST Python trên blob đã thay đổi | 0 với các lệnh được dùng để kiểm tra; AST 46 tệp, 0 lỗi cú pháp. Không import hoặc chạy mã ứng viên. |
| `git ls-remote` lặp lại, `git diff a74415c3 7d6cb0ac`, parse AST diff fix-4 → 7d6cb0ac | 0, remote chuyển sang 7d6cb0ac. AST 47 tệp, 0 lỗi cú pháp. |

Graphify bản đồ fix-4 dùng để định vị `MultiCameraManager`; vị trí và hành vi ứng viên đối chiếu lại trực tiếp từ blob. Chưa cần rebuild graph cho review này.

## Ma trận xung đột và rủi ro

| Phạm vi | Bằng chứng tĩnh trên ứng viên | Kiểm tra xác nhận |
|---|---|---|
| 1/12 — Connect / refresh | `web_app.py:94–108` cache resource và `auto_assign_videos=False`. `web_app.py:1372–1374,1975` mở từ action. Nhánh nâng cấp cached instance có stop và clear tại :232–235, nên refresh thường và reload singleton là hai tình huống riêng. | Khởi động từ DB trống/đã có nguồn, bấm layout trước và sau Connect, refresh, xác nhận số worker và lỗi. |
| 2/3 — tracker / reconnect | `src/camera_manager.py:351` xây tracker theo worker, `:1492` có reconnect theo ID. Commit mới sửa join khi stop và persist config trong vòng lặp chọn camera. | Mô phỏng 2 luồng, chỉ ngắt 1, kiểm tra tracker và vòng đời của luồng còn lại. Kiểm tra stop khi thread capture/infer đã thoát hoặc còn sống. |
| 4/5 — class / event | `src/config.py:81` ánh xạ 0 smoke, 1 fire; `src/detector.py:120–135` kiểm metadata. Detector và TemporalVerifier vẫn tách lớp. | Dùng fixture model sai lớp để xác nhận fail; đưa một frame dương và chuỗi xác nhận, kiểm sự kiện chỉ tồn tại sau gate thời gian. |
| 6/7 — matching / fail-closed | `src/week6_event_metrics.py:50–119` nhóm và theo dõi GT/pred dùng một lần, tách duplicate; `src/event_eval.py:687` là điểm vào đánh giá khác cần test contract. `scripts/run_week6_ablation.py:52` đòi cả PASSED và true. Cohort và metric modules mới ở nhánh này cần kiểm missing receipt và exposure null. | Test match cạnh tranh, duplicate, tie, onset, exposure 0, stale receipt và gate false. |
| 8/9 — SQLite / location | `src/notifications.py:116–126,153–188` tạo bảng nếu thiếu, migrate và ghi snapshot theo event ID bằng INSERT OR IGNORE; `src/database.py` có thay đổi, chưa xác thực migration trên DB cũ. | DB fixture phiên cũ, giữ hàng/ID, đổi vị trí sau event rồi đọc lại snapshot và kiểm retry. |
| 10 — Telegram | `src/telegram_alerts.py:447–535` tải queue và lưu event ID/camera; có fallback tra vị trí khi payload cũ thiếu. | Mock sendPhoto và retry sau đổi camera/location, kiểm event ID và snapshot bất biến. Phone receipt là phép đo staging riêng. |
| 11 — API / RTSP | `src/week7_api.py:100–151` bearer, allowlist RTSP và chặn credential inline; compose giới hạn host port loopback. Embedded API có mặc định bind 0.0.0.0. API Web Push browser dùng kiểm tra Origin tại :700–727 khác nhóm route bearer. | Xác nhận bind cấu hình thực tế, quyền đăng ký thiết bị, chế độ fail-closed, chặn host ngoài allowlist, token sai và origin sai bằng mock. |
| Release và dữ liệu | Diff có hai upload MP4, DB benchmark, log Telegram, replay manifest và cấu hình mới. Đây là blocker xuất bản công khai cho đến khi phân loại quyền riêng tư; không tự chỉnh lịch sử. | So manifest công bố theo quyền, quét log redacted và kiểm quan hệ replay với các split. |
| Regression hai commit sau merge | a74415c3 xóa lệnh unittest main dư và imports lặp trong test MT4, còn bốn class tên duy nhất. 7d6cb0ac đổi vị trí module cũ sang `src/domain_adaptation/contracts.py` (R100) rồi re-export API từ package. CI bổ sung pytest. Diff bổ sung này không chỉnh camera, event, API hay Telegram. | Chạy import contract, discovery và test đúng SHA. |

## Bảo mật và regression

- **Cao nếu phát hành công khai.** Cây ứng viên đã chứa media, DB và logs. Kiểm đúng quyền từng blob và lập phạm vi công bố từ manifest. Quy tắc ignore không ẩn tệp đã tracked.
- **Trung bình, snapshot cũ cần xác nhận.** Telegram ưu tiên snapshot theo event ID. Khi thiếu snapshot, `_lookup_event_location` có thể lấy location hiện tại và lưu lần đầu. Với event cũ được retry sau lúc đổi vị trí, mã tĩnh không chứng minh vị trí phản ánh thời điểm sự kiện. Phân biệt record cũ thiếu snapshot với event mới và buộc kiểm tính bất biến bằng fixture migration.
- **Trung bình, matcher đổi semantics có chủ đích.** Diff bỏ ngưỡng BIG_REWARD, tiếp tục augment khi còn đường đến sink. Điều này hướng tới tối đa số cặp trước tối thiểu chi phí. `event_eval.py:832–841` để FAR rỗng khi thiếu giờ âm tính và chặn delay âm về 0. Chạy test tie, cạnh có chi phí lớn, duplicate và cảnh báo sớm để chứng minh hợp đồng hai evaluator. `week6_cohort.py:216–229` cộng interval hợp lệ và chặn chồng lấn trong nguồn.
- **Trung bình, thời gian stop.** Camera stop hiện có join 3/5 giây rồi tối đa 3 giây nữa cho từng thread còn sống. Chưa có thời gian thực đo. Kiểm stop với mock bị chặn, chuyển grid và bảo toàn worker ngoài camera đích.

Đã quét hai blob log Telegram đã thay đổi. Chỉ đếm pattern, không in giá trị. `telegram_test_error.txt` (4.048 byte), `telegram_test_result.txt` (145.420 byte) có 0 kết quả pattern token, URI có credential và nhãn chat/GPS đã kiểm. Kiểm tra mẫu này không thay thế kiểm duyệt toàn bộ blob hoặc quyền công bố. Log, DB và media bị loại khỏi danh sách commit tài liệu.

Regression cục bộ chờ duyệt worktree và lớp test. Xem [môi trường](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/TEST_ENVIRONMENT_REPORT.md) và [receipt regression](REGRESSION_RESULTS.json).

**PASS cho CI của SHA 7d6cb0ac**, [run 46396331397 và job 141771159164](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/46396331397/job/141771159164). Đã đọc summary trong log. Bước audit/Poisson chạy 66 tests trong 6,385 s, OK. Bước `python -m unittest discover tests -p "test_*.py" -v` chạy 390 tests trong 92,544 s, OK với 3 skip. Hai bước có thể trùng test nên không cộng số. Đây là unittest trên Linux/Python 3.10. Pytest-only, mock safety trên Windows/Python 3.11 và staging chưa được xác nhận riêng.

## Xác minh V4

[Git provenance](RC_GIT_PROVENANCE.json) xác nhận merge ref CI dc8c4f1451907c3128d6835840a85195533c61f8 có cùng tree 5c144d3b193dbad015c4a7b8742063513f2fd20d với 7d6cb0ac. [Targeted](RC_TARGETED_TEST_RESULTS.json) chạy các nhóm camera, tracker, temporal, matching, gate, cohort, SQLite, Telegram, security và domain adaptation. Smoke có refresh giữ worker và teardown. Báo cáo V3 ở trên là snapshot lịch sử trước chạy local.

## V5 — commit RC

PR #4 đã merge, main cùng tree với 7d6cb0ac, worktree RC e7962431. Patch fixture/hygiene khớp SHA-256 V4. Pip check exit 0 và freeze không chênh. Tái sử dụng log trước/sau đúng scope, không chạy suite lại khi chỉ đổi tài liệu. [Phương án tích hợp chọn lọc](../INTEGRATION_PLAN.md).
