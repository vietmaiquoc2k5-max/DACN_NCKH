# FireWatch · Điều phối thoát nạn V1.1

Tính năng hỗ trợ người trực trên máy trạm. Loa mặc định chỉ phát tại máy đó. FireWatch không thay thế hệ thống báo cháy, loa sơ tán chuyên dụng, phương án được duyệt hoặc người phụ trách. Không có điều khiển PCCC, cửa, thang máy, cuộc gọi hay loa IP.

## Phạm vi cảnh báo

Video kiểm thử và camera dùng cùng quy tắc. Lửa hoặc khói đã xác nhận báo ngay. Chỉ nghi ngờ mới chờ tối đa 10 giây. Chỉ video có nhãn **[DIỄN TẬP]** trên Dashboard, lịch sử và Telegram, cùng lời mở đầu diễn tập trên loa. Khi lên cấp 2, trạm phát còi rồi đọc WAV và gửi ảnh qua Telegram nếu kênh đã kết nối và được bật cho camera. Web Push của video vẫn mô phỏng. Xem video trong **Lịch sử sự kiện** hoặc **Video kiểm thử**. Các bản ghi cũ không được phát lại. Trạm tách danh sách tầng của video khỏi camera thật.

## Chuẩn bị

1. Dừng trạm theo quy trình bảo trì. Sao lưu SQLite và kiểm tra bản sao bằng chức năng sao lưu có sẵn. Giữ lại phiên bản chương trình và thư mục WAV tương ứng. Không chạy hai trạm cùng ghi một DB.
2. Cài requirements.txt trong môi trường Python của ứng dụng. Windows dùng pygame 2.6.1 hoặc pygame-ce trên Python 3.14. Khởi động như README. Khi trạm mở DB, ứng dụng tạo thêm bảng nếu thiếu. Không cần thiết lập dịch vụ bên ngoài.
3. Tạo Admin đầu tiên tại Quản trị trạm và đăng nhập. Admin cục bộ chưa đăng nhập không điều khiển được loa. Quản lý mặc định chỉ xem, tiếp nhận và xử lý theo quyền hiện có.
4. Trong Quản lý camera, nhập đúng khu vực và tầng cho từng ID. Có thể gán hàng loạt. Dùng tên nhất quán với sơ đồ. Chỉ đăng sơ đồ và nội dung đã được người có trách nhiệm duyệt. Kiểm tra ngày cập nhật và tầng trước khi dùng. Hệ thống không biết bạn đang đứng ở đâu.
5. Vào **Tổng quan → Điều phối thoát nạn**. Đọc riêng phần nguồn vận hành và video kiểm thử. Mở từng tầng để xem camera, trạng thái AI, hồ sơ, khu vực, thời điểm. Chọn nhiều tầng để xem các sơ đồ cùng lúc. Khi thiếu sơ đồ, thông báo chung vẫn hoạt động. Không suy ra đường đi hay tầng an toàn từ hình ảnh.

## Bật có kiểm soát

1. Vào **Tổng quan → Điều phối thoát nạn → Cấu hình loa và duyệt mẫu tiếng Việt** bằng tài khoản Admin. Chọn tầng rồi bấm **Nghe trước thông báo** tại nơi được phép thử âm thanh. Mẫu bắt đầu bằng câu kiểm tra thiết bị. Bấm **Dừng nghe trước** nếu cần ngắt.
2. Mặc định ALERT phát loa tại trạm và gửi ảnh Telegram cho camera đã bật kênh. Sau khi khởi động trạm, vào **Kết nối Telegram → Kiểm tra kết nối và bật cảnh báo**. Nếu nhập bot và đích nhận qua giao diện, cần nhập lại sau khi khởi động vì trạm chỉ giữ thông tin trong bộ nhớ. Không phải nộp biên bản để gửi ảnh Telegram.
3. Khi Temporal Verifier xác nhận lửa, khói hoặc cả hai, FireWatch chuyển cấp 2 ngay trong giao dịch lưu sự kiện. Chỉ trạng thái nghi ngờ mới báo riêng cho người trực và bắt đầu đếm 10 giây. Nếu xác nhận lửa hoặc khói trong thời gian chờ, hệ thống cập nhật ảnh trong cùng hồ sơ và báo ngay. Nếu hết hạn vẫn chưa quyết định, hệ thống tự nâng cấp.
4. Chế độ LIVE nâng cao giữ bước duyệt của Admin để bật thêm Web Push. Thời gian 10 giây là chính sách thử nghiệm riêng của FireWatch. Hệ thống báo cháy chuyên dụng hoạt động độc lập. Loa laptop chỉ mô phỏng, không điều khiển phần cứng tòa nhà.

## Xử lý trên Dashboard

