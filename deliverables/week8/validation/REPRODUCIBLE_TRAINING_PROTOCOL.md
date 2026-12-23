# FireWatch — Protocol tái lập huấn luyện checkpoint mới

Ngày 08/12/2026 · `PROPOSED_FOR_APPROVAL` · 0 lượt huấn luyện đã chạy

Protocol dành cho checkpoint mới khi lineage của `best.pt` còn `BLOCKED_PROVENANCE`. Các metric, ngưỡng và gate của đề cương giữ nguyên. [Hồ sơ checkpoint hiện tại](FINAL_DETECTION_VALIDATION_RECOVERY.md)

## Tập dữ liệu và quyền sử dụng

| Nguồn | Vai trò dự kiến | Điều kiện đưa vào run |
|---|---|---|
| D-Fire | Ứng viên ưu tiên cho baseline D-Fire riêng | Tác giả phát hành bộ sưu tập theo CC0 1.0 và liệt kê một số nguồn ảnh bên thứ ba. Lưu nguồn cấp phép theo artifact và phạm vi sử dụng. Khóa bản phát hành, manifest và split đính kèm. Ledger đã lưu hai danh sách tác giả có 17.221 train và 4.306 Test. Mirror cục bộ có 14.122 train, 3.099 validation và 4.306 Test. Xác minh ảnh validation của mirror thuộc train phía tác giả trước khi dùng. Nếu snapshot hoặc ánh xạ còn mâu thuẫn, giữ cohort chờ xác minh. [Bộ dữ liệu tác giả](https://github.com/gaia-solutions-on-demand/DFireDataset) · [Giấy phép](https://github.com/gaia-solutions-on-demand/DFireDataset/blob/master/LICENSE) |
| VN | Ứng viên validation miền Việt Nam hoặc lượt thích nghi miền riêng | Chờ quyền footage, source video IDs, đối chiếu cảnh, GT được người duyệt và cross-review theo đề cương. Dùng đối chiếu 60/20/20 theo video khi cohort mới được phê duyệt. Bảo toàn membership đã khóa của cohort lịch sử. [Hồ sơ recovery](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/ARTIFACT_RECOVERY_REPORT.md) |
| FireSmokeLabeler | Ứng viên chưa được nhận vào training | Chờ quyền footage, cross-review GT và đối soát 39 frame validation có ứng viên trùng nội dung. Các tiền tố theo tên tệp chỉ dùng để gom hàng chờ, cần đối chiếu video gốc. [Hồ sơ cohort](FINAL_DETECTION_VALIDATION_RECOVERY.md) |

## Khóa manifest và kiểm tra leakage

1. Khóa một cohort và một revision trước khi fit. Mỗi frame có `dataset_id`, `dataset_revision`, `split`, `image_path`, `image_sha256`, `label_path`, `label_sha256`, `source_video_id` hoặc định danh ảnh tĩnh của tác giả, `scene_group_id` khi xác định được, `frame_id` hoặc timestamp, `gt_reference`, `human_review_ref`, `rights_ref` và `exclusion_reason`. Với video, giữ SHA video gốc và ánh xạ frame. Hash các manifest, phê duyệt, YAML và encoder checklist. Ghi số ảnh, số video, số hộp mỗi lớp và negatives. Ảnh âm tính dùng label rỗng đã xác nhận.
2. Duy trì video và nhóm cảnh trong cùng split. Với ảnh tĩnh theo split tác giả, ghi source metadata có sẵn cùng các mục chưa xác định và kiểm tra chéo ảnh/hash/cảnh trước khi khóa. Giữ nguyên split D-Fire của snapshot được chọn. Phát hiện overlap ở ranh giới đã khóa thì dừng nghiệm thu cohort và lập biên bản. Test dùng danh sách nguyên bản. Test ảnh và nhãn nằm ngoài trainer và vòng chọn cấu hình.
3. Tái dùng exact SHA và kiểm tra near-duplicate trên từng cặp split bằng fingerprint, sau đó đối soát những ứng viên có rủi ro giao split. Nếu cần thử replay 20% D-Fire, khóa manifest replay thành protocol riêng và chỉ lấy từ train đã duyệt. Mọi split dùng mapping chuẩn `0=SMOKE`, `1=FIRE`, chuyển lớp theo tên đã xác minh trong nguồn và kiểm hình học bbox. Giữ lineage của chuyển đổi. Việc ghép các corpus cần phê duyệt riêng sau đối soát nguồn, lớp và quyền.
4. Human GT có người gán và người kiểm chéo độc lập, biên bản phân xử nếu bất đồng. Các nhóm `PENDING` hoặc `UNCERTAIN` vẫn ở hàng chờ. Dữ liệu đề xuất và riêng tư lưu tại chỗ. Chỉ đưa hash và số đếm tổng hợp lên Git.

## Bảng đối soát human review

Bảng cục bộ `firewatch-final-human-review.local.csv` có 39 hàng, đại diện cho 2.373 cặp do bộ lọc sinh và giữ cặp train gần nhất của mỗi frame. SHA-256 bản đầu `eeb7f2aac976e6cc27aab7cb4f67839943a5ba6511d280d16acaa48060e34c5b`. Bảng gom một cặp tiền tố nguồn vào cùng nhóm đề xuất. Người duyệt xác minh ID video gốc và có thể tách thành nhiều cụm cảnh. Duyệt trên bản sao để lưu lịch sử của bảng nguồn.

| Kết luận | Điều kiện ghi nhận |
|---|---|
| `SAME_SOURCE` | Có bằng chứng hai frame xuất phát từ cùng video gốc hoặc alias của cùng bản ghi. |
| `SAME_SCENE` | Hai nguồn có quan hệ cùng cảnh được người duyệt xác nhận, ví dụ bản quay khác của cùng camera, địa điểm và đoạn sự kiện. |
| `NEAR_DUPLICATE` | Có cặp nội dung gần trùng qua resize, crop, nén hoặc chèn overlay. Nguồn gốc có thể còn chưa rõ. |
| `DISTINCT` | Đã đối chiếu nguồn và cảnh đủ bằng chứng để bác ứng viên. |
| `UNCERTAIN` | Thiếu nguồn, timestamp hoặc cảnh để quyết định. Duy trì trạng thái chờ. |

Với từng `case_id`, điền video IDs, `confirmed_scene_group`, quyết định, người duyệt, thời gian UTC và `evidence_ref`. Một xác nhận trên cặp gần nhất chưa đủ để bỏ qua các cặp còn lại trong cùng nhóm. Đối chiếu video hoặc xuất thêm cặp theo fingerprint khi cần. Quyết định đi vào biên bản độc lập trước mọi đề xuất đổi membership.

## Ma trận huấn luyện đề xuất

| Mục | Giá trị cần khóa trước khi chạy |
|---|---|
| Kiến trúc | YOLOv8n là mốc tích hợp hiện có. YOLO11n là đối chứng cùng loại detection. Chọn bằng validation trên đúng cohort và kiểm runtime cùng điều kiện. [YOLOv8](https://docs.ultralytics.com/models/yolov8/) · [YOLO11](https://docs.ultralytics.com/models/yolo11/) |
| Khởi tạo | Một parent chính thức cho mỗi kiến trúc. Ghi release/tag, asset URL, license, thời điểm nhận, kích thước và SHA-256 kiểm tại chỗ. Bật pretrained theo parent đã được duyệt. Hai ô parent SHA còn chờ. `resume=False`. |
| Ma trận | Hai kiến trúc × ba seed `42, 123, 456`, 50 epoch, `imgsz=640`, cùng input manifest và số epoch. Ghi đủ cả sáu kết quả hoặc blocker từng run. Ngưỡng MT2 theo đề cương giữ như hiện hành. [Thiết kế MT2](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/docs/benchmark_detectors_dfire.md) |
| Khởi điểm để duyệt | `batch=8`, `workers=0` Windows, `device=0`, `amp=True`, `deterministic=True`, `rect=False`, `cache=False`, `fraction=1.0`, `patience=51`, `save_period=1`, `exist_ok=False`. Nếu cần đổi batch do OOM, khóa lại chung cho hai kiến trúc và chạy lại ma trận chính. |
| Optimizer và augmentation | Đề xuất `SGD`, `lr0=0.01`, `lrf=0.01`, `momentum=0.937`, `weight_decay=0.0005`, `warmup_epochs=3`, `cos_lr=False`. Augmentation đề xuất theo thiết kế MT2 gồm `hsv_h=0.015`, `hsv_s=0.7`, `hsv_v=0.4`, `degrees=10`, `translate=0.1`, `scale=0.5`, `fliplr=0.5`, `flipud=0`, `mosaic=1`, `close_mosaic=10`, `mixup=0`, `copy_paste=0`. Chốt cả giá trị mặc định còn lại trong effective config. [Runner MT2](../../../scripts/train_benchmarks.py) |
| Khóa môi trường | Máy đo đã xác minh Python 3.11.9, PyTorch 2.7.1+cu126, torchvision 0.22.1+cu126, Ultralytics 8.4.198 và CUDA GPU RTX 3060 Laptop 6.144 MiB. Tạo môi trường training riêng, `pip check`, khóa `pip freeze --all`, index/wheel và hash, driver/CUDA/cuDNN, OS và thiết bị. `requirements/training.txt` khai báo `numpy<2`, khác môi trường soak đang dùng NumPy 2.4.6. Cần xác minh bộ phiên bản tương thích trước khi duyệt. |

Tái dùng mô hình lưu receipt từ `run_week5_fresh_baseline.py` cho `run_id`, git SHA sạch, manifest SHA, parent SHA, effective args, ảnh thực sự qua batch, UTC start/end, exit code, epoch đã chạy và hash `results.csv` nguyên gốc. Mỗi checkpoint lưu epoch và SHA cùng provenance. Lưu stdout/stderr và mọi OOM. Runner MT2 hiện cho phép tự đổi batch và ghi đè tên, nên cần launcher đã duyệt đảm bảo ma trận và run ID bất biến trước khi fit. [Runner baseline có receipt](../../../scripts/run_week5_fresh_baseline.py)

## Quy tắc lựa chọn khóa trước

1. Đánh giá mọi checkpoint epoch của lượt hoàn tất trên cùng Validation 640. Dùng mAP50–95, mAP50, AP theo lớp và tỷ lệ TP/FP/FN, Recall và Precision tại confidence 0,35, NMS IoU 0,45, match IoU 0,50. Ghi độ trễ trên cùng máy và cấu hình. Với validation Việt Nam có đủ source, báo bất định theo video. Kiểm MT2 theo ngưỡng đã ghi trong đề cương.
2. Trong từng seed, ưu tiên checkpoint đạt ngưỡng validation MT2, sau đó xếp theo Recall thấp hơn trong hai lớp, mAP50–95, Precision thấp hơn trong hai lớp, rồi ưu tiên epoch sớm hơn khi hòa. So kiến trúc trên cả ba seed, dùng cùng thứ tự chỉ tiêu theo trung bình, kèm độ phân tán. Nếu bằng chứng chưa phân biệt được hai kiến trúc, ưu tiên mốc tích hợp YOLOv8n khi các tiêu chí đều đạt. Chọn checkpoint triển khai trong kiến trúc được chọn bằng cùng thứ tự và seed nhỏ hơn khi hòa. Nếu không có candidate hợp lệ, kết luận chưa có mô hình được chọn.
3. Sau khi khóa checkpoint, có thể chạy 416/640/832 trên validation theo thủ tục đã khóa. Duy trì Precision, Recall của cả hai lớp và mAP50–95 so với 640 trước khi cân nhắc độ trễ. Reserved Test giữ tách biệt. Quyết định đánh giá Test sau khóa cần phê duyệt riêng theo phạm vi khoa học.
4. Sau khi duyệt checkpoint được chọn, export ONNX tĩnh, gắn hash PT cha và hash ONNX cùng cấu hình export. Đối chiếu PT/ONNX trên cùng ảnh hợp lệ với cùng preprocess, NMS và class mapping. Ghi dung sai và kiểm tra provider trước khi xem kết quả. ONNX adapter hiện chỉ chấp nhận export 416 đã khóa SHA. Export mới cần cập nhật approval hash và kiểm thử riêng. Đo lại CUDA và ONNX trên cùng fixture RTSP bốn luồng trước bàn giao. [Adapter ONNX](../../../src/onnx_cpu_model.py) · [Benchmark V2.3](PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json)

## Tài nguyên và điểm phê duyệt

GPU đã kiểm có 6.144 MiB VRAM. Ổ D có khoảng 142 GiB trống khi chuẩn bị soak. Các số này xác nhận hạ tầng cục bộ. Training ở 640 sẽ dùng thêm bộ nhớ gradient, optimizer và activation. Đo peak VRAM, RSS, thời gian/batch và bytes/epoch bằng pilot riêng sau khi ngài duyệt. Chỉ ước tính thời gian và dung lượng ma trận sau pilot, ghi phạm vi nguồn và sai số. Giữ seed, cohort, parent SHA và budget đã khóa nếu mở ma trận chính.

Trạng thái chung `PREPARED_AWAITING_APPROVAL`. Hạng mục còn thiếu gồm duyệt cohort và quyền sử dụng, xác nhận human review bắt buộc, hash hai parent và lock môi trường. Accuracy `BLOCKED_PROVENANCE` trên `best.pt`. Scientific Gate `BLOCKED`, `phase_3_eligible=false`, OP `PROVISIONAL`, MT5 `PARTIAL` và Telegram `DEFERRED_BY_USER`.
