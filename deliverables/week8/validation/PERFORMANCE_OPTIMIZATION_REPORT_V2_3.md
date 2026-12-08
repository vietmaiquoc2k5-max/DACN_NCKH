# FireWatch V2.3 — Độ tin cậy suy luận và kiểm chứng chín camera

Ngày 07/12/2026 · Nhánh `optimization/firewatch-v2`

**Regression PASS · Docker PASS fixture · Accuracy `BLOCKED_DATA`.** Bằng chứng triển khai dài hạn, accuracy và nghiệm thu khoa học vẫn chưa đủ để tích hợp `main`.

## Phạm vi bằng chứng

- Base V2.2 `a9b6f03faa3acf22b5e54d3823a6522419bf6fed`. `origin/main` lúc fetch `3f9ee7d8858c18059e56915224c8f3715382bdb3`. Nhánh V2.2 đi trước 6 commit và đi sau 0 commit. Mỗi lượt ghi SHA đã chạy và hash harness trong [receipt V2.3](PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json).
- SHA source của benchmark có kiểm soát `ac02706d801d5e5e8b0c3362f5c394564dd28d3b`. Source cuối `e771f8b3d1928ad69685fb36f13247e1c9ed4bd2` bổ sung ánh xạ ID JPEG và bộ đếm ACK nhiều client. Docker và regression kiểm tra source cuối. Lượt ONNX 4 camera đầu trên `a65106beaf2977e81f7a4945bfbfe47e568a3571` có provenance riêng.
- Tải RTSP đến từ tiến trình FFmpeg riêng cho từng endpoint, `testsrc2`, hue khác nhau, H.264 640×360 ở 30 FPS, TCP và MediaMTX loopback. Đây là phép đo staging trên một máy. Bằng chứng camera hiện trường và soak V2.3 dài hạn còn thiếu.

## Vòng đời suy luận và trạng thái vận hành

- Trên V2.2, hai test tiêm lỗi xác nhận exception giết worker và kết quả thiếu trả `BUSY` sau timeout. Các điểm còn lại được kiểm tra dưới dạng rủi ro mã nguồn và hợp đồng V2.3. [Log tái hiện](v2_3_evidence/reproduction.log)
- Scheduler giữ tối đa 9 camera chờ và 4 request đang xử lý với profile batch 4. Mỗi camera có tối đa một frame chờ. Frame mới thay frame cũ ở cùng vị trí hàng đợi. Các frame cùng kích thước, confidence và model generation có thể ghép batch. Kết quả gắn với frame ID và generation tương ứng.
- Timeout và cancellation trả kết quả cho bên gọi ngay khi request chuyển sang trạng thái kết thúc. CUDA native đã bắt đầu có thể tiếp tục chạy. Scheduler loại kết quả đến muộn, báo worker stalled quá deadline, và giới hạn thời gian join. Batch=1 là cấu hình chạy tường minh. Việc worker kẹt trong native call đến vô hạn cần restart tiến trình.
- Camera báo độc lập trạng thái kết nối, độ mới capture, sức khỏe AI và số liệu queue. Kết quả sai generation hoặc quá tuổi bị bỏ trước temporal verifier. Hộp trên JPEG dùng đúng frame đã phân tích và hết hạn sau 0,5 s. Bố cục ẩn camera khỏi màn hình vẫn duy trì inference. Kết quả trạng thái đang chạy thiếu AI hợp lệ là `UNKNOWN`.
- Giới hạn bộ nhớ đã kiểm tra trực tiếp áp dụng cho frame chờ và frame đang suy luận. Bản đồ ID trong ByteTrack adapter và lịch sử đặc trưng theo track hiện được dọn khi reset camera/model. Soak dài với cảnh có nhiều track mới vẫn cần để kiểm tra mức tăng RSS trong vận hành.

## Benchmark có kiểm soát

Các lượt 4 camera dùng warm-up 30 s, đo 60 s, ba lượt lặp. CUDA dùng FP16, `imgsz=640`, batch 4, wait 2 ms. ONNX dùng `imgsz=416`, `CPUExecutionProvider` và 8 ORT threads. Mỗi dòng FPS chậm nhất lấy trung bình của luồng chậm nhất qua các lượt hợp lệ. p50/p95 là trung bình của giá trị lớn nhất theo camera trong từng lượt, lấy từ cửa sổ rolling 120 mẫu completion. Receipt ghi `display_fps=null` vì harness không có ACK từ client và lưu SHA của file raw trước chuẩn hóa.

