# FireWatch · Báo cáo tổng kết nghiên cứu khoa học sinh viên V7.1

## 1. Kết luận nghiên cứu

### Phạm vi

Nghiên cứu ứng dụng computer vision để phát hiện và cảnh báo cháy từ camera giám sát. Đề cương 19/10–13/12/2026. Đợt kiểm tra kỹ thuật V7.1 ngày 19/12/2026.

### Nhóm thực hiện

Lê Minh Thiên và Mai Quốc Việt. Giảng viên hướng dẫn ThS. Nguyễn Hữu Trung.

### Kết quả có thể sử dụng

FireWatch đã phát hiện đối tượng trên video, phục hồi khi nguồn truyền gián đoạn và giữ cấu hình camera sau khi tạo lại container. Kết quả về FPS, hàng đợi, hiển thị và parity chỉ có giá trị trong môi trường đã đo.

### Giới hạn khoa học

Hồ sơ PARTIAL. Scientific Gate BLOCKED. Operating Point PROVISIONAL. Không chạy Phase 3, huấn luyện chính thức hoặc đánh giá trên Test trong đợt này. Chưa thể kết luận giảm báo giả hay rút ngắn thời gian phát hiện cháy.

### Cách đọc

MT1–MT4 liên quan dữ liệu, chất lượng phát hiện, sự kiện và thích nghi miền. MT5 đánh giá hiệu năng và chuyển cảnh báo. Cần đối chiếu riêng từng mục với ma trận và biên nhận liên quan.

Nguồn đối chiếu · FINAL_ACCEPTANCE_MATRIX.csv   /   GITHUB_EVIDENCE_INDEX.json

## 2. Từ ảnh camera đến sự kiện

### Dấu hiệu theo thời gian

Khói có thể mờ, lửa có thể phản chiếu. Hơi nước, ánh sáng và chuyển động nền tạo ra các khung hình dễ nhầm. B1 dùng màu và chuyển động, B2 dùng MobileNetV3 ở mức ảnh. Detector trả hộp, lớp và độ tin cậy.

### Theo dõi riêng từng nguồn

ByteTrack nối các quan sát theo từng camera. Mỗi nguồn có tracker và bộ xác minh riêng. Khi dùng chung GPU, kết quả phải trở về đúng yêu cầu và không mang lịch sử của camera khác.

### Quyết định

Bộ xác minh sử dụng bằng chứng K trong N quan sát, biến thiên đặc trưng, vùng loại trừ và khoảng chờ. Thiếu frame làm thay đổi thời gian thực mà cửa sổ K/N bao phủ. Một hộp riêng lẻ không đủ để ghi nhận sự kiện cháy.

### Lịch sử và thông báo

Sự kiện gắn camera, mốc thời gian và bằng chứng. SQLite lưu lịch sử. Hàng đợi gửi thông báo hoạt động tách khỏi suy luận. GPS của trình duyệt chỉ được sử dụng đúng phạm vi đã xác nhận.

### Cơ sở phương pháp

Foggia, Saggese và Vento (2015) kết hợp màu, hình dạng và chuyển động. Zhang và cộng sự (ECCV 2022) đề xuất ByteTrack. Zhao và cộng sự (CVPR 2024) trình bày RT-DETR. D-Fire cung cấp ảnh khói và lửa.

Nguồn đối chiếu · src/detector.py   /   src/camera_manager.py   /   src/temporal_verifier.py

## 3. Dữ liệu và thiết kế thí nghiệm

### MT1 · Tách theo video

Mã video không được xuất hiện ở nhiều tập. Kiểm tra hash trùng và cảnh tương tự trước khi chấp nhận độc lập. Bản xuất Việt Nam có 1.919 mục được duyệt, đề xuất 192 mục kiểm tra chéo. Không tự nâng nhãn, phân công hay đổi membership.

### MT2 · Detector

Đề cương yêu cầu ít nhất bốn mô hình, ba seed, cùng kích thước 640 và ngân sách epoch theo giao thức. Đối chiếu Precision, Recall từng lớp, mAP50, mAP50–95 và FPS. Chưa đủ cơ sở gộp mean ± SD. RT-DETR-L không thay thế R18.

