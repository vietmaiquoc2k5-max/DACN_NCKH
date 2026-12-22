# FireWatch · Điều phối thoát nạn V1

Tính năng hỗ trợ người trực trên máy trạm. Loa mặc định chỉ phát tại máy đó. FireWatch không thay thế hệ thống báo cháy, loa sơ tán chuyên dụng, phương án được duyệt hoặc người phụ trách. Không có điều khiển PCCC, cửa, thang máy, cuộc gọi hay loa IP.

## Phạm vi cảnh báo

Chỉ camera trực tiếp phát cảnh báo. Video ghi sẵn chỉ lưu kết quả ở **Cảnh báo & lịch sử → Video kiểm thử**. Video không phát còi, đọc loa, gửi Telegram hay tham gia danh sách sự cố trực tiếp. Dữ liệu cũ vẫn được giữ lại.

## Chuẩn bị

1. Dừng trạm theo quy trình bảo trì. Sao lưu SQLite và kiểm tra bản sao bằng chức năng sao lưu có sẵn. Giữ lại phiên bản chương trình và thư mục WAV tương ứng. Không chạy hai trạm cùng ghi một DB.
2. Cài requirements.txt trong môi trường Python của ứng dụng. Windows dùng pygame 2.6.1 hoặc pygame-ce trên Python 3.14. Khởi động như README. Khi trạm mở DB, ứng dụng tạo thêm bảng nếu thiếu. Không cần thiết lập dịch vụ bên ngoài.
3. Tạo Admin đầu tiên tại Quản trị trạm và đăng nhập. Admin cục bộ chưa đăng nhập không điều khiển được loa. Quản lý mặc định chỉ xem, tiếp nhận và xử lý theo quyền hiện có.
4. Trong Quản lý camera, nhập đúng khu vực và tầng cho từng ID. Có thể gán hàng loạt. Dùng tên nhất quán với sơ đồ. Chỉ đăng sơ đồ và nội dung đã được người có trách nhiệm duyệt. Kiểm tra ngày cập nhật và tầng trước khi dùng. Hệ thống không biết bạn đang đứng ở đâu.
5. Vào **Tổng quan → Điều phối thoát nạn**. Đọc riêng phần nguồn vận hành và video kiểm thử. Mở từng tầng để xem camera, trạng thái AI, hồ sơ, khu vực, thời điểm. Chọn nhiều tầng để xem các sơ đồ cùng lúc. Khi thiếu sơ đồ, thông báo chung vẫn hoạt động. Không suy ra đường đi hay tầng an toàn từ hình ảnh.

## Bật có kiểm soát

1. Vào **Tổng quan → Điều phối thoát nạn → Cấu hình loa và duyệt mẫu tiếng Việt** bằng tài khoản Admin. Chọn tầng rồi bấm **Nghe trước thông báo** tại nơi được phép thử âm thanh. Mẫu bắt đầu bằng câu kiểm tra thiết bị. Bấm **Dừng nghe trước** nếu cần ngắt.
2. Mặc định loa tự động tắt. Sau khi nghe rõ và duyệt nội dung, chọn bật loa, xác nhận đã duyệt, cho phép tự phát và lưu cấu hình. Phải duyệt lại sau khi khởi động lại trạm. Phát thủ công cần hồ sơ vận hành còn mở và quyền tương ứng.
3. Khi AI xác nhận sự cố mới, còi tại trạm kêu 5 giây nếu không bị tắt âm. Việc lưu ảnh, vị trí và gửi Telegram chạy song song với còi. Sau còi, loa đã duyệt mới đọc tầng và hướng dẫn theo biển chỉ dẫn, dùng thang bộ và không dùng thang máy. Tắt còi không đóng sự cố. Nếu lưu sự kiện lỗi, kiểm tra trạm ngay vì loa và Telegram phụ thuộc vào sự kiện đã lưu.
4. Telegram cần kết nối và bật kênh cho từng camera. Tọa độ và Maps là vị trí camera theo cấu hình. Không có tọa độ thì dùng tầng và khu vực đã biết. Hướng thoát riêng trên web và Telegram chỉ hiển thị khi Admin xác nhận phương án. Phải kiểm tra và duyệt lại nội dung cũ. Loa không suy đoán đường đi cụ thể.

