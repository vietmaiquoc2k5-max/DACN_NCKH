# Quyết định D-Fire Clean V1

| Split | Ảnh | Bbox |
| --- | ---: | ---: |
| Train | 9.037 | 14.063 |
| Validation | 1.793 | 2.909 |
| Test | 2.153 | 2.617 |
| Tổng | 12.983 | 19.589 |

Đối chiếu từ preview V11.1. Overlay giữ 95 quyết định Rounding và 149 quyết định Geometry. Test giữ ảnh, nhãn, split và 27 ca đã được chấp nhận theo PA1. Train và Validation có 0 bbox ngoài biên sau overlay. Strict preview không có nhóm trùng raw/pixel hash qua split theo manifest đã ghim.

| Nhóm cần quyết định | Bằng chứng | Phương án đề xuất | Nếu muốn khôi phục |
| --- | --- | --- | --- |
| Tương đồng gần qua split | 653 nhóm trong V9.1: retain theo đề xuất 132 Train, 182 Validation, 339 Test. Hàng đợi là quarantine proposal | Duy trì cách ly toàn bộ phía hold, pin đúng snapshot strict | Thẩm định nhóm và chứng minh nguồn vật lý độc lập; chỉ xem xét đúng split gốc sau khi chống leakage, giữ Test PA1 |
| Nguồn vật lý chưa chứng minh | 9.060 dòng V9 có trạng thái HUMAN_REVIEW_REQUIRED. Đây là số dòng hồ sơ V9, có thể chồng với các nhóm trên | Duy trì cách ly hiện tại; đối chiếu theo manifest để xác định nguồn nào thực sự nằm trong bản strict | Gắn bằng chứng nhà cung cấp, nguồn ảnh/camera và quyền theo nhóm; tạo phiên bản manifest mới nếu thành viên thay đổi |
| Quyền sử dụng | README upstream phân biệt AoF, WEB và PublicDataset; tệp LICENSE công bố collection theo CC0 và nêu giới hạn về quyền các ảnh tác giả không sở hữu | Phê duyệt nội bộ chỉ trong phạm vi quyền đã xác nhận. Giữ raw dataset ngoài Git/ZIP. Nếu quyền chưa đủ, tiếp tục preview | Thu nguồn gốc và điều khoản từng nhóm liên quan, xử lý quyền riêng tư và phê duyệt phạm vi tái phân phối riêng |

Nguồn chính thức [D-Fire README](https://github.com/gaia-solutions-on-demand/DFireDataset/blob/master/README.md) và [D-Fire LICENSE](https://github.com/gaia-solutions-on-demand/DFireDataset/blob/master/LICENSE). Hồ sơ định danh nhóm ở `DFIRE_OPEN_GROUPS.csv` và hai manifest gốc được ghi trong `INPUT_EVIDENCE.json`.

Phạm vi có thể duyệt là tạo **một bản dataset nội bộ ở đường dẫn riêng**, chỉ với 12.983 mẫu đang pin, các nhãn người đã xác nhận, và Test nguyên byte. Sau đó chạy preflight loader để xác nhận số mẫu/label đọc được. Quyền này không mở Training, Gate hoặc Phase 3. Công cụ materialize V9 cũ chỉ sao nhãn gốc và kiểm geometry chặt cả Test, nên không dùng cho overlay V11.1 và PA1.

