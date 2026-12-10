# P1 · MT2 và provenance

Run \`20261210_150030\` · commit \`5b81e5e244073f3498a61597c026334592a005cf\`


**PARTIAL / NOT_VERIFIED.** Tái kiểm checkpoint và config YOLOv8n seed 42/123/456, YOLO11n seed 123/456. YOLO11n thiếu checkpoint hợp lệ seed 42. Chưa có checkpoint và receipt đầy đủ của YOLOv8s, YOLO11s, RT-DETR-R18. Hồ sơ lịch sử ghi RT-DETR-L và đường dẫn cũ được giữ riêng trong matrix.

- \`mt2_architecture_completion_matrix.csv\` đọc theo \`docs/ke_hoach_trien_khai_tuan_3_den_8.md\`. Đề cương nêu ít nhất bốn detector và ba seed mỗi cấu hình. Hiện có checkpoint vật lý cho hai variant, training receipt đầy đủ 0. \`mt2_training_provenance_gaps.csv\` ghi config/seed, SHA checkpoint/config/epoch CSV và thiếu training commit, dataset/split SHA theo từng run, môi trường, command và exit.
- \`dfire_overlap_investigation.csv\`, \`dfire_screen_receipt.json\` và \`dfire_lineage_receipt.json\` ghi hồ sơ vật lý, SHA và mức phủ manifest Week 5. \`data_dfire.yaml\` định tuyến tới thư mục vật lý. Manifest Week 5 có trường source/scene group cho tập con. Cần hồ sơ nối toàn bộ ảnh Train/Val/Test với nguồn, cảnh và training run đã dùng trước khi chấp nhận độc lập.
- Full split discovery quét 17.221 Train, 4.700 Val, 2.153 Test, exit 0, digest từng thư mục khớp run cũ. Phát hiện 2.547 distinct SHA trùng Train/Val. Các ứng viên dHash vế phải lần lượt 1.851, 978, 750 cho Train/Val, Train/Test, Val/Test. Các ứng viên còn chờ xác minh scene bằng lineage đã duyệt. Dừng nghiệm thu, giữ nguyên membership và file ảnh.
- Xem \`mt2_b1_b2_evidence_gaps.md\` cho hai baseline. Nguồn, phiên bản và SHA tại \`evidence_index.json\` và \`prior_input_sha_verification.json\`.

## Đối chiếu lineage Week 5

2.547 SHA trùng Train/Val tương ứng 2.547 file mỗi vế. Manifest Week 5 có 2.542/2.547 SHA đó. Các dòng sau đếm file bị gắn cờ ở vế phải sau khi nối ứng viên dHash với manifest bằng SHA.

- train / val: 861 ca có ít nhất một cặp được gắn scene ID ở cả hai vế, 0 ca có ứng viên cùng scene ID, 0 ca có ứng viên cùng source ID.
- train / test: 0 ca có ít nhất một cặp được gắn scene ID ở cả hai vế, 0 ca có ứng viên cùng scene ID, 0 ca có ứng viên cùng source ID.
- val / test: 0 ca có ít nhất một cặp được gắn scene ID ở cả hai vế, 0 ca có ứng viên cùng scene ID, 0 ca có ứng viên cùng source ID.

Các ID trên đến từ manifest Week 5. Cần người phụ trách kiểm tra chất lượng nhóm và ràng buộc training split trước khi phán quyết độc lập.