| Backend và số camera | Lượt hợp lệ | Luồng chậm nhất (FPS) | Tổng FPS | Coverage | p50 E2E (ms) | p95 E2E (ms) |
|---|---:|---:|---:|---:|---:|---:|
| V2.2 CUDA · 4 | 3/3 | 23.853 | 95.667 | 79.72% | 39.00 | 63.50 |
| V2.3 CUDA · 4 | 3/3 | 23.930 | 95.970 | 79.96% | 32.00 | 63.00 |
| V2.2 ONNX · 4 | 3/3 | 14.525 | 58.167 | 48.47% | 31.33 | 47.50 |
| V2.3 ONNX · 4 | 3/3 | 14.553 | 58.240 | 48.54% | 31.67 | 62.33 |
| V2.3 CUDA · 1 | 1/1 | 23.840 | 23.840 | 79.47% | 47.00 | 63.00 |
| V2.3 ONNX · 1 | 1/1 | 23.527 | 23.527 | 78.46% | 31.00 | 62.00 |
| V2.2 CUDA · 9 | 1/1 | 23.920 | 216.397 | 80.13% | 62.00 | 79.70 |
| V2.3 CUDA · 9 | 1/1 | 24.004 | 218.301 | 80.86% | 47.00 | 79.70 |
| V2.3 ONNX · 9 | 1/1 | 5.771 | 52.259 | 19.35% | 46.00 | 62.05 |

- GPU · Slowest FPS thay đổi +0.32% so với V2.2 cùng fixture. Ba lượt V2.3 nằm trong khoảng 23.913–23.963 FPS.
- ONNX CPU · Slowest FPS thay đổi +0.19% so với V2.2 cùng fixture. Ba lượt V2.3 nằm trong khoảng 14.146–14.800 FPS.
  p95 tăng từ 47.50 lên 62.33 ms trên phép đo đối chứng. Số liệu hiện có chưa quy mức tăng cho một chặng cụ thể.

Ngưỡng MT5 theo đề cương là ≥15 FPS/luồng GPU và ≥5 FPS/luồng CPU sau tối ưu với ít nhất bốn camera. Mục tiêu stretch 25 FPS/luồng có phạm vi riêng. [Checklist MT5](DEPLOYMENT_ACCEPTANCE_CHECKLIST.md)

- CUDA · Valid steady-state `True`. Startup 9/9, chậm nhất 9.67 s. Worker còn sống 9/9. Completed thấp nhất 605. Timeout 0, lỗi inference 0, decode read failure 0, GPU queue đỉnh lấy mẫu 6, RSS đỉnh lấy mẫu 2180.91 MiB.
  Reconnect thủ công `True` trong 1.64 s. Tiến độ thấp nhất trong tám camera còn lại là 42 inference.
- ONNX CPU · Valid steady-state `True`. Startup 9/9, chậm nhất 11.05 s. Worker còn sống 9/9. Completed thấp nhất 145. Timeout 0, lỗi inference 0, decode read failure 0, GPU queue đỉnh lấy mẫu N/A, RSS đỉnh lấy mẫu 690.32 MiB.
  Reconnect thủ công `True` trong 2.00 s. Tiến độ thấp nhất trong tám camera còn lại là 10 inference.
- V2.2 cũng hoàn tất suy luận trên cả chín nguồn độc lập ở phép đo thay thế. Tình huống `0 FPS` lịch sử dùng chung bốn publisher và chưa tái hiện trong protocol này.
- Đối chứng bổ sung chia bốn publisher cho chín client, warm-up 5 s và đo 10 s. Slowest V2.2 24.274 FPS, V2.3 24.148 FPS. So sánh này giữ lại cửa sổ đo ngắn và kiểm tra ready trước steady-state.
- Các lượt đo ngắn kiểm tra publisher, kết nối, capture, inference và encode theo cấu hình hiển thị. Publisher được giữ khi thử reconnect thủ công. Chưa đo mất kết nối vật lý, CPU contention có kiểm soát hoặc năng lực production.

## Đính chính receipt V2.2

