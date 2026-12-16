# Kết quả regression V3

| Run | Kết quả | Exit | Bằng chứng |
|---|---|---:|---|
| Targeted lần đầu | 411 pass, 6 fail. Một test mới dùng sai tên trường kết quả và được sửa. Năm lỗi còn lại là quyền symlink. | 1 | [Log](raw/targeted_initial.log) |
| Targeted cuối | 433 pass, 5 fail. Cả năm fail tại bước tạo symlink với WinError 1314. | 1 | [Log](raw/targeted_final.log) · [Command](raw/targeted_final.execution.json) |
| Full discovery | 1.189 pass, 81 subtests pass, 5 fail, 6 skip, 20 setup errors. 324,90 s. | 1 | [Log](raw/full_regression.log) · [Command](raw/full_regression.execution.json) |
| Chạy lại hai module Gate/cohort ngoài sandbox | 234 pass, 5 fail, 1 skip. Không tái hiện 20 lỗi setup OpenSSH; 5 lỗi symlink vẫn gặp. | 1 | [Log](raw/native_fixture_retry.log) · [Command](raw/native_fixture_retry.execution.json) |

Host Windows không có quyền symlink cho năm test Gate. Full discovery trong sandbox cũng thất bại ở bước ssh-keygen dựng fixture tổng hợp cho cohort. Retry ngoài sandbox phân biệt được hai nguyên nhân. Không đổi Windows, không xóa assertion hoặc lọc riêng các test fail. Opt-in RTSP và camera benchmark của pytest giữ tắt.

Kết quả tổng thể `FAIL / BLOCKED_ENVIRONMENT` ở các test nêu trên. Source đã chạy là working tree V3 dựa trên 7299b3cb. [Fingerprint theo file](raw/final_test_source.json)
