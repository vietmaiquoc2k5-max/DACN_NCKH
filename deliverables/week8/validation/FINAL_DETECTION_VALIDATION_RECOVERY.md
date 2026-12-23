# FireWatch — Khôi phục provenance và điều kiện đánh giá detection

Ngày 08/12/2026 · `optimization/firewatch-v2` · Source kiểm chứng `6d33e7be2840ca9940319daacfbcaf184a58605c`

**`BLOCKED_PROVENANCE`.** Preflight exit 2 với 0 frame đủ điều kiện. Accuracy 416/640/832, Fire Recall và Smoke Recall chưa đo. [Receipt](DETECTION_VALIDATION_READINESS_RECEIPT.json)

## Checkpoint và lịch sử huấn luyện

- `best.pt` SHA-256 `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`, 6.229.802 byte, giống blob tại lần đưa vào Git `07b5e9935dca5e4101db5493af4f06a60822068a`. Đọc metadata sau khi kiểm hash. Model là YOLOv8n detection, 3.011.238 tham số, lớp `0=SMOKE`, `1=FIRE`. Metadata ghi Ultralytics 8.4.51, ngày `2026-05-20T11:46:55.561469` không kèm múi giờ.
- `project=runs/fire-smoke`, `name=yolov8n-dfire`. Tham số `model` và `resume` cùng trỏ tới `runs/detect/runs/fire-smoke/yolov8n-dfire/weights/last.pt`. Đó là bằng chứng về tham chiếu resume. SHA cha và các lần huấn luyện trước vẫn thiếu. Cấu hình nhúng ghi 50 epoch, 640, batch 16, MPS, seed 0, deterministic, mosaic 1, đóng mosaic 10 epoch, mixup/copy-paste 0. `train_results` chứa 50 dòng epoch 1–50. Checkpoint phân phối có `epoch=-1`, không kèm optimizer hoặc commit huấn luyện. Không có receipt hoàn tất độc lập nối lịch sử này với dữ liệu.
- Kiểm 181 tệp `.pt` trong các thư mục dự án dưới `D:/workspace`. Cả 11 tệp cùng kích thước đều trùng SHA của checkpoint demo. Chúng là bản sao. 15 chỉ mục ZIP đã đọc không có đường dẫn resume hoặc `archive/data.yaml` tương ứng. Tìm kiếm Git và các receipt `args.yaml`/`results.csv`/membership chưa tìm được run có hash cha, YAML đã khóa hoặc danh sách ảnh, hash và nguồn nối được với checkpoint. D-Fire mirror, M0 Week 5 và các run thích nghi miền có lineage riêng. [Model card](../MODEL_CARD.md) · [Artifact recovery](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/ARTIFACT_RECOVERY_REPORT.md)

## Cohort đã đối chiếu

| Cohort | Bằng chứng | Điều kiện còn thiếu |
|---|---|---|
| FireSmokeLabeler | Băm toàn bộ 2.873 ảnh train, 665 ảnh validation và nhãn tương ứng. 19 và 5 tiền tố nguồn theo tên tệp, 0 tiền tố hoặc SHA ảnh giao giữa hai split. Sàng lọc pixel tạo 2.373 cặp ứng viên, thuộc 39 frame validation và một cặp tiền tố nguồn. | Xác minh video gốc, quyền dùng, GT và đối soát các cặp tương tự. Chưa nối được với training membership của checkpoint. |
| D-Fire mirror | Hồ sơ recovery ghi 14.122 train, 3.099 validation và 4.306 test. Danh mục tác giả và mirror khớp theo basename ở cấp split được kiểm. | Chưa biết snapshot `archive/data.yaml` và parent đã dùng ảnh nào. Cần bằng chứng nguồn hoặc alias và quyền sử dụng cho phép đo dự kiến. Test được giữ ngoài evaluator. |
| VN và MT4 | Hồ sơ tổng hợp ghi 3.121 dòng VN, 143 ID video, 0 ID giao split và 1.361 cờ review lịch sử. Đợt MT4 ghi 201 validation đủ điều kiện theo protocol của đợt đó, với hash M0 khác demo. | Quyền footage VN, kiểm chéo độc lập và ràng buộc membership đúng checkpoint chưa đủ. Review lịch sử không tự chuyển thành phê duyệt V2.3. |

Sàng lọc FireSmokeLabeler tái dùng `src.preannotation.match_frames` trên toàn bộ ảnh tracked của hai split. Quy tắc tạo ứng viên dùng ba mức crop, bỏ ảnh ít texture, pHash ≤6, dHash ≤8 và giao histogram màu ≥0,8. Danh sách 39 frame cùng cặp gần nhất được giữ cục bộ ở trạng thái `PENDING`. Toàn bộ số đếm và hash danh sách nằm trong receipt. [Provenance tổng hợp](recovered/scientific_provenance_summary.json)

## Điều kiện mở đánh giá và chọn cấu hình

