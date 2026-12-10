# MT2 — Việc còn lại

Đề cương yêu cầu ít nhất bốn mô hình detector và nêu YOLOv8n/s, YOLO11n/s, RT-DETR-R18. Hai họ có checkpoint vật lý khớp SHA là YOLOv8 và YOLO11. V8n còn đủ ba seed vật lý, 11n còn hai. Training execution commit, môi trường, log lệnh đầy đủ, exit code và phê duyệt split theo từng seed vẫn thiếu.

Danh sách lịch sử trong repo ghi RT-DETR-L, trong khi đề cương gọi RT-DETR-R18. Cần chốt cách ánh xạ variant và đối chứng detector thứ tư trước khi training. Nhiều seed của cùng variant chỉ tăng bằng chứng lặp.

- B1 có receipt static color lịch sử, 2153 ảnh test D-Fire và F1 0.02314. Cần receipt color + motion trên coverage chung đã phê duyệt.
- B2 có báo cáo phân loại theo frame lịch sử. Đường dẫn checkpoint chuẩn `models/mobilenetv3_b2.pt` là NOT_FOUND. Cần weights, config, split và classification metrics tương ứng.
- Chốt source, scene lineage và split sau khi đối chiếu exact/near duplicate. Gắn manifest SHA với từng training run và báo cáo evaluation, rồi mới trình nghiệm thu.
