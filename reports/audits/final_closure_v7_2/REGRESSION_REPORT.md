# Kiểm thử trên nguồn tích hợp

Windows Python 3.11.9. Lượt cuối gồm mã ứng dụng, công cụ và tests ở [6f96f6ae](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/6f96f6ae3b8dd515cb83559013b0a4f8dca0099e), chạy khi các tệp mới còn ở worktree. [Log đã ẩn đường dẫn máy](PYTEST.log). Exit 0, **932 passed, 6 skipped, 1 warning, 83 subtests passed**, 163,00 s. Cảnh báo Pydantic V1 validator tại src/week7_api.py:72. Không sửa API trong đợt này. Hai lượt trước email đạt 928, 6 skipped. Không cộng các lượt.

|Nhóm|Kết quả|Exit|
|---|---|---:|
|[R18, DA, event, B1, guard, tracker](TARGET.log)|101 passed, 40 subtests|0|
|[SMTP mock, thông báo, SQLite, dashboard](SYSTEM.log)|42 passed|0|
|[R18 CUDA](R18.log)|forward, loss, backward, validation, reload|0|
|[B4](PARITY_B4.json)|đo được 4 cấu hình, 1 FAIL về số học|0|
|[Chrome](DEMO.json)|ghi 190 giây, có SUSPECT, FIRE, RECONNECTING và RUNNING sau Reconnect|0|

## Đối chiếu 9 skip V7.1

* Ba test trong test_domain_adaptation chuyển sang tạo cặp ảnh/nhãn tạm nếu thiếu bộ dữ liệu mặc định, giữ nguyên assertion và nhánh dùng dữ liệu sẵn có. Cả ba đã thực thi. Hai test lấy mẫu kiểm 20% tập D-Fire, test tạo danh mục dùng 1% để kiểm I/O. Không chứng minh membership khoa học.
* Một symlink WinError 1314 do tài khoản không có quyền tạo link. Giữ kiểm tra đường dẫn ngoài root và bổ sung test symlink cho CI Ubuntu, không thay quyền Windows.
* Một test yêu cầu strategy_c_best.pt đúng đường dẫn và hash. Không có tệp, không thay checkpoint khác.
* Bốn ca opt-in RTSP và performance 1/4/9 camera vẫn skip trong lệnh mặc định. [Bốn ca đã chạy riêng trên V7.1](../final_closure_v7_1/LIVE.log), 373,26 giây. Giữ bằng chứng vì không đổi runtime. Không tính là bốn ca mới.

GitHub Actions chạy tập con Linux và unittest discovery. Số liệu Windows độc lập. [V7.1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50438862469), [kiểm toán](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50587028160), [R18](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50587187308) đã success. [B4 và Linux guards](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50587517715) success. [CI hệ thống](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50587898890). Tra cứu commit phát hành bằng head_sha của Actions sau push.