### MT3 · Sự kiện

Ghép một–một theo video, lớp và thời gian. Tính Recall và F1 trên sự kiện. Delay tính từ onset đã duyệt tới thời điểm khớp. FAR bằng số báo giả trên số giờ âm hợp lệ. So sánh cùng checkpoint và quy tắc lấy mẫu.

### Điều kiện khóa

Cần ít nhất 18.000 giây âm, giảm FAR tối thiểu 50%, mất Event Recall tối đa 5 điểm phần trăm và delay trung bình tối đa 10 giây. Chọn ngưỡng trên Val, khóa trước Test. Với 0 giờ hợp lệ, FAR và CI 95% không xác định.

### MT4 · Pilot

Các nhánh fine-tune, freeze và freeze kèm replay 20% chỉ lấy D-Fire Train. Cần cố định M0, seed, tham số, buffer và đo lại hai miền. Pilot lịch sử không đủ lineage để báo điểm chính thức.

Nguồn đối chiếu · SCIENCE_READINESS.md   /   TRAINING_EXECUTION_MATRIX.csv   /   HUMAN_REVIEW_QUEUE.csv

## 4. Độ khớp khi xuất mô hình

### Thiết kế

48 frame từ bốn tệp, 12 frame mỗi tệp. Hai tệp dương khớp nguồn lịch sử. Hai AVI âm cũ chưa tìm thấy, dùng VN_NEG_08 và VN_NEG_11 cho kiểm tra kỹ thuật. Không suy rộng sang toàn bộ mẫu gốc.

### Tiền xử lý

M0, batch một. Letterbox 640, pad 114, RGB NCHW FP32 chia 255. So sánh 8.400 anchor, hai lớp smoke và fire. Kiểm tra trước NMS với giới hạn 0,01 pixel và 0,001 confidence, sau NMS ghép cùng lớp ở IoU tối thiểu 0,99.

### Kết quả

OpenVINO CPU FP32 lệch tối đa 0,005554 px. CUDA tắt TF32 với DEFAULT lệch 0,008789 px. Cả hai đạt bộ thử này. CUDA EXHAUSTIVE tắt TF32 vẫn lệch 0,011353 px. PyTorch FP16 chỉ khớp 44/48 frame sau NMS.

### Giải thích

Tái tạo chiều cao hộp từ logits tại anchor 7998 cho thấy sai lệch đã có trước NMS. Chọn thuật toán cuDNN khác làm thay đổi mức lệch. Các ô confidence thấp vẫn tính vào tiêu chí. Thiếu logits lịch sử để xác nhận cùng nguyên nhân trên từng anchor cũ.

### Giới hạn

DEFAULT là ứng viên. Cần đo tốc độ riêng và kiểm chứng kích thước batch khác. Không xác nhận TensorRT FP16 khi thiếu runtime native. Không tự thay backend triển khai.

Nguồn đối chiếu · PARITY_REPORT.md   /   PARITY.json   /   DFL.json   /   DTYPE.json

## 5. Hiệu năng và độ bao phủ

### RTSP tổng hợp V7

Bốn publisher 30 FPS. CPU ONNX 416 đạt thấp nhất 12,139 FPS, coverage 40,46%. GPU FP16 640 đạt 23,516 FPS, coverage 78,55%. Không so trực tiếp tốc độ hai backend do khác kích thước đầu vào và thời lượng.

### Đếm frame

Coverage lấy số frame xử lý chia số frame thu được trong cùng cửa sổ. Frame bị hoãn do giới hạn FPS cũng có thể bị ghi đè bởi frame mới. Cộng hai bộ đếm sẽ tính trùng.

### Soak CUDA V7.1

Đo 7200,14 giây. Tổng 92,248 FPS, chậm nhất 22,876 FPS, coverage trung bình 76,88%. Nguồn giả lập. Đầu phiên có tải đồng thời. Không kết luận khả năng hoạt động liên tục nhiều ngày.

### Video có nội dung thực

