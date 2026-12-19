# Đối chiếu cấu hình regression

V10.4 dùng `python -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short --basetemp=<FIXTURE>/full tests`. Bằng chứng commit `c144fe52e77b1a5a15c632a528cab17dcc218738` ghi **1.317 passed, 15 skipped, 83 subtests passed**, exit 0. V10.5 bảo toàn kết quả này cho phạm vi `tests/`. Hai thư mục legacy (`week4_recovery_toolkit/tests` và `studio_catalog_fix/studio_catalog_fix`) cũng có trong `pytest.ini::testpaths` nếu chạy pytest không chỉ định đường dẫn. Chúng nằm ngoài lệnh V10.4.

`.github/workflows/ci.yml` tại cùng commit sử dụng `--noconftest -p no:cacheprovider` trong hai bước Gate/Collector của Ubuntu (dòng 58) và Windows (dòng 140). CI dùng danh sách file rõ ràng, Windows còn loại bốn nhóm theo `-k`, và các bước Ubuntu khác tại dòng 46 và 50 chạy với conftest mặc định. V10.4 tái sử dụng cấu hình cách ly của các bước Gate chứ phạm vi và dependency không trùng toàn bộ workflow.

`conftest.py` gốc không đăng ký fixture/hook riêng. Nó chuyển `TEMP`, `TMP`, `YOLO_CONFIG_DIR` và `tempfile.tempdir` về `temp_pytest/`, đồng thời import `src.config` sớm để kích hoạt wrapper `Path.resolve` xử lý `PermissionError`. `--noconftest` bỏ các hiệu ứng khởi tạo đó. `--basetemp` vẫn đặt thư mục cho fixture temporaries của pytest, còn test gọi `tempfile.TemporaryDirectory` có thể dùng thư mục tạm của tiến trình. `pytest.ini` vẫn hiệu lực. Khi đối chiếu bằng cùng đường dẫn `tests`, số node và thứ tự thu thập giống nhau trong hai cấu hình. Kết quả collection không xác nhận tương đương hành vi runtime cho mọi môi trường.

| Đối soát | Lệnh | Kết quả |
| --- | --- | --- |
| Collection không conftest | `python -B -m pytest --noconftest -p no:cacheprovider --collect-only -q tests` | 1.332, exit 0 |
| Collection có conftest | `python -B -m pytest -p no:cacheprovider --collect-only -q tests` | 1.332, exit 0 |
| 10 browser case opt-in | `python -B -m pytest --noconftest -p no:cacheprovider -v -ra --tb=long --basetemp=.tools/v105-browser-tmp tests/test_dfire_v9_2_review.py tests/test_gt_studio_v61_browser.py tests/test_week6_v7_browser.py -k browser` | Xem `SKIPPED_TEST_DISPOSITION.csv` và `raw/BROWSER.log` |
| Retry các ca lỗi trên Edge | `python -B -m pytest --noconftest -p no:cacheprovider -v -ra --tb=long --basetemp=.tools/v105-browser-edge-tmp <nodes>` với danh sách node trong `raw/BROWSER_RETRY.nodes` | Xem `raw/BROWSER_RETRY.log` và `.exit` |

`python` là interpreter `.venv` của repo. Browser tests dùng Chrome thực ở chế độ headless, Playwright cài vào `.tools`, và các fixture tạo repo, SQLite, user và media riêng. `app_server` truyền config/private path của fixture cho process con, bind loopback với cổng hệ điều hành cấp, rồi đóng đúng process fixture. Test player dùng loopback HTTP tương tự. Các biến môi trường trỏ về Studio thật được gỡ khỏi tiến trình test. V10.5 không thao tác trên phiên Studio của reviewer.

15 skip gốc gồm 10 browser, 1 OpenVINO, 1 RTSP và 3 hardware. OpenVINO có lượt chạy riêng V10.4 exit 0 trên cùng fingerprint source. RTSP và hardware giữ `NOT_RUN_WEEK7` cho tới khi môi trường tích hợp sẵn sàng. Log collection, log browser và kết quả riêng cho từng node được giữ cùng manifest.
