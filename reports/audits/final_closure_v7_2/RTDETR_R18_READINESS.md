# RT-DETR-R18 · sẵn sàng thử kỹ thuật

[Model card PekingU](https://huggingface.co/PekingU/rtdetr_r18vd/tree/ac77a11ff0170a41b771c03264987f8ce2b0d753) khai báo Apache-2.0, COCO, RTDetrForObjectDetection. Đối chiếu metadata LFS và SHA-256 của 80.904.152 byte safetensors tải về. Không tái phân phối trọng số. Giấy phép model không cấp quyền dữ liệu dự án.

|Tệp|SHA-256|
|---|---|
|model.safetensors|fe87a5a30f5daf298d10794c7682a63b6107986f97d6a770ba948d89e4340093|
|config.json|8493be71f51a1c0a741f8f71ec151039227579379de7bcba047c0470d9320c3c|
|preprocessor_config.json|ffb4b9461a1dad746be8f0f9c8330ed7743a1ba5fba4f75c232cd281b3d4c64a|

[Runner](../../../scripts/rtdetr_r18.py) kiểm hash, ResNet basic [2,2,2,2] kênh [64,128,256,512], giữ tensor tương thích, khởi tạo lại phần phụ thuộc số lớp. smoke=0, fire=1. Ảnh RGB resize 640² theo processor gốc. Seed 42/123/456, batch 1, AdamW lr 0,0001 và 50 epoch là cấu hình chuẩn bị, cần duyệt trước đối chiếu. Không dùng RT-DETR-L làm đại diện.

[Smoke CUDA](R18.log) chạy một ảnh hình học sinh trong bộ nhớ, loss hữu hạn, backward, optimizer step, validation, lưu và nạp lại cả optimizer lẫn model. SHA là biên nhận tạm, checkpoint fixture không phát hành. Chưa xác nhận tính tương đương số học của hai lần chạy dài khi resume. Đã sửa cảnh báo quá 100 detection của torchmetrics bằng cách chọn top 100 theo score cho COCO AP, độc lập với kiểm parity raw. Không công bố AP fixture.

Chọn epoch tốt nhất theo mAP50–95 validation, giữ epoch sớm khi hòa. Lưu từng epoch mới và hash, từ chối ghi đè. Eval dùng checkpoint được ghim với cùng protocol. P/R micro và từng lớp ghép một-một theo score, confidence ≥0,25 và IoU ≥0,50. AP50, AP50–95 của từng lớp và toàn tập, FPS forward có đồng bộ CUDA. P/R không có mẫu số trả null. Hàm summarize chỉ nhận đủ ba seed khác nhau cùng protocol, SD mẫu, từ chối số thiếu. Chưa chạy chính thức. Không có đường dùng Test trong CLI.
