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