1. Chủ run cung cấp `args.yaml`, YAML dữ liệu đã dùng, danh sách ảnh và SHA-256, nguồn video hoặc ánh xạ alias, hash checkpoint cha và bằng chứng train/val/test cho từng giai đoạn huấn luyện. Chỉ dùng hồ sơ đã được phê duyệt. Nếu không khôi phục được, giữ V2.3 ở `BLOCKED_PROVENANCE`. Thu cohort mới theo protocol riêng bên dưới cần ngài duyệt và cần chứng cứ độc lập trước khi dùng.
2. Protocol đề xuất để ngài duyệt gồm ghi nguồn có quyền sử dụng và thời điểm thu nhận, khóa video và SHA trước khi trích frame, chia theo video và nhóm cảnh, bảo lưu Test, lấy cả FIRE/SMOKE/âm tính, rồi gán bbox trên từng frame. Một người gán nhãn và người độc lập chấm kiểm chéo theo protocol đã duyệt. Đối soát các cặp nghi tương tự theo video gốc, đối chiếu ảnh/hash với train và reserved Test, lưu phê duyệt dữ liệu, GT và kết luận từng cặp trước khi chốt receipt. Timestamp thu mới là dấu mốc hỗ trợ. Kết luận độc lập cần bằng chứng bổ sung về nguồn/cảnh và thời điểm so với checkpoint.
3. Receipt schema v1 ghi `source_ids_by_split`, `validation_frames` cùng `source_id`, `frame_id`, `image_sha256`, `label_sha256` và `gt_reference`. Bốn tệp bằng chứng ghim `path` và `sha256` gồm `checkpoint_training_membership`, `reserved_test_membership`, `human_gt_review` và `leakage_review`. Membership phải bao phủ `ALL_PROJECT_TRAINING_STAGES`. Human review phải khóa cả ảnh lẫn nhãn, kèm `cross_review_ref` và `usage_approval_ref`. Leakage review phải ghi người duyệt, bằng chứng alias/near-duplicate, 0 ứng viên chưa xử lý và hash của hai inventory cùng validation inventory. Evaluator đối chiếu thêm SHA ảnh với train và Test. Dữ liệu và reviewer giữ trong vùng dữ liệu được phê duyệt.
4. Sau preflight hợp lệ, giữ cùng `best.pt`, validation và thiết bị ở 416/640/832. So mAP/AP từ Ultralytics với Precision/Recall runtime tách riêng tại confidence 0,35, NMS IoU 0,45 và IoU ghép GT 0,50. Dùng 640 làm mốc so sánh đã khai báo. Chỉ chọn kích thước khác khi precision và recall của cả hai lớp cùng mAP50–95 duy trì so với mốc, rồi ưu tiên độ trễ thấp hơn. Chỉ cân nhắc 832 nếu cải thiện được recall ít nhất một lớp và vẫn đáp ứng throughput mục tiêu trên pipeline. Báo bất định theo video khi có đủ nguồn cho ước lượng. Giữ cấu hình provisional khi kết quả chưa phân biệt được các ứng viên.
5. Sau khi có prediction và GT hợp lệ, người duyệt phân loại ứng viên theo lửa nhỏ, lửa giai đoạn sớm, khói mỏng, khói xa, thiếu sáng, nhòe, quá sáng, hơi nước/sương, phản xạ, đèn đỏ/cam và che khuất. Các ứng viên chưa duyệt giữ `PENDING`. Chẩn đoán domain, class imbalance, resolution, confidence/NMS, capture resize và temporal đòi hỏi bằng chứng riêng. Chưa có cơ sở đề xuất fine-tuning.

## Ổn định kỹ thuật

Smoke CUDA bốn RTSP tổng hợp chạy 12.12 s trên đúng SHA source. Cả bốn camera có inference. Reconnect trên một camera sau 1.83 s, ba camera còn lại vẫn xử lý. Kiểm tra SQLite trả `ok` và cleanup ghi 0 worker capture, inference và scheduler. Docker daemon không chạy trong phiên này nên smoke dùng MediaMTX native bind loopback. Targeted test 29 đạt, gồm evaluator, scheduler, rollback và API. **Soak 2 giờ đã chuẩn bị, chưa chạy.**

Lệnh soak đã chuẩn bị cho bốn publisher RTSP staging độc lập và môi trường CUDA đã dùng cho V2.3. Dùng đường dẫn receipt mới cho mỗi lượt. CLI yêu cầu cửa sổ steady-state tối thiểu 7.200 s và thử reconnect sau cửa sổ. JSONL ghi mỗi 5 s, kể cả khi lượt chạy bị gián đoạn. Camera hiện trường và cảnh sinh nhiều track mới cần fixture được duyệt riêng.

```powershell
$env:FIREWATCH_RTSP_HOSTS = '127.0.0.1'
$env:OPENCV_FFMPEG_CAPTURE_OPTIONS = 'rtsp_transport;tcp'
$sources = 1..4 | ForEach-Object { "rtsp://127.0.0.1:18654/cam$_" }
python scripts/profile_firewatch_v2.py --mode rtsp-v23 --soak --backend pytorch-cuda-fp16 --cameras 4 --gpu-imgsz 640 --gpu-batch-size 4 --gpu-batch-wait-ms 2 --warmup-s 30 --measure-s 7200 --reps 1 --rtsp-urls $sources --output runs/final-validation/soak.json
```

Scientific Gate `BLOCKED`, `phase_3_eligible=false`, OP `PROVISIONAL`, MT5 `PARTIAL`, Telegram `DEFERRED_BY_USER`. Chưa có Phase 3, FAR chính thức hoặc quyết định merge `main`.
