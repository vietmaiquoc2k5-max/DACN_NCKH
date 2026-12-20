# Điều kiện còn thiếu

**Scientific Gate BLOCKED · phase_3_eligible=false · OP PROVISIONAL.** Không có quyền huấn luyện chính thức. Không nghiệm thu MT1–MT5 toàn phần.

## Dữ liệu và quyết định đã có

[Geometry149 và Test27](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/fa705cf668b3f19a3c9e6c6eac4bf6a4c7787153/reports/audits/week6/geometry149_final_closure_20261219/WEEK6_FINAL_ACCEPTANCE_REPORT.md) xác nhận 149/149 Train, 95/95 Rounding, Test27 PA1 27/27 pin và 0 nhãn Test xuất. Không giao lại. Giữ mọi submission và lock hợp lệ. Không lấy hàng đợi V7.1 làm chỉ thị giao việc mới.

* [Hồ sơ V12.7](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/fa705cf668b3f19a3c9e6c6eac4bf6a4c7787153/reports/audits/week6/v12_7_production_execution/WEEK6_V12_7_PRODUCTION_EXECUTION_REPORT.md) ghi 32 submission khớp revision, chưa có amendment POS_08 tại thời điểm đó. [Cập nhật sau tại fa705cf6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/fa705cf668b3f19a3c9e6c6eac4bf6a4c7787153/reports/audits/week6/v1_0_admin_adjudicator_provisioning/POS08_AMENDMENT_STATUS.json) đã có yêu cầu chỉnh lý POS_08, giữ cả hai bản khóa FIRE và SMOKE revision 2. Trạng thái AWAITING_CANONICAL_AND_HUMAN_APPROVAL. Không yêu cầu nộp lại. Đối chiếu live head trước hành động. [Bàn giao mới](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/fa705cf668b3f19a3c9e6c6eac4bf6a4c7787153/reports/audits/week6/v1_0_admin_adjudicator_provisioning/HUMAN_ACTIONS_REMAINING_ONLY.md) cần chủ dự án xác nhận nguồn canonical POS_07/08/17/18 và nội dung sửa POS_08, hoàn tất phần draft còn thiếu theo vai trò.
* Phân xử độc lập VN_NEG_42/43/50/52/53, kiểm draft 46 và bốn hồ sơ HOLD. 48 cần master sạch. Ngoài cohort, giữ 15 nguồn trùng Train/Test ngoài đề xuất, 33 nguồn còn 6.077,381450 giây kỹ thuật chưa duyệt quyền, nguồn vật lý và split. 0/18.000 giây được chấp nhận. FAR và CI chưa xác định.
* Không chuyển 38 HOLD PTS, không xác nhận 22 ứng viên M0 đã nộp. Cần ledger hợp lệ và ít nhất 50 lỗi đã duyệt. D-Fire cần quyền cho 257 nhóm và quyết định độc lập nguồn. Kiểm tra chéo VN theo mẫu được phê duyệt. dHash không tự chứng minh trùng video.
* Cần biên nhận ràng buộc checkpoint, run ID, source, dataset và quyền. Mất liên kết không thể sửa bằng đổi timestamp hoặc tên. Chưa thu hồi strategy_c_best.pt, chưa có quyền chọn model, khóa OP hay mở Test.

## Kỹ thuật

* Chưa merge Tuần 6. TensorRT native có receipt trên RTX 4050, môi trường tích hợp RTX 3060 thiếu runtime. ONNX CUDA mặc định bật TF32 không đạt parity. Chưa benchmark production DEFAULT tắt TF32. Thiếu hai AVI để tái hiện V3.
* Chưa có thử nghiệm nhận ảnh điện thoại ≤5 s, GPS hiện trường, SMTP thật, camera thực và đánh giá chạy dài ngày. Không có quyền gửi ra ngoài. Video fixture là bản trình diễn kiểm thử, chưa phải bản duyệt hiện trường.
* Symlink Windows thiếu quyền. Dependency lock là snapshot Windows qua pip check, chưa dựng sạch trên máy thứ hai. PowerPoint đã render PDF, chưa kiểm tra thiết bị trình chiếu của hội đồng.
