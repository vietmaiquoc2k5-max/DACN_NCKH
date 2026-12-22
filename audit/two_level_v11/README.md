# FireWatch Two-Level V1.1

[Bản đóng băng 0b5ff42 và ma trận nghiệm thu mới](FREEZE.md) ghi nhận hai lỗi còn mở. Các kết quả bên dưới thuộc những bản trước khi đóng băng.

## Lịch sử kiểm thử

Mốc Git cục bộ và GitHub trước chỉnh sửa là `323fc98921dfe0d7aeebbad73e043d752215ee8f`. Thay đổi chưa commit. Mỗi cặp JSON và log cùng tên ghi run ID, lệnh con, mốc gốc, SHA-256 tệp nguồn được đo, thời điểm, exit code và SHA-256 log. Giữ cả những lần chạy lỗi để đối chiếu. Thời lượng soak lấy từ monotonic trong log vì đồng hồ máy và thời gian chạy liên tục có chênh lệch.

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Deadline, tiếp nhận, báo giả, quyền, tranh chấp đúng hạn, khởi động lại không có trình duyệt, thay đổi đồng hồ, Dashboard | PASS trong mô phỏng | candidate_target, 83 đạt gồm cả hồi quy liên quan. tests/test_alarm_response.py tách luồng cũ, tests/test_two_level_integration.py bật lại đường hai cấp |
| Cấp 2, hai hàng đợi bền vững, timeout Telegram, tránh phát lại âm thanh không rõ kết quả | PASS trong phạm vi test | candidate_target, không gửi ra ngoài. Không cam kết exactly-once |
| Toàn bộ regression | CHƯA ĐẠT | candidate_full, 1652 đạt, 21 bỏ qua, 6 thất bại và 9 lỗi. Năm ca symlink WinError 1314 kể cả lần chạy riêng symlink. Mười ca thiếu runs/week6_m0_error_catalog_20261206_ebf22804. Không tạo dữ liệu thay thế |
| Bảo toàn checkpoint M0, Ground Truth v1.1, verifier và Operating Point | PASS kiểm tra tính toàn vẹn | science. Scientific acceptance và public release vẫn BLOCKED |
| Bàn giao sau xác nhận giả lập, 45 sự kiện mỗi lượt | Đã đo | before và candidate_benchmark. Trung vị 0,8812 → 0,0483 ms, tối đa 62,6292 → 50,5959 ms. Không đo suy luận YOLO hoặc thời gian nghe. Không có khung hình liên tục để lưu clip, xem lỗi trong log |
| 9 camera, 3 tầng, 2 giờ | DỪNG THEO YÊU CẦU | soak_2h, exit 1 do chủ động dừng. 53 đợt hoàn chỉnh, 477 hồ sơ, 1583,391 giây monotonic, độ trễ nâng cấp lớn nhất 78 ms. Không cộng dồn lượt cũ |
| Loa và dịch vụ thực, duyệt nội dung, diễn tập hiện trường | CHƯA NGHIỆM THU | Mặc định DRILL, chưa bật LIVE. Loa laptop chỉ mô phỏng, không điều khiển hệ thống PCCC |

## Phạm vi và tái lập

Dùng Python 3.9 trong .venv cho targeted và benchmark. Full dùng .venv-week7-shared Python 3.14 với PYTHONPATH bổ sung runs/voice_evacuation_v1/20261222T0226-main-3fffc9de/work/py314 cho pygame và argon2. Chạy từ gốc kho với cùng trình thông dịch cho trình ghi bằng chứng và lệnh con. Ví dụ `.venv/Scripts/python.exe scripts/audit_two_level.py --name new_run .venv/Scripts/python.exe scripts/audit_two_level.py --seconds 7200`. Bộ ghi tắt kênh ra ngoài và dùng SDL dummy. Bộ mô phỏng tiêm kết quả tại đầu vào sau Temporal Verifier, thay thiết bị, mạng và mã hóa clip. Không chạy lại tự động.

Các lần trước gồm regression lỗi thu thập trên Python 3.9, ui_queue lỗi rerun đã sửa, soak lỗi khi thay manifest, soak_final và candidate_soak còn một yêu cầu READY. Bản cuối bỏ thời gian chờ giữa các lần lấy việc khi hàng đợi chưa rỗng. Chưa thử cắt điện thật, mất kết nối mạng thật hay đo độ trễ người nghe. Sau restart, LIVE chưa bàn giao được giữ HELD để đối chiếu, không tự phát lại. Backend kiểm tra quyền, yêu cầu hồ sơ và lưu hash. Admin đánh giá nội dung hồ sơ.

## Âm thanh

