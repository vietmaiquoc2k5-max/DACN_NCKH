# Đối chiếu nhánh và hồ sơ

Đầu phiên fetch xác nhận HEAD tích hợp f918eb0e, main cdb403f8. [Ma trận](SOURCE_CHANGE_MATRIX.csv) dùng Git cherry giữa e3a04c7e và bốn nhánh tham chiếu. Dấu trừ biểu thị patch tương đương, dấu cộng biểu thị patch riêng. Danh sách đường dẫn so sánh blob tại hai đầu nhánh cho các tệp Python/YAML của mỗi commit. Không suy ra mọi thay đổi logic tương đương từ tên tệp. Mốc Tuần 6 mở đầu là 2b206a7d, cập nhật tới 67769c2f trong phiên.

- Nhánh human review e1a48f2a nằm trong lịch sử. Không gộp cơ sở dữ liệu hay trạng thái cá nhân.
- Runtime ở 3a7241d6 đã có profiler, ByteTrack và lifecycle tương ứng trên V7. Không chuyển cohort B+ vào nhánh tích hợp. Duyệt huấn luyện vẫn là điều kiện riêng.
- Nhánh EOF 639eb06a có script xuất biên nhận riêng. Dùng đường kiểm tra giải mã độc lập từ nhánh kỹ thuật mới hơn. Đã sao lưu năm tệp sạch và kiểm tra patch trước khi áp dụng. e3a04c7e yêu cầu PTS, hash, log, phiên bản công cụ và kiểm tra EOF. Probe OpenCV đơn lẻ không xác nhận EOF. Chặn thay manifest, xuất worksheet sang thư mục mới.
- Tích hợp guard huấn luyện theo f600d0cf. Không thay Studio bằng giao diện cần schema D-Fire khác hoặc nhập các quy trình ghi dữ liệu cũ. Không đưa thay đổi nới kiểm tra video dương thiếu sự kiện vào scorer.
- [Đối chiếu tệp](ARTIFACT_COMMANDS.md) và [8.924 dòng](ARTIFACT_RECONCILIATION.csv) tách tồn tại, hash và khả năng xác minh nguồn. Hai checkout fix4-clean giữ nguyên chỉ mục.

[Hàng đợi điều phối](HUMAN_REVIEW_QUEUE.csv) gồm 270 mục mô tả trong SCIENCE_READINESS.md và 40 mục bổ sung từ [V9.2.5](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/67769c2fdde4038db30f72f709811a21ebafcd2b/reports/audits/week6/dfire_final_review_v9_2_5). 32 DRAFT, 5 PENDING và 3 UNCERTAIN. Không đưa lại 55 ảnh đã xác nhận. Đã kiểm tra kho lưu trữ cục bộ, không tìm thấy Studio tháng 12 mới hơn trong thư mục mặc định. Trước khi cấp phiếu mù, đối chiếu head từng revision trong Studio đang sử dụng. Không xem trạng thái điều phối là quyết định về nhãn. Giữ các trường hợp HOLD theo điều kiện đã ghi trong từng dòng.
