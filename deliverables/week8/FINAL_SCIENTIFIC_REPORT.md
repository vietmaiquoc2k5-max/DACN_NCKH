# FireWatch — Báo cáo khoa học cuối kỳ

**Trạng thái nghiệm thu: PARTIAL.** Bản chuẩn bị 30/11/2026. Giai đoạn đề cương 19/10–13/12/2026. Nguồn của từng kết quả nằm trong [sổ bằng chứng](EVIDENCE_REGISTRY.md).

## Mục tiêu và phương pháp

FireWatch khảo sát phát hiện khói/lửa từ camera giám sát và xác nhận theo thời gian để giảm báo động giả. Detector sinh bounding box, lớp và confidence theo frame. ByteTrack liên kết qua thời gian theo camera. Bộ xác nhận dùng cửa sổ k/N và biến động đặc trưng, sau đó tạo sự kiện và chuyển cho dashboard, lưu lịch sử và chuyển cảnh báo khi cấu hình. Phạm vi mã hiện tại được đối chiếu qua E07. Frame detection được chấm bằng mAP. Event Recall/F1 dùng đơn vị sự kiện khớp GT theo quy tắc thời gian. Delay tính từ mốc GT đến xác nhận. FAR tính bằng số sự kiện cảnh báo sai chia giờ âm tính hợp lệ. So sánh phải dùng cùng exposure giữa hai pipeline và báo CI 95% khi đủ dữ liệu.

D-Fire dùng cho mô hình gốc. Khung Việt Nam cần tách theo video và xác thực người gán nhãn. Dương tính cần xác minh độc lập mốc thời gian trên cùng phiên bản clip. Quét ngưỡng trên validation; khóa trước phép thử độc lập. Nhãn tự sinh trong FireSmokeLabeler chỉ phục vụ hỗ trợ gán nhãn. Ngưỡng lịch sử conf 0,35, k/N 3/8, feature 0,02, cooldown 5 s, gap 2 s thuộc OP provisional E03.

## Kết quả đối chiếu đề cương

| Mục tiêu | Ngưỡng gốc | Kết luận và bằng chứng |
|---|---|---|
| MT1 | D-Fire chính, ≥20 video cháy/khói, ≥5 giờ âm tính nhiễu, ≥1.000 frame Việt Nam gán nhãn, ≥10% kiểm chéo | PARTIAL. E02 ghi 0/5 dương tính đồng thuận, 0/13 âm tính duyệt và 0/18.000 giây admissible. Tỷ lệ kiểm chéo cần biên nhận phù hợp. |
| MT2 | ≥4 detector, hai baseline, mục tiêu mAP50 D-Fire test ≥0,75, chỉ số từng lớp, ba seed | PARTIAL. E04 ghi năm run YOLO thuộc hai kiến trúc cùng baseline lịch sử. Chưa có bộ so sánh đầy đủ từng lớp và ba seed cho ≥4 detector. |
| MT3 | Giảm FAR ≥50%, giảm recall ≤5 điểm %, mean delay ≤10 s | PROVISIONAL. E03 ghi FAR giảm 57,39%, 58,4511/h (CI 95% 53,0003–64,3103), 7,2026 giờ lịch sử, event-instance recall 0,7143, F1 0,7576, delay 2,13 s. Video-level recall 0,9583 là chỉ số khác. Không dùng các giá trị này làm FAR chính thức. |
| MT4 | Full fine-tune, freeze backbone, replay 20%; VN +≥5 điểm, D-Fire giảm ≤2 điểm | Pilot chưa đạt. E04 ghi replay +1,58/−3,05 điểm trên so sánh lịch sử, một seed. Hai điều kiện phải đạt đồng thời trên tập được duyệt. |
| MT5 | ≥4 luồng, ≥15 FPS/luồng GPU, ≥5 FPS CPU với backend phù hợp, ảnh tới điện thoại ≤5 s sau xác nhận | PARTIAL. E04 ghi luồng chậm nhất ở phép đo PyTorch 4 file local trung bình 5,05 FPS CUDA và 1,39 CPU. Chưa có bằng chứng tương ứng live RTSP, CPU export, Telegram đầu-cuối hoặc soak ≥2 giờ trong bằng chứng đã đối chiếu. |

## Hiệu lực và nghiệm thu

