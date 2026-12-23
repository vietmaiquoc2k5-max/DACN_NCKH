# FireWatch — Báo cáo kỹ thuật riêng VN_NEG_48

**Ngày kiểm tra** 29/11/2026, Asia/Jakarta (UTC+07:00)\
**Repository** `D:\DACN_NCKH` · `fix-4` · HEAD `cbb0ad362633f6fb0c117695a9a9d3458e8487de`

## Kết quả

`VN_NEG_48` tiếp tục **TRUNCATED_STREAM / không đủ điều kiện FAR**. Đã tái lập lỗi khi đọc dữ liệu H.264 trên đúng tệp nêu trong manifest. Chẩn đoán này xác lập hiện tượng ở tệp hiện tại. Nguyên nhân trong quá trình thu hoặc bàn giao nguồn chưa được xác minh.

| Mục | Bằng chứng |
|---|---|
| Tệp | `datasets/negative_videos/VN_NEG_48.mp4` |
| SHA-256 tính lại | `d1d098b094d507acf1247a25af855d8ee2cd518cb27363f282b774de31354942`, khớp manifest |
| Kích thước | 48.545.679 byte, khớp manifest |
| Split | Validation theo split manifest |
| Metadata OpenCV | 8.445 frame, 30 FPS, 1.920 × 1.080 theo ledger, thời lượng danh nghĩa 281,50 s |
| Giải mã tuần tự OpenCV | 2.533 frame trả về, tương đương 84,43 s tại 30 FPS. Có lỗi NAL và thiếu picture từ decoder |
| Phần thiếu so với metadata | 5.912 frame, khoảng 70,01%, tương đương 197,07 s tại 30 FPS |
| FFmpeg strict decode | `Invalid NAL unit size (4356936 > 211708)`, tiếp theo `missing picture in access unit`. Mã thoát −1094995529 |
| FAR admissible | 0,00 s |

Kỹ thuật kiểm tra gồm OpenCV `CAP_FFMPEG`, đếm các lượt `grab()` thành công đến khi dừng, và FFmpeg với thiết lập sau. `null` nhận đầu ra giải mã, không tạo video kết quả.

```powershell
.\.venv\Scripts\ffmpeg.exe -nostdin -v error -xerror -threads 4 -i datasets/negative_videos/VN_NEG_48.mp4 -map 0:v:0 -an -fps_mode passthrough -f null -
```

Ledger ghi 281,50 giây từ metadata và manifest âm tính ghi 84,43 giây tương ứng phần giải mã. Hai đại lượng mô tả hai đầu vào khác nhau của kiểm toán. Không đưa phần giải mã 84,43 giây vào FAR. [Manifest âm tính](../../../data/negative_videos_manifest.json) · [Split manifest](../../../datasets/vn_dataset/split_manifest.csv) · [Manifest review](runs/audits/week6/validation_negative_review_manifest.csv) · [Integrity ledger](runs/audits/week6/negative_video_integrity_manifest.csv)

## Đề xuất xử lý

1. **HUMAN REQUIRED.** Giữ tệp/manifest lịch sử, xác nhận lý do loại khỏi tập FAR và phê duyệt nguồn thay thế. Nếu có bản gốc đủ byte, định danh nó bằng provenance và SHA riêng trước khi phê duyệt.
2. **AUTO sau phê duyệt.** Đối soát danh tính, decode toàn luồng và kiểm tra split/trùng nguồn trên ứng viên thay thế. Người thẩm định phải xác nhận nội dung âm tính trên chính SHA đã duyệt.
3. **AUTO sau phê duyệt.** Sửa hợp đồng gate để đọc danh sách Validation và danh sách loại trừ được phê duyệt. Bản code hiện tại yêu cầu VN_NEG_48 trong tập hardcode và báo lỗi vì chính tệp bị truncated. Loại đơn thuần một dòng sẽ báo thiếu ID. [Báo cáo bổ sung](../../../FIREWATCH_CODEX_POST_AUDIT_ACTION_REPORT.md)

Tác vụ này không sửa hoặc cắt video, không ghi đè manifest hay thay đổi trạng thái review.
