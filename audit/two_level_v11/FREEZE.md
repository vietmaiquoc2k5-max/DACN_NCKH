# FireWatch V1.1 · Kiểm toán bản đóng băng

**Chưa đề nghị triển khai tự động.** Mã được kiểm tra tại commit `0b5ff427958828f6fefeb708aeb7546a922d809a`, tree `3a2a60986fa43d9331b36b3f74d7c69626721340`. Nhánh cục bộ `backup/firewatch-v1.1-20261223` tách từ `b531ac03bc8dcba99d9106364337d079d35599d9`. Bản kiểm toán giữ nguyên mã chạy.

## Phát hiện cần xử lý

1. **Có thể bỏ sót lửa sau khi bác cảnh báo khói.** Trong mô phỏng, báo giả cho khói rồi chuyển ngay một lần phát hiện lửa đã xác nhận đến cùng camera trong cùng phiên. Hồ sơ giữ FALSE_ALARM và danh sách hoạt động trống. Trong alert_manager.py, trigger_live dùng lại hồ sơ theo camera, tầng và thời điểm thấy gần nhất trong 120 giây. Trong src/two_level.py, confirm_fire chỉ nâng hồ sơ PENDING. Cần tạo hồ sơ mới cho lần xác nhận lửa độc lập sau báo giả và kiểm thử chống lặp theo frame.
2. **Tổng hợp tầng có thể gây nhầm lẫn.** Khi tầng A vẫn có hồ sơ mở, dừng camera A và đặt lại mốc phiên trước khi phát hiện lửa ở B, Telegram giả lập ghi cả A và B. Dashboard lọc phiên tại current_case, còn TwoLevel.send lấy mọi hồ sơ cấp 2 chưa đóng cùng chế độ. Cần phân biệt tầng đang phát hiện với hồ sơ cũ chưa xử lý trên mọi kênh. Không tự đóng hồ sơ khi camera mất kết nối.
3. **Chế độ khởi động cần được duyệt.** TwoLevel khởi tạo ALERT, cho phép loa và Telegram khi đủ cấu hình. Duyệt LIVE kiểm soát phần Web Push bổ sung. VIDEO có thể gửi Telegram thật kèm nhãn. Cần xác nhận chính sách khởi động tại trạm trước khi dùng với camera trực tiếp. Các lần đo bên dưới cô lập thiết bị và mạng.

## Ma trận nghiệm thu

| Phạm vi | Kết quả | Bằng chứng |
|---|---|---|
| Luồng cảnh báo, quyền, thời hạn, khôi phục, âm thanh, Telegram, giao diện | PASS trong 126 ca đã chạy, 17 cảnh báo | freeze_target |
| Báo giả khói rồi xác nhận lửa cùng phiên | FAIL | freeze_inspect |
| Phân biệt tầng mới và tầng thuộc phiên trước | FAIL | freeze_inspect |
| 9 camera giả lập, 3 tầng, 1 chu kỳ | PASS với 9 hồ sơ tự nâng, trễ nhất 31 ms, 9 lượt âm thanh giả lập hoàn tất và 18 yêu cầu mạng mô phỏng | freeze_9cam |
| SQLite | quick_check trả ok, chỉ đọc | freeze_inspect |
| PCM offline | PASS kiểm tra manifest, nội dung, hash và định dạng 32 đoạn. Nguồn giọng theo docs/VOICE_EVACUATION_V1.md, chưa thẩm định lại quyền sử dụng | freeze_assets |
| Ground Truth, checkpoint M0, Operating Point, Temporal Verifier và gate | PASS đối chiếu với 323fc989 và checksum. Scientific acceptance và public release vẫn BLOCKED | freeze_science |
| Hồi quy toàn bộ | FAIL · 6 failed, 1666 passed, 21 skipped, 205826 warnings, 9 errors in 302.13s (0:05:02). Trùng 15 ca lỗi trong candidate_full, gồm 5 lỗi quyền tạo liên kết tượng trưng trên Windows và 10 ca thiếu dữ liệu danh mục Week 6 M0 | freeze_full |
| Soak 2 giờ, camera vật lý, nghe loa, nhận ảnh Telegram thật và Web Push thật | Chưa xác minh trên bản này | Không tính các lượt chạy trước |