- Với batch 4, bốn camera hiển thị, peak PyTorch allocated lần lượt 165,29 / 171,08 / 176,86 MiB và peak reserved 188 / 194 / 200 MiB. Profiler V2.2 gọi `max_memory_allocated` và `max_memory_reserved` trên tiến trình dùng chung, nên đây là high-water mark từ đầu tiến trình. Device used 475 / 481 / 487 MiB là ba snapshot ở cuối lượt, gồm bộ nhớ toàn thiết bị.
- Dòng ONNX CPU lịch sử ghi 182,65 MiB allocated và 206 MiB reserved ở cả ba lượt, trùng cửa sổ CUDA ngay trước đó. Hai giá trị này là high-water mark còn lại trong tiến trình. Device used 493 / 491 / 491 MiB là snapshot toàn thiết bị. RSS lịch sử là snapshot, lấy sau teardown. V2.3 dùng tiến trình riêng cho từng backend, đặt lại CUDA peak sau warm-up, đo RSS trong cửa sổ và phân biệt device snapshot với sampled maximum. [Receipt V2.2 nguyên bản](PERFORMANCE_BENCHMARK_RECEIPT_V2_2.json)
- Báo cáo V2.2 quy quick sweep chín camera về MediaMTX/CPU. Receipt quick sweep chỉ có số tổng hợp và thiếu mốc ready, camera zero, lỗi decoder, độ sâu scheduler và dữ liệu publisher theo camera. Vì vậy nguyên nhân của `0 FPS` lịch sử chưa xác nhận. [Báo cáo V2.2](PERFORMANCE_OPTIMIZATION_REPORT_V2_2.md)
- Tính lại slowest và tổng FPS từ dữ liệu theo camera, khớp cả 10 lượt đầy đủ trong receipt V2.2. [Đối chiếu V2.3](PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json)

## Chất lượng phát hiện và điều kiện dữ liệu

**`BLOCKED_DATA`.** Run preflight exit 2. `best.pt` khớp SHA `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`. Metadata checkpoint trỏ đến một `archive/data.yaml`, còn `data.yaml` của repo trỏ vào `FireSmokeLabeler/dataset`. Hai đường dẫn chưa chứng minh danh sách frame train ứng với đúng SHA checkpoint. Provenance Week 8 có split theo video và một cohort validation thuộc MT4, song cohort đó tham chiếu checkpoint baseline SHA khác. Chưa có receipt đủ điều kiện cho checkpoint V2.3, bao gồm đối chiếu membership, source ID và GT được người duyệt. [Model card](../MODEL_CARD.md) · [Tổng hợp provenance](recovered/scientific_provenance_summary.json)

Kiểm tra tên 3.538 ảnh tracked trong `FireSmokeLabeler/dataset/images/{train,val}` cho thấy 19 tiền tố nguồn ở train, 5 ở validation và 0 tiền tố trùng, theo quy tắc bỏ hậu tố `_frame<số>.<đuôi>`. Bằng chứng tên tệp chưa xác nhận trùng cảnh hoặc mối liên hệ với membership checkpoint.

Script `scripts/evaluate_firewatch_v23.py` nhận validation receipt khóa theo hash, kiểm tra split theo video, đối chiếu hash ảnh và GT với membership train và phê duyệt của người. Cấu hình 416/640/832 dùng cùng checkpoint và chỉ chạy validation. Output gồm mAP50, mAP50–95, Precision, Recall, AP và Recall theo FIRE/SMOKE, thời gian các bước của detector và hàng đợi `PENDING` cho người review. Precision và Recall của evaluator lấy theo cách tổng hợp của Ultralytics. Hàng đợi review dùng confidence runtime 0,35 và IoU khớp GT 0,5. Chỉ số small-object là N/A cho đến khi có quy trình đánh giá vùng bbox nhỏ và cohort đủ điều kiện. FPS của evaluator có phạm vi detector theo ảnh. Benchmark RTSP đo pipeline camera.

Hàng đợi người duyệt giữ source ID, frame ID, split, SHA checkpoint, prediction và GT reference. Người duyệt có thể gắn nhãn lỗi bỏ sót lửa nhỏ, khói mỏng, khói xa, thiếu sáng, quá sáng, nhòe chuyển động, phản xạ, đèn đỏ/cam, hơi nước/sương, che khuất hoặc cảnh báo giả từ nhiễu. Review status khởi đầu là `PENDING`. Test được giữ ngoài vòng chọn profile.

## Temporal và phạm vi khoa học

Runtime provisional `K=2,N=8`, research provisional `K=3,N=8`. K/N đếm lượt detector hoàn tất, nên khoảng thời gian xấp xỉ của tám mẫu liên tiếp là `7/FPS` khi nhịp đều. Ví dụ 7 khoảng tại 15 FPS khoảng 0,47 s, tại 24 FPS khoảng 0,29 s. `track_buffer=15` đếm bước ByteTrack, nên thời gian lưu tương ứng thay đổi theo số lượt update. Một inference hoàn tất với danh sách rỗng vẫn tiến tracker. Timeout, cancellation và frame bị bỏ qua đi theo đường skip. Timestamp-aware verifier ở trạng thái experimental và tắt mặc định.

