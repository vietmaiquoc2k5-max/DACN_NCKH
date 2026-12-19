# Kết quả regression V10.6

| Run | Exit | Kết quả pytest |
| --- | --- | --- |
| [baseline-edge](raw/baseline-edge/PYTEST.log) | 1 | 3 failed in 229.93s (0:03:49) |
| [target-chrome-v1](raw/target-chrome-v1/PYTEST.log) | 0 | 3 passed in 167.30s (0:02:47) |
| [target-edge-v1](raw/target-edge-v1/PYTEST.log) | 0 | 3 passed in 184.51s (0:03:04) |
| [acceptance-edge-v1](raw/acceptance-edge-v1/PYTEST.log) | 1 | 1 failed, 9 passed, 26 deselected in 491.31s (0:08:11) |
| [dfire-regression-v1](raw/dfire-regression-v1/PYTEST.log) | 1 | 1 failed, 25 passed, 6 deselected in 31.73s |
| [acceptance-edge-v2](raw/acceptance-edge-v2/PYTEST.log) | 1 | 2 failed, 8 passed, 26 deselected in 420.00s (0:06:59) |
| [dfire-regression-v2](raw/dfire-regression-v2/PYTEST.log) | 1 | 1 failed, 25 passed, 6 deselected in 39.54s |

Browser acceptance Edge: **PARTIAL**.

Regression toàn kho V10.4 không chạy lại vì chỉ thay đổi ba ca kiểm thử browser và không đổi source runtime. Lượt regression phi-browser giới hạn vào module D-Fire liên quan.

Các lệnh nguyên văn, phiên bản trình duyệt, source SHA-256, mốc thời gian và exit code nằm trong thư mục raw của từng lượt. Chi tiết lỗi baseline và bằng chứng trước/sau ở `ROOT_CAUSE.md`.

Benchmark CPU/GPU tiếp tục hoãn tới khi reviewer xác nhận máy rảnh. Scientific Gate vẫn `BLOCKED` và `phase_3_eligible=false`.
