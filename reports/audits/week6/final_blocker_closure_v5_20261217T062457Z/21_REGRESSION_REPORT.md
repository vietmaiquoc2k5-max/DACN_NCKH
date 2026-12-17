# Kiểm thử V5

| Phạm vi | Kết quả | Exit | Bằng chứng |
|---|---|---:|---|
| Studio, M0, preannotation, negative/positive, review độc lập | 62 passed | 0 | [Lệnh, UTC, SHA nguồn](raw/studio_targeted_execution.json) · [Log](raw/studio_targeted_pytest.log) |
| Gate fail-closed, Phase 3 guard, catalog, EOF và cohort | 132 passed, 1 skipped | 0 | [Lệnh và UTC](raw/scientific_targeted_execution.json) · [Log](raw/scientific_targeted_pytest.log) |
| Kiểm tra hẹp M0 Studio V5 | 13 passed | 0 | [Log](raw/studio_v5_targeted.log). Dùng `pytest --noconftest -p no:cacheprovider -q -ra --tb=long tests/test_gt_studio_m0_v5.py tests/test_gt_studio_m0_reviews.py tests/test_gt_studio_negative_exposure.py`. |
| Full suite Windows ngoài sandbox | 1.209 passed, 5 failed, 5 skipped, 0 setup errors, 83 subtests passed, 1 warning | 1 | [Lệnh, UTC, SHA nguồn](raw/full_execution.json) · [Log và traceback](raw/full_pytest.log) |

Năm thất bại hiện tại đều có traceback WinError 1314 từ bước dựng symlink trong `test_validation_gate.py`. Điều này chặn chạy các assertion độc lập về symlink trên máy hiện tại. Full suite vẫn FAIL. Năm skip gồm một ca cohort thiếu quyền symlink, một ca RTSP yêu cầu opt-in và ba ca hardware benchmark yêu cầu opt-in. Lượt chạy ngoài sandbox không còn lỗi setup OpenSSH. Cảnh báo Pydantic hiện diện trong log; không thuộc phạm vi chỉnh sửa.

Các kiểm thử dùng fixture riêng. Các đo đạc SQLite restore và PTS thật là chứng cứ forensic riêng, lưu tương ứng trong báo cáo bảo toàn và receipt PTS. Test pass không cấp quyền Phase 3 hoặc xác nhận khoa học các ca review.