Các đợt chạy dùng phần cứng, HEAD, splits và định nghĩa sự kiện khác nhau. Với một ban kiểm duyệt, mọi số cần kèm nguồn, phạm vi, trạng thái GT và giới hạn. Chưa thể xác nhận Phase 3, temporal ablation, test với OP khóa hoặc nghiệm thu hệ thống hoàn chỉnh. Ưu tiên xác nhận timeline GT và exposure, truy xuất raw bundle Tuần 6, phân xử khác biệt artifact và chính sách rồi đo staging trên nhánh ứng viên đã kiểm tra. Các quyết định và người duyệt nằm trong [phiếu nghiệm thu](SUPERVISOR_ACCEPTANCE.md).

Đối chiếu V3: temporal ablation NOT_RUN, export BLOCKED_ENVIRONMENT, catalog 60 ứng viên và 0 lỗi được xác minh theo E04. E04 ghi regression rộng 576 passed, 3 failed, 10 skipped, 1 deselected và rerun 44 passed. Các số test này thuộc lần chạy lịch sử, không gán cho candidate. E02 và E03 xác thực riêng từ JSON. FAR và CI chính thức của gate hiện chưa xác định vì mẫu số bằng 0.

Cập nhật V4: regression engineering và smoke fixture có receipt riêng E12–E14. MT1–MT5 giữ phạm vi và status ở ma trận. Chưa chạy Phase 3 hoặc đo mới trên khoa học.

## Cập nhật kỹ thuật V8

Profiler RTSP mô phỏng 4 luồng, nguồn 30 FPS, GPU FP16 RTX 3060 và một cửa sổ khoảng 12 giây cho mỗi cấu hình. Luồng chậm nhất trước/sau: 15,55 → 15,00 FPS. Tổng detector BUSY: 248 → 0. Tổng FPS: 74,94 → 75,26. Đây là kiểm ngắn, chưa đủ protocol nghiệm thu 3 lượt. Soak V6 dừng sau khoảng 1.299 giây của tiến trình đo, thiếu summary và chưa xác nhận 7.200 giây. Kết quả không thay Gate hoặc trạng thái khoa học của ma trận MT1–MT5.

Ở ma trận bản scheduler đầu, đủ ba lượt 60 giây mỗi tải với bốn luồng. Luồng chậm nhất đạt 15,23–15,47 FPS ở nguồn 30 FPS và 7,57–7,86 FPS ở nguồn 15 FPS. Ca hồi quy sau đó xác nhận frame đến sớm bị bỏ vì pacing. Bản sửa giữ frame đến lượt suy luận, có biên nhận riêng. MT5 vẫn PARTIAL.

Sau sửa pacing, ba lượt đủ thời lượng với bốn luồng ghi luồng chậm nhất 16,91–17,41 FPS ở nguồn 30 FPS và 13,04–13,10 FPS ở nguồn 15 FPS. Bản sửa cải thiện luồng chậm nhất ở cả hai tải. Tải 15 FPS vẫn dưới ngưỡng 15 FPS, nên MT5 giữ PARTIAL.

ONNX CPU chọn tường minh qua detector chính thức có luồng chậm nhất 10,70–11,04 FPS ở nguồn 30 FPS và 11,04–11,07 FPS trong ba lượt chạy lại nguồn 15 FPS sau gián đoạn host. Soak native đo 7200,26 giây, luồng chậm nhất 20,42 FPS, SQLite quick_check ok và worker đã dừng. Log soak có lỗi H.264. Kết quả này xác minh riêng thời lượng của cấu hình PyTorch CUDA và phạm vi engineering. MT5 giữ PARTIAL.

Trên nhánh tích hợp cuối `week8/final-integration-closure`, bộ hồi quy đầy đủ đạt 781 passed / 0 failed (exit 0) và đã khắc phục triệt để lỗi H.264 bằng cách bỏ `time.sleep` khỏi vòng lặp đọc RTSP trực tiếp (`src/camera_manager.py`). Kiểm chứng lại 4 luồng RTSP đạt 20,74–20,97 FPS/luồng trên GPU FP16 (nguồn 30 FPS) và 10,65–10,86 FPS/luồng trên ONNX CPU; soak liên tục 7200,38 giây đạt tổng 84,31 FPS (chậm nhất 21,04 FPS) với 0 lỗi H.264, 0 MediaMTX slow-reader discard, `sqlite_quick_check=ok` và `worker_cleanup_ok=true`. Gate khoa học vẫn giữ `BLOCKED` và OP giữ `PROVISIONAL`.
