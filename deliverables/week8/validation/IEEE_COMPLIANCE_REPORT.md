# Kiểm tra bản thảo IEEE — W8V3-20261130-7d6cb0ac

**PASS cho biên dịch và số trang, PARTIAL cho hồ sơ nộp.** [PDF tiếng Anh](../IEEE_MANUSCRIPT.pdf) có **6 trang vật lý** theo Windows PDF renderer. Bản HTML/PDF tiếng Việt cũ được giữ làm bản đọc nội bộ.

Nguồn có thể sửa: [IEEE_MANUSCRIPT.tex](../IEEE_MANUSCRIPT.tex). Dùng `\documentclass[conference]{IEEEtran}` theo [IEEE Author Center](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/authoring-tools-and-templates/) và [IEEEtran trên CTAN](https://www.ctan.org/pkg/ieeetran). Chưa chọn hội nghị. Phần affiliation để chờ xác nhận, hai tác giả và giảng viên lấy theo V3. Kiểm tra hình pipeline, bảng E03 và E05, phần giới hạn, Abstract/Keywords, Introduction, Related Work, Proposed Method, Dataset and Experimental Setup, Results and Discussion, Limitations, Conclusion và bibliography.

Nguồn chính: [D-Fire](https://github.com/gaiasd/DFireDataset), [ByteTrack](https://arxiv.org/abs/2110.06864), [RT-DETR](https://arxiv.org/abs/2304.08069), đề cương và các artifact E02–E05. Các số liệu cũ có nhãn historical/provisional hoặc pilot.

Biên dịch cục bộ bằng [Tectonic portable 0.17.0](https://github.com/tectonic-typesetting/tectonic/releases/tag/tectonic%400.17.0) và IEEEtran V1.8b. Lần đầu tải các gói TeX và xuất 4 trang. Đã bổ sung protocol tái lập, ma trận nghiệm thu và tiêu chí staging từ đề cương và nội dung review, giữ dữ liệu định lượng. Bản cuối biên dịch từ cache, exit 0:
```powershell
tectonic IEEE_MANUSCRIPT.tex --outdir <scratch> --keep-logs --only-cached
```
Đã đếm 6 trang bằng cả log và Windows renderer, render toàn bộ trang, xem bố cục, trang tiêu đề, pipeline và bảng. So key cho 8 trích dẫn và figure/table references. Log không báo overfull, thiếu ký tự hoặc unresolved references/citations. Có underfull ở đoạn và ô bảng hẹp; Fontconfig báo fallback ở bước đầu. Hai tên tác giả và tên giảng viên hiển thị có dấu. Trang cuối còn khoảng trắng ở cột phải. Cần GVHD xác nhận affiliation, thứ tự tác giả và yêu cầu của hội nghị trước nộp.

## V8 — bản thảo ứng viên cuối

Kết xuất từ IEEEtran cache cục bộ trên V8, 6 trang theo log Tectonic và cấu trúc PDF. Bổ sung profiler RTSP, hai tải đã đo với bốn luồng và giới hạn engineering. Biên nhận local ghi hash PDF. Phạm vi hội nghị, affiliation và quyền nộp chờ xác nhận.