Bộ PCM Mỹ Duyên bổ sung v11_intro, v11_single, v11_multi và v11_unknown từ cache ngoại tuyến. Manifest ghim revision và checksum. Trạng thái duyệt vẫn PENDING. Thẻ [VieNeu-TTS v3 Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo) công bố Apache-2.0 cho preset và cho phép dùng âm thanh tổng hợp. [MOSS Audio Tokenizer Nano ONNX](https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX) được ghi Apache-2.0 trong manifest. Không đóng gói mô hình.

## Chỉ mục lần chạy

| Log | Run ID | Exit | SHA-256 log |
|---|---|---:|---|
| [after.log](after.log) | 5eb289d3ab1e4694a430388e0b9a47b4 | 0 | 362f79035cad57ec043114760a0b6318aceae58c9f0c19684f66d2c9b3660909 |
| [before.log](before.log) | 8995c07075b6454c99e1c18b37fddd8a | 0 | ca488a79c5814967fa84008e477868eaefa5c3aa9db252a09f26b52eebd86df7 |
| [candidate_benchmark.log](candidate_benchmark.log) | fe92069aaef645c89e40b760e8236f2d | 0 | 32d2aec76a3192323ea9fa88f8cb376bcc9e630efce55850395e26db1451f56b |
| [candidate_full.log](candidate_full.log) | 06ee715cac364589b6b5e2f23a486890 | 1 | 46535df52a783acdc2343ff11edb6130cb5741acb89bac3cb08bdc6227a40e3f |
| [candidate_soak.log](candidate_soak.log) | 874c3620793644aa8fc2d94e4f81b3ae | 1 | 0a02e22eb38dca810cfb767b2d89fe60e3d22a9159d9ae154ab9256db5525ed1 |
| [candidate_target.log](candidate_target.log) | 1f50496018e7462b8f07e75877d08ec6 | 0 | 73dd2588cbb64c2062ba7a60d71150756682f7d9cee78f8c0eab13a9ae42aa73 |
| [full314.log](full314.log) | 0d29e9d0ee2d48eaa20c9ba7c3c88c8b | 1 | 95b31f5ae8158c23ba26bd95d13f290116e7ece79adf7a564c76904f44ab4dd1 |
| [regression.log](regression.log) | cd24443019f34abb8f3ca5f0b23c0c10 | 2 | 9dadd7f9c93221b0dba35ff29ae7e2ebddc47f4f65d7db9c08f85ab0919e895c |
| [science.log](science.log) | 8b1f72bba45942bc8f240e66350f1231 | 0 | ce9d1a9ca6c75b1ce823f9bc78c44e3aa3c3c47db7ab21ab9e0562320e51d8c8 |
| [smoke.log](smoke.log) | 7b2f87f2141342eb89c7e2ac2c19ef44 | 0 | 6f4c2835e706859a505a078247da77705d3956d7f84759c0efd5fb736627365a |
| [soak.log](soak.log) | 3bf74ae459064f578a7ac662ed22536f | 1 | 89cfe2caff579d75654f27a7739daaddd1cddf4dfc40e54212c6838759d13466 |
| [soak_2h.log](soak_2h.log) | 6f4994e0d2d94f0787be78c8be669eaa | 15 | db7012c49ff1b8740d0d6d167fa4a64d67002d26e31e0918ca26f85f8ccbf701 |
| [soak_final.log](soak_final.log) | 8b28b34ae1d54b81943f95d5bd8e7b16 | 1 | de5f50c60c28518599811df31070105a369f403bd39f3b1cf9376907e10f3cff |
| [symlink.log](symlink.log) | b52964688a644dc89c4d0f730ac6a7fd | 1 | 3379de145fcb14450874f27ea6da205df3a7e137b53b846059b8c89dbcb4486c |
| [target_final.log](target_final.log) | 86aca29d45774dc68e873842237fa0e4 | 0 | 29860f3d8c21061a160fa25da3ac4f7a011cdbd16f8695cf3fc83fd194b9204e |
| [targeted.log](targeted.log) | 02d4fdaa5da74436abe52c153d494738 | 0 | 97c5724eee27e0b7a9f1ac44614062fcbbfe81cf8e42ad208e99f83202ac2f6b |
| [ui_queue.log](ui_queue.log) | 06bc2d2b4cc0452a84ebcc246da4b9fa | 1 | 0e829e7ce98160524a9824707c7c54f928327770bf16520f50194c5738df8e1a |

## Cập nhật cảnh báo người trực

[operator_10s.log](operator_10s.log) · [Lệnh và nguồn](operator_10s.json) · 2a2f5033d4244c7bae35e4c185d9e42b · exit 0 · SHA-256 efcec2de326816055aae4d20acf908f3e50e93f9d5ec0a169772ddc5c17a11f6

4 ca đạt, 7 ca không chọn. Thử riêng lửa và khói với đồng hồ mô phỏng tại 9,99 giây và đúng 10 giây, thao tác báo giả trên Dashboard và điều hướng. Loa và mạng giả lập. Kết quả regression và soak phía trên thuộc bản trước cập nhật giao diện.
