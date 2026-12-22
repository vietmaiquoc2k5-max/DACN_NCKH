# FireWatch V1 · Báo cáo khi dừng theo yêu cầu

**Chạy ổn trong phạm vi demo bốn luồng video tổng hợp đã thử. Chưa đủ điều kiện nghiệm thu vận hành.** Nhánh main, mã nền 3fffc9defdf321e11ba7e5f6fc8a6055e3b242ec trùng origin/main tại lần kiểm tra đầu. Thay đổi cục bộ chưa commit. git diff --check không báo lỗi. Chưa đóng gói hồ sơ kiểm toán đầy đủ.

Dữ liệu cục bộ tại `runs/voice_evacuation_v1/20261222T0226-main-3fffc9de/`. Dùng selected/final_benchmark.json cho giọng Mỹ Duyên, không dùng final_benchmark.json của giọng thử cũ. Máy RTX 3050 Laptop 4 GB, PyTorch CUDA FP16, ảnh 416, video MJPG tổng hợp, ba lượt mỗi cấu hình, 30 giây làm nóng và 60 giây đo. Đồng hồ Windows nhảy giờ khi đo nền, thời lượng đo bằng đồng hồ monotonic. Xem baseline_benchmark.json, benchmark_comparison.csv và metrics.json.

| Luồng | Sự kiện mô phỏng | FPS chậm nhất trước → sau | p95 ms trước → sau |
|---|---|---|---|
|1|Không|28,95 → 28,98|16 → 16|
|4|Không|28,98 → 28,90|16 → 31|
|9|Không|28,73 → 27,88|47 → 63|
|1|Một|28,97 → 28,95|16 → 16|
|4|Một|28,90 → 28,87|31 → 31|
|9|Một|28,18 → 26,92|62 → 78|
|9|Đa tầng|28,62 → 27,37|47 → 63|

Trung vị ba lượt. FPS đạt mục tiêu GPU trên bốn luồng mô phỏng. Một số p95 vượt mục tiêu tăng tối đa 10%. Chưa đo CPU riêng. Mốc sự kiện bơm mô phỏng đến bắt đầu phát mock p95 khoảng 301 ms. Không đại diện thời gian nghe qua loa thật. Câu G của Mỹ Duyên đã được người dùng nghe rõ và chọn. Chưa duyệt các mẫu còn lại. Chưa thử Telegram thật, loa mất kết nối vật lý hay camera tại tòa nhà. Tự phát mặc định tắt.

Soak INCOMPLETE theo yêu cầu dừng. Mẫu cuối lưu tại 3.060,86/7.200 giây, 613 mẫu, 84 sự kiện, bốn luồng trung bình 28,90–28,91 FPS, không ghi nhận mất kết nối trong mẫu, tối đa một worker âm thanh và một tác vụ chờ. Không ghi nhận lỗi voice/SQLite. Có cảnh báo OpenCV về VP80/WebM, chưa xác minh phát lại clip. Chưa tới mốc reconnect 3.600 giây. Tiến trình thử được kết thúc theo yêu cầu, không đánh giá shutdown từ lượt này. Xem soak_receipt.json và logs/soak.log.

180 kiểm thử mục tiêu qua, mã thoát 0. Bộ đầy đủ Python 3.14 có 1.636 qua, 21 bỏ qua, 6 thất bại, 9 lỗi thiết lập, mã thoát 1. Năm bài thiếu quyền symlink Windows và mười trường hợp thiếu hồ sơ M0 Tuần 6. Xem logs/targeted_final.log, logs/full_final.log, logs/symlinks.log. Giao diện thử hai vai trò ở ba độ phân giải, xem browser.json và screenshots/. Chưa nghiệm thu Scientific Gate, vẫn BLOCKED, OP PROVISIONAL. Không huấn luyện lại checkpoint. Hướng dẫn ở [tài liệu vận hành](../../../docs/VOICE_EVACUATION_V1.md).