Bốn decoder đọc tệp song song, mỗi luồng chờ suy luận xong mới đọc tiếp. Trong 20,072 giây, 189 frame mỗi luồng hoàn tất. Hai tệp có dự đoán trên 134 và 189 frame. Không dùng số hộp để tính Event Recall.

### Diễn giải

9,416 FPS mỗi luồng trong bài đọc tệp thấp hơn mốc GPU 15 FPS. Cùng thời điểm GPU chạy soak. Khác checkpoint, cách phát và đồng bộ nên chưa tách được tác động của tải hay nội dung.

Nguồn đối chiếu · V7_COUNTERS.csv   /   SOAK_V71.json   /   VIDEO_BENCHMARK.json   /   VIDEO_FRAMES.csv

## 6. Độ tin cậy và triển khai

### Ngắt nguồn

Trong ba lần dừng publisher, treo publisher và dừng broker riêng, thời gian từ phát lại tới sáu frame mới là 5,219 / 6,734 / 5,875 giây. Ba luồng trên broker thứ hai tiếp tục xử lý. Không suy ra khả năng chịu mất broker dùng chung.

### WebSocket

Phiên hiển thị hết hạn khiến JPEG ngừng cập nhật trong khi capture tiếp tục. Danh sách camera đang xem được gia hạn theo tin nhắn và giải phóng khi đóng socket. Không tự Connect khi người dùng mở trang.

### Đo tại Chrome

Client đo thử vẽ bốn canvas trong 12 giây đạt 5,50–5,75 FPS. P95 từ nhận tin đến callback animation frame thứ hai là 37,30 ms. Đây là đại lượng gần đúng cho client, không phải toàn bộ độ trễ từ camera đến màn hình.

### Docker Compose

Kiểm tra Dashboard, API, healthcheck, quyền truy cập và model ONNX chỉ đọc. SQLite khôi phục bốn camera ở trạng thái dừng sau restart và tạo lại container. Kiểm tra nhanh SQLite đạt và không còn tài nguyên của dự án thử.

### Chưa xác nhận

Chưa có phép đo ảnh tới điện thoại trong 5 giây, vị trí camera hiện trường hoặc video demo được duyệt. Phản hồi từ nhà cung cấp chưa xác nhận người dùng đã nhận cảnh báo.

Nguồn đối chiếu · COMPOSE_FINAL.json   /   RTSP_RECOVERY.json   /   DOCKER_E2E_REPORT.md

## 7. Quyết định và bàn giao

### Ghi dữ liệu khoa học

Các entry point cũ bị chặn hoặc xuất candidate riêng. Kiểm tra EOF cần nguồn và log giải mã. Chỉ dùng tài liệu đã duyệt để đưa dữ liệu vào nghiên cứu. Không tự xác nhận reviewer hoặc gộp quyết định.

### Bằng chứng cục bộ

Đối chiếu 181 mục khác revision và 8.743 tham chiếu ngoài Git. Tệp khớp hash và kích thước không tự chứng minh lineage. 8.733 tham chiếu ngoài Git chưa xác minh được đầy đủ liên kết lần chạy.

### Điều phối đánh giá

0/5 sự kiện dương đồng thuận và 0/13 video âm được chấp nhận ở receipt đã kiểm tra. Cần kiểm tra nguồn, tính độc lập và phân xử. Catalog 60 ca có 38 ca HOLD về PTS, đã bao gồm 14 ca được tái kiểm kỹ thuật.

### Trước khi công bố

Đối chiếu revision mới nhất, xác minh quyền sử dụng và phục hồi lineage còn thiếu. Phê duyệt riêng cho huấn luyện và thí nghiệm. Sau khi khóa OP, đo lại trên Test và ghi nhận cả trường hợp bỏ sót.

### Tái lập

Các tệp tham chiếu nằm trong reports/audits/final_closure_v7_1. Dùng SHA trong chỉ mục, đọc điều kiện trong từng receipt và đối chiếu SHA-256 của byte Git. Không tải video hoặc khóa riêng từ nguồn chưa phê duyệt.

Nguồn đối chiếu · REMAINING_BLOCKERS.md   /   COMMANDS_AND_EXIT_CODES.md   /   ARTIFACT_SHA256SUMS.txt