- **Đã tiếp nhận** ghi nhận người xem và giữ nguyên hạn. **Xác nhận cháy** chuyển cấp ngay. **Báo giả** cần lý do và chỉ có hiệu lực khi giao dịch giành được quyền ghi trước hạn. Đúng hạn và sau hạn, nguồn nâng cấp là AUTO. Người trực phải đăng nhập với quyền Quản lý hoặc Admin.
- Mỗi hồ sơ có một hạn riêng. Cấp 2 phân biệt HUMAN và AUTO. Chỉ Admin kết thúc hồ sơ. Kết thúc không phát thông báo an toàn. Đối chiếu các tầng trên bảng đầu trang và sơ đồ do Admin đăng sau khi duyệt. Không suy luận lối đi từ camera.
- Trạm đọc các tầng có WAV tương ứng, gồm tầng 1 đến 10, trệt, hầm và nhà xe. Tên khác hoặc thiếu được thông báo là chưa xác định. Bảng hiển thị vẫn giữ tên đã lưu.
- Tín hiệu âm thanh phụ thuộc thiết bị và chế độ tắt âm. Còi hoàn thành trước khi phát giọng nói. Xem kết quả chuyển cảnh báo trên bảng đầu trang. QUEUED chỉ ghi nhận bàn giao. Đối chiếu xác nhận của từng dịch vụ trong lịch sử.

## Khôi phục

Máy chủ cần tiếp tục chạy khi đóng trình duyệt. Đồng hồ đếm theo monotonic trong tiến trình, neo vào giờ UTC khi mở trạm. Sau khi khởi động lại dùng deadline SQLite và đồng hồ máy. Nếu đồng hồ lùi đến trước lúc tạo hồ sơ, trạm xử lý ngay. Không thể suy ra chính xác thời lượng mất điện khi giờ máy sai. Kiểm tra đồng hồ trước khi khởi động.

Trạng thái và yêu cầu ba kênh cùng giao dịch. Khi gián đoạn, âm thanh đang phát chuyển UNKNOWN. Hàng đợi mạng dùng khóa duy nhất theo sự kiện và kênh. LIVE chưa bàn giao chuyển HELD khi mất phê duyệt. Yêu cầu quá 60 giây sau hạn chuyển EXPIRED. Kiểm tra HELD, UNKNOWN, EXPIRED, AMBIGUOUS và lỗi thiết bị tại trạm, đối chiếu dịch vụ trước khi can thiệp. Không có cam kết phát hoặc nhận đúng một lần ở thiết bị ngoài. Không chạy hai tiến trình chủ trạm cùng DB.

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

SQLite bổ sung two_level_incidents, two_level_audit, fw_cases, fw_outbox, fw_approvals cùng các bảng cũ voice_announcements, voice_case_closure và chỉ mục. Một dòng mỗi lần xếp lịch đã được worker xử lý. Lệnh đang chờ trong RAM có thể mất trước khi ghi nếu tiến trình bị dừng đột ngột. Tác vụ còn QUEUED/PLAYING trong DB khi mở lại được chuyển UNKNOWN. Không lưu nội dung bí mật hoặc dữ liệu đăng nhập trong bản ghi giọng nói.

Quay lui bằng cách tắt tính năng, dừng trạm, sao lưu DB hiện tại và khôi phục ứng dụng cũ, giữ nguyên các bảng bổ sung. Chỉ khôi phục bản sao DB vào đường dẫn riêng sau khi kiểm tra integrity_check và đối chiếu sự kiện mới phát sinh. Không ghi đè DB đang chạy.

## Nguồn âm thanh

Các tệp assets/audio/vi được kết xuất cục bộ bằng [VieNeu-TTS v3 Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo) với giọng cài sẵn **Mỹ Duyên**, nữ miền Nam, và [MOSS Audio Tokenizer Nano ONNX](https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX). Cả hai kho công bố Apache-2.0. VieNeu-TTS © 2025–2026 Pham Nguyen Ngoc Bao. Không phân phối thư viện tổng hợp, bản sao giọng riêng hay mô hình trong bộ WAV. Nội dung đề xuất của dự án cần phê duyệt trước triển khai. Đã nghe thử câu G, chưa duyệt toàn bộ bộ âm thanh.

Để dựng phiên bản mới, chuẩn bị môi trường riêng với Python 3.14, vieneu 3.7.1, onnxruntime 1.32.0, tokenizers 0.22.2, huggingface-hub 0.36.0, NumPy và soxr. Chuẩn bị cache Hugging Face của hai revision trong manifest, đặt HF_HUB_OFFLINE=1 và chạy `python scripts/build_voice_vi.py THU_MUC_MOI` từ gốc kho. Kết xuất FP32 trên CPU có thành phần ngẫu nhiên. Chương trình từ chối ghi đè. Đối chiếu waveform, văn bản, từ điển, checksum, nghe kiểm tra từng mẫu và duyệt phiên bản cùng mã pin manifest trước khi triển khai. Ứng dụng chỉ giải mã PCM mono 16 bit 22.050 Hz từ tài sản đã ghim.