- Tiếp nhận chưa phải xác nhận cháy. AI_CONFIRMED là kết quả AI. HUMAN_CONFIRMED tương ứng ACKNOWLEDGED của trạm. Hồ sơ báo giả được loại khỏi danh sách mở. Kết thúc hồ sơ điều phối cần Admin, mã hồ sơ và trạng thái đã xác nhận. Không có thông báo hết nguy hiểm. Không xóa hồ sơ gốc hoặc chỉnh trực tiếp SQLite để dừng âm thanh.
- Sau khởi động, đối chiếu cả hồ sơ cũ. Hồ sơ còn mở được khôi phục để xem, không xếp lịch phát lại. Nếu hồ sơ cũ thiếu thông tin, kiểm tra lịch sử gốc và đối chiếu với người trực. Không phát thử khi còn hồ sơ vận hành. Tên tầng đã lưu không tự đổi theo camera. UNKNOWN_FLOOR là chưa gán. Tầng 1 đến Tầng 10, Tầng trệt, Tầng hầm, Nhà xe có đoạn đọc riêng. Các tên khác dùng lời chung. Mẫu nhiều tầng liệt kê các tầng có tệp đọc phù hợp. Xem vị trí chi tiết trên màn hình.
- COMPLETED nghĩa là backend hoàn tất lệnh. Cần nghe kiểm tra tại máy để xác minh âm thanh thực tế. Trạng thái Telegram API ACK, điện thoại nhận, người trực tiếp nhận và giọng nói hoàn tất độc lập. Mất mạng không ảnh hưởng đường phát WAV. Thử loa với mạng vật lý bị ngắt cần người phụ trách tại chỗ.

## Cấu hình và xử lý lỗi

| Tham số | Mặc định | Giới hạn hoặc ý nghĩa |
|---|---|---|
| enabled / approved / auto_operational_playback / allow_manager | false | Tắt khi khởi động. Không nạp từ dữ liệu trình duyệt chưa cấp quyền |
| queue_capacity | 32 | 1–64, ưu tiên cao có thể thay việc chờ thấp hơn |
| playback_timeout_seconds | 60 | 20–90 giây, kiểm tra theo chu kỳ khi mixer đang chạy |
| debounce_ms | 250 | 0–500 ms, giữ hạn gom đầu tiên |
| cooldown_seconds | 5 | 1–30 giây cho thông báo cập nhật |
| repeat_interval_seconds | 30 | 10–300 giây chống lặp cùng khóa. Không có vòng tự phát lại |
| backend | local_audio | Thiết bị mặc định, tiếng Việt ngoại tuyến, cố định. Mock chỉ dùng trong kiểm thử |

Khi QUEUE_FULL, FAILED, UNKNOWN, SQLITE hoặc AUDIT_OVERFLOW xuất hiện, kiểm tra nguồn điện, mixer, thiết bị mặc định, quyền ghi, dung lượng, khóa DB và lịch sử. Không suy diễn thành công từ yêu cầu đã xếp hàng. Nếu lỗi checksum, khôi phục bộ WAV cùng manifest và mã phiên bản đã kiểm toán. Không sửa checksum để bỏ qua kiểm tra.

## Bảo trì và quay lui

SQLite bổ sung voice_announcements, voice_case_closure và chỉ mục. Một dòng mỗi lần xếp lịch đã được worker xử lý. Lệnh đang chờ trong RAM có thể mất trước khi ghi nếu tiến trình bị dừng đột ngột. Tác vụ còn QUEUED/PLAYING trong DB khi mở lại được chuyển UNKNOWN. Không lưu nội dung bí mật hoặc dữ liệu đăng nhập trong bản ghi giọng nói.

Quay lui bằng cách tắt tính năng, dừng trạm, sao lưu DB hiện tại và khôi phục ứng dụng cũ, giữ nguyên các bảng bổ sung. Chỉ khôi phục bản sao DB vào đường dẫn riêng sau khi kiểm tra integrity_check và đối chiếu sự kiện mới phát sinh. Không ghi đè DB đang chạy.

## Nguồn âm thanh

Các tệp assets/audio/vi được kết xuất cục bộ bằng [VieNeu-TTS v3 Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo) với giọng cài sẵn **Mỹ Duyên**, nữ miền Nam, và [MOSS Audio Tokenizer Nano ONNX](https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX). Cả hai kho công bố Apache-2.0. VieNeu-TTS © 2025–2026 Pham Nguyen Ngoc Bao. Không phân phối thư viện tổng hợp, bản sao giọng riêng hay mô hình trong bộ WAV. Nội dung đề xuất của dự án cần phê duyệt trước triển khai. Đã nghe thử câu G, chưa duyệt toàn bộ bộ âm thanh.

Để dựng phiên bản mới, chuẩn bị môi trường riêng với Python 3.14, vieneu 3.7.1, onnxruntime 1.32.0, tokenizers 0.22.2, huggingface-hub 0.36.0, NumPy và soxr. Chuẩn bị cache Hugging Face của hai revision trong manifest, đặt HF_HUB_OFFLINE=1 và chạy `python scripts/build_voice_vi.py THU_MUC_MOI` từ gốc kho. Kết xuất FP32 trên CPU có thành phần ngẫu nhiên. Chương trình từ chối ghi đè. Đối chiếu waveform, văn bản, từ điển, checksum, nghe kiểm tra từng mẫu và duyệt phiên bản cùng mã pin manifest trước khi triển khai. Ứng dụng chỉ giải mã PCM mono 16 bit 22.050 Hz từ tài sản đã ghim.
