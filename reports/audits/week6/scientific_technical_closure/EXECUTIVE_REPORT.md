# Week 6 Scientific and Technical Blocker Closure

Baseline `bb7072055a5b462021876469f8862ae67d150eca`, nhánh `week6/technical-closure-20261208`. Local và remote khớp khi preflight. Đợt này bổ sung hồ sơ tái lập và kiểm thử kỹ thuật. Runtime Studio, protocol, dataset, checkpoint và Ground Truth giữ nguyên.

## Ground Truth và exposure

Snapshot SQLite chỉ đọc có 44 review session, 32 SUBMITTED. Cả 5/5 event dương tính có bản khóa khớp frame ordinal và PTS ffprobe trên đúng hash AVI. POS_08 FIRE là review khóa lịch sử, SMOKE ở head hiện tại. Hash AVI/MP4 đều đã đối chiếu. Chưa có phê duyệt chọn canonical hay căn cứ để ánh xạ timestamp giữa container. POS_07 worksheet offset 80,28 s vượt MP4 stream header 73,88 s và nằm trong AVI strict 80,2802 s. POS_08 offset 25,80 s vượt MP4 stream header 10,706089 s và bằng AVI strict 25,80 s. Interval đã đánh dấu trên frame nguồn được xét riêng. POS_17/18 cũng có độ dài và source hash khác nhau giữa AVI/MP4. `POSITIVE_GT_BLOCKERS.csv`, `raw/POSITIVE_SOURCE_PROBE.json` và `raw/POSITIVE_PTS_READBACK.json` giữ chi tiết.

Trong 13 video cohort âm tính có 8 `NORMAL_EOF` với tổng 1.197,36 giây ứng viên kỹ thuật, 4 `NEEDS_REVIEW` và 1 `DECODE_ERROR`. VN_NEG_44/45/47/49 vẫn cần review sau lần chạy strict mới. VN_NEG_48 giữ kết quả lỗi decode theo pin nguồn khớp. 10 video có bất đồng hiện tại hoặc lịch sử đi vào hàng đợi điều phối phân xử. VN_NEG_46 có B hiện tại DRAFT và khóa lịch sử. Không có cặp trong cohort qua đủ audit marker độc lập, đồng nguồn và attestation. Reviewer độc lập chỉ được cấp `BLIND_VIDEO_ROUTING.csv` sau khi nguồn được duyệt.

Gate công bố `BLOCKED`, `phase_3_eligible=false`, 0/5 positive, 0/13 negative, 0/18.000 giây hợp lệ. Cohort lịch sử 5.046,886667 giây mức kỹ thuật và 19.044,435984 giây danh mục thô có phạm vi khác với 1.197,36 giây strict hiện pin. Khả năng sử dụng phim công khai chỉ là lead. `Street traffic.webm` khớp digest nguồn công bố, có SHA-256 mới, khác hash danh mục âm tính đã kiểm, nhưng strict audit ghi gián đoạn PTS. Phương án dự trù 390 phút thô, 13 lượt thu từ các nhóm nguồn độc lập; để ít nhất 300 phút đạt, tỷ lệ giữ phải đạt 76,923%. Cả đề xuất và nguồn công khai đóng góp 0 giây chính thức. Xem `EXPOSURE_CLOSURE_PLAN.csv` và `HELDOUT_SOURCE_PROPOSAL.json`.

## Dataset, kỹ thuật và nghiên cứu

- Snapshot bbox sau cùng có 182 revision, giữ đủ 141 revision baseline và 53 quyết định lô. Nhóm 95 đạt 95/95 CONFIRM tại thời điểm đọc. Tiến độ phát sinh từ thao tác trực tiếp trong kho reviewer. 149 preview kỹ thuật ở cục bộ; 27 Test khóa.
- Có 463 ảnh D-Fire Train khớp pin ảnh/nhãn trong replay ứng viên. Checkpoint M0/Strategy C khớp hash hiện tại; lineage huấn luyện chính thức còn thiếu.
- ONNX Runtime CPU và OpenVINO CPU qua parity tensor trên 6 fixture, không có detection sau NMS. TensorRT thiếu runtime/CLI; CPU bốn luồng replay lịch sử chưa đạt 5 FPS mỗi luồng và chưa có benchmark RTSP vật lý đủ nghiệm thu GPU.
- M0 xác minh 60/60 nguồn và ảnh pin; 22 ca chờ review, 38 HOLD PTS, 0 lỗi có verdict khoa học đủ bằng chứng. Chuẩn bị 22 clip ngữ cảnh cục bộ, giữ Test audit-only.
- 114 targeted regression đạt. Đã chạy biểu đồ FAR/Recall/Delay và CI trên fixture, không chạy ablation khoa học, operating point selection hay Phase 3. Không chạy lại full regression vì không có thay đổi source sản phẩm.

Chuẩn bị commit bằng chứng riêng, chờ người dùng phê duyệt publication. Kho SQLite, video, checkpoint binaries và ảnh/clip cục bộ nằm ngoài gói commit.