Lệnh quan sát freeze_inspect trả 0 khi thu thập thành công, kể cả khi tái hiện lỗi. Trong 45 hồ sơ lịch sử, đối chiếu biên nhận Telegram với outbox cho thấy 27 DELIVERED, 3 AMBIGUOUS, 5 UNAVAILABLE, 4 CANCELLED và 6 SIMULATED. Âm thanh có 7 COMPLETED, 23 PARTIAL, 14 UNKNOWN và 1 CANCELLED. Đây là số liệu tích lũy qua nhiều phiên bản. Không tự gửi lại bản ghi chưa rõ kết quả.

## Đo hiệu năng

Trên cùng mã đóng băng, 45 lần gọi mô phỏng mỗi đường. Luồng cũ freeze_legacy có trung vị 0,7131 ms và tối đa 58,96 ms. Luồng hai cấp freeze_bench có trung vị 0,0385 ms và tối đa 47,88 ms. Đo thời gian trả về của hàm nhận phát hiện khi hồi quy chạy đồng thời. Không suy ra tốc độ suy luận hoặc độ trễ giao nhận. Cả hai log có lỗi tạo clip do không có khung hình thu từ camera. Chưa nghiệm thu ghi clip.

## Tái lập và khôi phục

Chạy từ gốc kho. Mỗi JSON ghi mảng command của tiến trình con, base_sha, run_id, thời gian, mã thoát và SHA-256 log. Dùng trình thông dịch đầu mảng để chạy scripts/audit_two_level.py --name TÊN_MỚI rồi nối toàn bộ mảng command. Hồi quy dùng Python 3.14 với PYTHONPATH trỏ tới runs/voice_evacuation_v1/20261222T0226-main-3fffc9de/work/py314. Các lần khác dùng Python 3.9. Script quan sát nằm trong commit bằng chứng, đọc số liệu tổng hợp từ alerts.db cục bộ trước khi tạo trạm tạm.

Bản sao Git tăng dần nằm tại .git/firewatch-v11-0b5ff42.bundle trên máy kiểm toán, cần commit cha b531ac03bc8dcba99d9106364337d079d35599d9. Lệnh git bundle verify trả 0. SHA-256 là `62852d50f6eb7fab5cba6b6ad9d3a8c4f10b21ed5f921437fddc4f8f7d5c63a7`. Có thể khôi phục trong kho chứa commit cha bằng `git fetch <đường-dẫn-bundle> refs/heads/backup/firewatch-v1.1-20261223:refs/heads/restore-firewatch`. Bản sao chỉ bao gồm thay đổi được Git theo dõi tại commit nguồn.

## Nhật ký chạy

Xem [SHA-256 của các tệp bằng chứng](freeze_sha256.txt).

| Log | Lệnh và metadata | Run ID | Exit |
|---|---|---|---|

| [freeze_9cam](freeze_9cam.log) | [JSON](freeze_9cam.json) | 9dcd55db79d845449836e1d55c46526b | 0 |
| [freeze_assets](freeze_assets.log) | [JSON](freeze_assets.json) | f9a9a6c5fb2d4fb59d5cf136c28d9f06 | 0 |
| [freeze_bench](freeze_bench.log) | [JSON](freeze_bench.json) | 88311d1f98224a9ab2b5f675031fac1c | 0 |
| [freeze_full](freeze_full.log) | [JSON](freeze_full.json) | 1090cb3727684ed9884d67836c66c6b0 | 1 |
| [freeze_inspect](freeze_inspect.log) | [JSON](freeze_inspect.json) | 2e00a9bd637940b5a565dbbac199d2e4 | 0 |
| [freeze_legacy](freeze_legacy.log) | [JSON](freeze_legacy.json) | accfa1cb7140420389f3aa717345801c | 0 |
| [freeze_science](freeze_science.log) | [JSON](freeze_science.json) | df998e5694af4a10a47a33cd8252b038 | 0 |
| [freeze_target](freeze_target.log) | [JSON](freeze_target.json) | 294242458cab4268928d7865d5d91709 | 0 |
