# FireWatch — Sẵn sàng Tuần 7

**Trạng thái** `PARTIAL`, rà soát an toàn từ Tuần 6. Máy có PyTorch CUDA/RTX 4050. Phạm vi chạy thử hiện là tệp cục bộ, chưa có nguồn RTSP cấu hình. Phase 3 tiếp tục `BLOCKED`.

| Phụ thuộc | Hiện trạng | Việc cần trước soak test |
|---|---|---|
| Multi-stream RTSP | Camera manager hỗ trợ reconnect và tracker riêng. `RTSP_STREAMS` và tệp cấu hình RTSP chưa có. | Cấp ≥4 nguồn được phép, ghi FPS từng stream, timeout, reconnect và lỗi mạng. |
| MediaMTX | Không thấy CLI trong PATH. | Chốt phiên bản/config được duyệt và dữ liệu phát thử riêng tư. |
| Telegram Bot / email | Chưa xác nhận đường gửi ảnh đầu-cuối của runtime hiện tại. | Phụ trách phê duyệt test destination và credential. Dùng mock trước, gửi thật chỉ khi được cấp quyền. |
| Dashboard | Streamlit có giao diện 9 ô và điều khiển nguồn. | Xác nhận luồng ≥4 camera, alert ack/dismiss và lỗi hiển thị trên môi trường thử. |
| SQLite | EventDatabase hiện hữu. | DB fixture riêng, test rollback, concurrent alerts và bảo toàn lịch sử. |
| Docker | Chưa thấy Dockerfile root hoặc docker CLI. | Chốt image/runtime, mount video đọc và lưu DB riêng. |
| 2-hour soak | Chưa chạy. | Khóa cấu hình nếu được phê duyệt, xác lập thời điểm bắt đầu/kết thúc, nơi lưu log, giới hạn tài nguyên và kịch bản mất luồng. |

Kế hoạch soak chạy trên staging ít nhất 2 giờ với nguồn đã cấp, theo dõi FPS stream chậm nhất, p95 latency, queue/drop, RAM/VRAM, thời gian hồi phục và gửi cảnh báo thử. Tiêu chí MT5 gồm ≥15 FPS/luồng GPU, ≥5 FPS/luồng CPU backend phù hợp và cảnh báo kèm ảnh đến điện thoại ≤5 giây sau xác nhận. Nghiệm thu chỉ sau đo đầu-cuối và quyền riêng tư cho ảnh minh chứng. Chưa kết nối nguồn thật, gửi thông báo hoặc triển khai production trong phiên này.