`event_gap_sec=2.0` được dùng ở đường đánh giá gộp sự kiện theo giây. Runtime phát cảnh báo qua cooldown per-class 5 s theo timestamp thu khung. Scientific Gate `BLOCKED`, `phase_3_eligible=false`, OP `PROVISIONAL`, MT5 `PARTIAL`, Telegram `DEFERRED_BY_USER`. Phase 3 chưa chạy. FAR và Event Recall chính thức chưa có. [Quy ước V2.1](PERFORMANCE_OPTIMIZATION_REPORT_V2_1.md) · [Báo cáo khoa học](../FINAL_SCIENTIFIC_REPORT.md)

## Kiểm thử và chạy lại

- Targeted exit 0, `27 passed in 9.34s`. [Log targeted](v2_3_evidence/targeted.log)
- Broad exit 0, `840 passed, 5 skipped, 4 deselected, 1 warning in 136.83s (0:02:16)`. [Log broad](v2_3_evidence/broad.log)
- Bản broad đầu phát hiện bốn regression về thống kê completion và dữ liệu lịch sử lúc tạm dừng. Bản source cuối kiểm lại bốn ca đó cùng toàn suite.
- Docker ONNX CPU đã chạy RTSP thực từ publisher tổng hợp. Completion tăng 9 → 96, AI `AI_HEALTHY`, `Disconnect` về `STOPPED`. Hai phiên Chrome cùng render dashboard từ entry point mặc định. Hai WebSocket client nhận ID của JPEG đã encode và server bỏ ACK có frame ID vượt quá frame đã gửi. [Log Docker](v2_3_evidence/docker.log)

```powershell
# Chuẩn bị đúng runtime và trỏ biến ONNX tới export nội bộ đã xác minh SHA.
$env:FIREWATCH_RTSP_HOSTS = '127.0.0.1'
$env:OPENCV_FFMPEG_CAPTURE_OPTIONS = 'rtsp_transport;tcp'
$sources = 1..4 | ForEach-Object { "rtsp://127.0.0.1:18554/cam$_" }
python scripts/profile_firewatch_v2.py --mode rtsp-v23 --backend pytorch-cuda-fp16 --cameras 4 --gpu-imgsz 640 --gpu-batch-size 4 --gpu-batch-wait-ms 2 --pt best.pt --warmup-s 30 --measure-s 60 --reps 3 --rtsp-urls $sources --output gpu-4.json
python scripts/profile_firewatch_v2.py --mode rtsp-v23 --backend onnx-cpu --cameras 4 --onnx $env:FIREWATCH_ONNX_MODEL_PATH --warmup-s 30 --measure-s 60 --reps 3 --rtsp-urls $sources --output cpu-4.json
$sources = 1..9 | ForEach-Object { "rtsp://127.0.0.1:18554/cam$_" }
python scripts/profile_firewatch_v2.py --mode rtsp-v23 --backend pytorch-cuda-fp16 --cameras 9 --exercise-reconnect --warmup-s 10 --measure-s 25 --reps 1 --rtsp-urls $sources --output gpu-9.json
python scripts/evaluate_firewatch_v23.py --checkpoint best.pt --validation-receipt approved-val.json --data-root . --preflight-only --output detection-readiness.json
```

Để tạo từng nguồn fixture, dùng `ffmpeg -re -f lavfi -i "testsrc2=size=640x360:rate=30,hue=h=31" -c:v libx264 -threads 1 -preset ultrafast -tune zerolatency -g 30 -pix_fmt yuv420p -rtsp_transport tcp -f rtsp rtsp://127.0.0.1:18554/cam1`, thay hue và đường dẫn cho mỗi publisher. MediaMTX staging dùng port loopback `18554 → 8554/tcp`. Đo từng backend trong tiến trình riêng và giữ publishers chạy xuyên suốt mỗi cặp đối chứng V2.2/V2.3.

Validation receipt schema v1 yêu cầu `status=APPROVED_VALIDATION_ONLY`, `checkpoint_sha256`, `source_ids_by_split` với `train`, `validation`, `test`, các tham chiếu `path` và `sha256` cho `checkpoint_training_membership` và `human_gt_review`, cùng `validation_frames`. Mỗi frame có `source_id`, `frame_id`, `image_path`, `image_sha256`, `label_path`, `label_sha256`, `gt_reference`. Membership evidence chứa `status=VERIFIED_COMPLETE`, checkpoint SHA, `source_ids` và `image_sha256`. Human evidence chứa `status=VERIFIED_HUMAN_GT`, `reviewer` và `approved_frames` khớp source/frame, hash label và GT reference. Sau preflight đạt, bỏ `--preflight-only` để chạy validation. Giữ receipt có membership và hàng đợi lỗi trong vùng dữ liệu được phê duyệt.
