# Các điều kiện còn thiếu

## Cần quyết định hoặc bằng chứng của con người

- Chủ dự án xác nhận quyền và nguồn chuẩn AVI/MP4 cho POS_07/08/17/18, làm rõ sửa đổi FIRE/SMOKE của POS_08. Giữ các lượt khóa hợp lệ. Điều phối viên kiểm tra độc lập và cấp phiếu mù cho phần còn thiếu.
- Xác minh nguồn âm 44/45/47/48/49, xử lý bản nháp B của 46, phân xử bất đồng, ký xác nhận độc lập đúng quy trình cho cohort 13 video. Phê duyệt thu hoặc nhận thêm nguồn độc lập để đủ 5 giờ hợp lệ. Giữ VN_NEG_48 ngoài tập nghiệm thu.
- [Hàng đợi điều phối](HUMAN_REVIEW_QUEUE.csv) ghi 38 ca HOLD PTS gồm 14 ca ưu tiên và 22 ca có ngữ cảnh. Đối chiếu bản duyệt trước khi giao việc. Phê duyệt mẫu 192/1.919 ảnh VN cho kiểm tra độc lập. Không giao lại nhóm 95 D-Fire. Quyết định riêng về 149 ảnh hình học và chính sách Test.
- Phê duyệt manifest, lineage checkpoint và replay, cơ chế ký tin cậy, quyền huấn luyện sau khi đủ điều kiện. Không cấp quyền bằng sửa cờ. Phase 3 vẫn khóa.

## Điều kiện kỹ thuật và giới hạn bằng chứng

- [Parity](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/reports/audits/final_closure_v7_1/PARITY_REPORT.md) chưa tái tạo đúng V3 do thiếu hai AVI gốc và khác môi trường. Cần runtime TensorRT native để kiểm tra engine FP16. Không chuyển sang cấu hình CUDA chẩn đoán trong production.
- [Ma trận huấn luyện](TRAINING_EXECUTION_MATRIX.csv) chưa có runner và trọng số R18 được duyệt. Không thay bằng L. Chưa đủ provenance để công nhận run chính thức. Thiếu liên kết nguồn phải lấy từ nhật ký gốc, không suy từ tên tệp.
- Soak dùng publisher tổng hợp. Nghiệm thu hiện trường cần camera thực và quyền thử kênh nhận cảnh báo. Không có kết luận về giao nhận trên điện thoại hoặc độ ổn định dài ngày.
