# Báo cáo tổng kết nghiên cứu khoa học sinh viên

## Nghiên cứu ứng dụng computer vision để phát hiện và cảnh báo cháy từ hình ảnh camera giám sát

**Tên hệ thống** FireWatch

**Lĩnh vực** Công nghệ thông tin, thị giác máy tính và trí tuệ nhân tạo ứng dụng trong an toàn PCCC

**Trường và khoa** Chờ nhóm xác nhận tên chính thức theo hồ sơ nộp

**Chủ nhiệm đề tài** Lê Minh Thiên

**Thành viên** Mai Quốc Việt

**Giảng viên hướng dẫn** ThS. Nguyễn Hữu Trung

**Thời gian thực hiện theo đề cương** 19/10–13/12/2026

**Bản bàn giao** Tuần 8, cập nhật ngày 06/12/2026

**Trạng thái hồ sơ** PARTIAL · Scientific Gate BLOCKED

## Mục lục

1. Tóm tắt và mục tiêu
2. Tổng quan và nghiên cứu liên quan
3. Dữ liệu, chú giải và kiểm định
4. Kiến trúc FireWatch
5. Thiết kế và kết quả thực nghiệm
6. Triển khai đa camera và benchmark
7. Phân tích lỗi và giới hạn
8. Kết luận
9. Tài liệu tham khảo
10. Phụ lục truy nguyên bằng chứng

## 1. Tóm tắt và mục tiêu

FireWatch sử dụng camera giám sát để nhận diện khói/lửa trên khung hình, sau đó theo vết và xác nhận theo thời gian trước khi phát sinh sự kiện. Nhóm đối chiếu kết quả ở ba cấp: bộ phát hiện trên ảnh, cảnh báo theo sự kiện và khả năng xử lý đồng thời nhiều nguồn camera. Bài toán thích nghi miền đo song song mức cải thiện trên ảnh Việt Nam và mức suy giảm trên D-Fire.

Cache lịch sử có năm lượt đánh giá YOLO trên D-Fire Test, gồm hai kiến trúc. So sánh cảnh báo provisional ghi nhận giảm 57,39% FAR, nhưng chưa có exposure đủ điều kiện cho phép tính FAR chính thức. Pilot thích nghi miền seed 42 cho replay cải thiện 1,58 điểm phần trăm mAP50 trên Việt Nam và giảm 3,05 điểm trên D-Fire, dưới cả hai ngưỡng đánh giá chung. Trong staging bốn luồng RTSP từ MediaMTX, với tải nguồn 30 FPS, luồng chậm nhất đạt 20,74–20,97 FPS trên RTX 3060 Laptop GPU và 10,65–10,72 FPS với ONNX Runtime CPU. Soak trên GPU kéo dài 7.200,384 giây. Hồ sơ tổng thể ở mức PARTIAL.

| Mục tiêu | Tiêu chí đề cương | Kết quả đối chiếu Tuần 8 |
|---|---|---|
| MT1 · Dữ liệu | D-Fire, ≥20 video cháy/khói, ≥5 giờ âm tính nhiễu, ≥1.000 khung hình Việt Nam gán nhãn, kiểm chéo 10% | PARTIAL. Có catalog, manifest theo video và metadata review. Cohort gate ghi 0 giây âm tính hợp lệ và chưa xác minh đủ nguồn, nhãn hoặc quyền công bố. |
| MT2 · Detector | ≥4 detector, hai baseline, mAP50 D-Fire Test hướng tới ≥0,75, chỉ số từng lớp và ba seed | PARTIAL. Năm lượt trên hai kiến trúc. mAP50 lịch sử YOLOv8n 0,7674 ± 0,0019 (3 seed), YOLO11n 0,7683 ± 0,0008 (2 seed). |
| MT3 · Xác nhận thời gian | FAR giảm ≥50%, event recall giảm ≤5 điểm phần trăm, trễ trung bình ≤10 giây | BLOCKED. OP và kết quả lịch sử PROVISIONAL. FAR chính thức không xác định. Phase 3 chưa đủ điều kiện. |
| MT4 · Thích nghi miền | So sánh ba chiến lược, VN tăng ≥5 điểm và D-Fire giảm ≤2 điểm mAP50 | Pilot seed 42 đủ ba dòng. Replay đạt +1,58/−3,05 điểm phần trăm trên hai miền, chưa đạt hai tiêu chí. Kết luận nghiệm thu PARTIAL. |
| MT5 · Hệ thống | ≥4 camera, ≥15 FPS/luồng GPU, ≥5 FPS CPU sau tối ưu, ảnh tới điện thoại ≤5 giây, một bản thảo | PARTIAL. RTSP staging bốn luồng. Ở nguồn 30 FPS, slowest GPU 20,74–20,97 và CPU ONNX 10,65–10,72 FPS. Soak 7.200,384 giây. Có bản thảo IEEE. Docker chưa xác minh. Telegram DEFERRED_BY_USER, tiêu chí ảnh chưa nghiệm thu. |

## 2. Tổng quan và nghiên cứu liên quan

Luật màu và chuyển động là đối chứng dễ diễn giải, nhưng đèn vàng/đỏ, phản chiếu hoặc hơi nước có thể giống dấu hiệu cháy trên một khung hình [1]. Mô hình phát hiện đối tượng có thể kết hợp vị trí, hình dạng và ngữ cảnh. D-Fire cung cấp ảnh gán nhãn khói/lửa cho lớp bài toán này [2]. Đề cương chọn các họ YOLO và RT-DETR để khảo sát thỏa hiệp giữa độ chính xác và tốc độ [3].

Khung hình và sự kiện là hai đơn vị đo khác nhau. ByteTrack liên kết các quan sát qua nhiều khung, kể cả quan sát có confidence thấp hơn, để duy trì track [4]. FireWatch dùng track cùng cửa sổ xác nhận để hạn chế tín hiệu thoáng qua. Thách thức còn lại là bỏ sót sự kiện khi tín hiệu ban đầu yếu và tăng trễ vì cần thêm quan sát. Full fine-tune, freeze backbone và replay là ba đối chứng thực dụng cho thích nghi miền và độ quên. Thí nghiệm dùng freeze/replay theo đề cương, việc huấn luyện kiến trúc Hope/CMS nằm ngoài thiết kế [5].

## 3. Dữ liệu, chú giải và kiểm định

**Nguồn và split.** Đề cương dùng D-Fire làm miền gốc và dữ liệu camera Việt Nam làm miền đích. Với khung Việt Nam, đơn vị chia tập là video, theo tỷ lệ mục tiêu 60/20/20. Manifest hiện có 3.121 dòng frame trên 143 ID video (1.868 train, 623 validation, 630 test). Phép nhóm theo ID không tìm thấy ID xuất hiện ở nhiều split. Cần thêm lineage theo bản ghi gốc để phát hiện các bản cắt, bản đổi tên hoặc cảnh trùng giữa nhiều ID. Bản D-Fire cục bộ cần khôi phục đường dẫn đúng và pin chính xác phiên bản/split trước khi tái lập benchmark.

**Phân biệt thu thập, review và nghiệm thu.** Catalog có 192 dòng, trong đó 104 dòng thuộc nhóm dương tính. Sổ review có 2.521 dòng, gồm 1.361 dòng `is_reviewed=True`. Đây là các số kiểm kê. Chưa có receipt đủ để kết luận toàn bộ số đó là mẫu GT độc lập, đạt kiểm chéo 10% hoặc đủ quyền tái phân phối. Cohort riêng của Scientific Gate ghi 0/5 sự kiện dương tính đồng thuận, 0/13 video âm tính đã duyệt và 0/18.000 giây âm tính đủ điều kiện (E02).

**Quy trình dữ liệu.** Chốt phiên bản clip, SHA-256 và hệ thời gian trước khi hai người gán nhãn độc lập. Nhãn sự kiện gồm loại và mốc bắt đầu, nhãn khung gồm box khói/lửa. Phiên bản đã duyệt giữ lịch sử bất đồng, phân xử và nguồn gốc. Box tự sinh chỉ hỗ trợ thao tác gán nhãn. Với video âm tính, cộng các đoạn đủ điều kiện theo nhật ký review và kiểm giải mã. Trước công bố cần xác nhận quyền theo nguồn và phạm vi, làm mờ dữ liệu định danh theo yêu cầu đã duyệt.

## 4. Kiến trúc FireWatch

**Webcam / RTSP / tệp → thu và giải mã → detector → ByteTrack → xác nhận k/N → sự kiện → SQLite → API / dashboard / bộ điều phối cảnh báo**

*Hình 1. Luồng dữ liệu từ máy quay đến sự kiện do người vận hành theo dõi.*

Mỗi camera có worker, tracker và trạng thái xác nhận riêng. Detector dùng chung tài nguyên suy luận. Bộ xác nhận kết hợp sự hiện diện qua k trong N khung, biến động đặc trưng, vùng loại trừ, cooldown và khoảng gộp sự kiện. Khi sự kiện được xác nhận, hệ thống ghi lịch sử SQLite để API và dashboard truy xuất theo camera. Giao diện có bố cục 1/4/9 và điều khiển Connect/Disconnect, còn worker duy trì vòng đời capture và inference. Checkpoint PyTorch và phiên bản ONNX dùng đường chạy được cấu hình tường minh. Benchmark đo riêng từng backend.

Chỉ số trên ảnh gồm mAP50, mAP50–95 và precision/recall theo lớp. Chỉ số video gồm event precision/recall/F1, trễ từ onset GT tới xác nhận và FAR trên giờ âm tính đủ điều kiện. Video-level recall dùng video làm đơn vị, một video có thể chứa nhiều sự kiện.

## 5. Thiết kế và kết quả thực nghiệm

### 5.1. So sánh detector

Thiết kế MT2 yêu cầu giữ split Test, số seed, lịch huấn luyện, chính sách chọn checkpoint và quy trình đo tốc độ nhất quán hoặc báo rõ ngoại lệ. B1 dùng quy tắc màu kết hợp chuyển động trên mức quan sát ảnh/video. B2 dùng MobileNetV3 để phân loại khung. Accuracy phân loại và detection mAP có mẫu số, đầu ra và ý nghĩa khác nhau.

| Detector | Seed có kết quả D-Fire Test | mAP50, trung bình ± SD mẫu | mAP50–95, khoảng giá trị | FPS cache, khoảng |
|---|---|---:|---:|---:|
| YOLOv8n | 42, 123, 456 | 0,7674 ± 0,0019 | 0,4282–0,4402 | 183,3–242,2 |
| YOLO11n | 123, 456 | 0,7683 ± 0,0008 | 0,4423–0,4444 | 362,5–362,6 |

Bảng dùng các hàng `split=test` trong `docs/benchmark_eval_cache.json`. Cache có precision, recall và AP từng lớp cho mỗi run. Ví dụ YOLOv8n seed 42: smoke P/R 0,7958/0,7686 và fire P/R 0,7088/0,6229. FPS cache là tốc độ detector ở lần đánh giá ảnh, khác với FPS xử lý RTSP trong mục 6. Hai baseline có báo cáo lịch sử riêng với giao thức khác nhau. Bộ so sánh đủ bốn detector và ba seed mỗi kiến trúc chưa được nghiệm thu (E08).

### 5.2. Temporal verification

Đối chứng dùng cùng video và detector, so chính sách cảnh báo theo khung với chính sách có xác nhận theo thời gian. Quy tắc gộp cảnh báo và khớp một-một phải cố định trước khi chấm. FAR bằng số cảnh báo giả chia số giờ âm tính đủ điều kiện. FAR và CI không xác định khi mẫu số bằng 0. Chọn ngưỡng trên validation và khóa trước Test độc lập.

| Chỉ số lịch sử, OP PROVISIONAL (E03) | Giá trị |
|---|---:|
| FAR và CI 95% lịch sử | 58,4511/giờ, CI [53,0003; 64,3103] |
| Exposure âm tính của phép đo lịch sử | 7,2026 giờ |
| FAR giảm so với baseline frame-level | 57,39% |
| Event-instance Precision / Recall / F1 | 0,8065 / 0,7143 / 0,7576 |
| Video-level Recall | 0,9583 |
| Trễ trung bình đến xác nhận | 2,13 giây |

OP lịch sử có confidence 0,35, cửa sổ 3/8 và ngưỡng đặc trưng 0,02, cooldown 5 giây, gap 2 giây. Cohort gate hiện tại thiếu GT đồng thuận, exposure đủ điều kiện bằng 0 giờ. Scientific Gate BLOCKED, `phase_3_eligible=false`. Bảng lịch sử giúp định hướng đối chứng nhưng chưa có kết quả chính thức để nghiệm thu MT3.

### 5.3. Thích nghi miền

Pilot so ba chiến lược trên cùng bảng so sánh seed 42. Baseline pilot có mAP50 Việt Nam **0,4772** và D-Fire **0,8388**. Delta tính theo điểm phần trăm so với baseline trên cùng miền (E05).

| Chiến lược | VN mAP50 | D-Fire mAP50 | Δ VN (điểm %) | Δ D-Fire (điểm %) |
|---|---:|---:|---:|---:|
| Full fine-tune | 0,4760 | 0,7986 | −0,12 | −4,02 |
| Freeze backbone | 0,4719 | 0,8127 | −0,54 | −2,60 |
| Freeze + replay 20% D-Fire | 0,4930 | 0,8083 | +1,58 | −3,05 |

So với hai phương án còn lại trong pilot, replay là phương án duy nhất tăng mAP50 trên Việt Nam. Cả ba mất hơn 2 điểm trên D-Fire. Pilot một seed chưa xác minh được độ ổn định, đầy đủ lineage tập/tham số và kết quả video sau thích nghi. Giữ cả ba dòng đo để phân tích đánh đổi.

## 6. Triển khai đa camera và benchmark

Bốn luồng H.264 được phát lại qua MediaMTX trong staging. Mỗi tổ hợp backend/tải chạy ba lượt với 30 giây warm-up, khoảng 60 giây đo mỗi lượt. GPU là NVIDIA GeForce RTX 3060 Laptop GPU chạy CUDA FP16. CPU dùng ONNX Runtime `CPUExecutionProvider`. Mỗi ô FPS chậm nhất là khoảng min–max của luồng chậm nhất trong từng lượt. Khoảng drop, độ trễ và RAM lấy từ receipt thô theo luồng hoặc tiến trình (E20).

| Backend · tải nguồn | FPS xử lý tổng | FPS chậm nhất | Drop pipeline/luồng/lượt | Độ trễ detector p95 (ms) | RAM đỉnh tiến trình (GB) |
|---|---:|---:|---:|---:|---:|
| GPU FP16 · 30 FPS | 83,40–83,95 | 20,74–20,97 | 540–555 | 15,27–17,85 | 1,91–1,97 |
| GPU FP16 · 15 FPS | 51,47–51,50 | 12,85–12,87 | 127–129 | 16,83–18,15 | 1,99–2,03 |
| ONNX CPU · 30 FPS | 42,62–42,89 | 10,65–10,72 | 1.159–1.164 | 26,01–28,98 | 0,75–0,86 |
| ONNX CPU · 15 FPS | 43,01–43,42 | 10,74–10,86 | 249–256 | 24,76–28,77 | 0,91–1,00 |

Với nguồn 30 FPS, GPU vượt 15 FPS/luồng và ONNX CPU vượt 5 FPS/luồng. GPU ở nguồn 15 FPS đạt dưới 15 FPS/luồng. Đây là FPS hoàn tất xử lý, khác tốc độ nguồn vào. Độ trễ đã lấy mẫu đầu-cuối p95 ở tải nguồn 30 FPS là 47 ms cho GPU và 62–63 ms cho ONNX CPU. Trong ba lượt GPU, VRAM đỉnh lấy mẫu là 401–421 MiB ở nguồn 30 FPS và 413–431 MiB ở nguồn 15 FPS.

**Soak GPU, nguồn 30 FPS.** Lần chạy `soak_7200` hoàn thành 7.200,384 giây, exit 0, tổng 84,311 FPS và chậm nhất 21,036 FPS. Biên nhận ghi 64.027–64.287 drop pipeline mỗi luồng, queue max 1, p95 detector 15,20–16,37 ms, p95 đầu-cuối lấy mẫu 47 ms, RAM đỉnh 1,92 GB và VRAM đỉnh 433 MiB. Nguồn thử được dừng và bật lại ở khoảng 301 và 308 giây. Biên nhận ghi 0 lỗi H.264, 0 sự kiện MediaMTX slow-reader, 0 frame discard tại MediaMTX, `sqlite_quick_check=ok` và worker cleanup thành công. Hai bộ đếm discard khác nhau về vị trí trong pipeline.

**Phiên bản và phạm vi.** Receipt thô ghi base `b8309c891855db2647cf06e2cc2a5a4c2845ffd2` và patch SHA-256 `29ec79ebf14b4a1205ee5394e53cf521ffe93f88259b4229ed8f42b863fc700a`. Sổ closure ánh xạ runtime đo tới `cd404ea4ff53fe6e0b9187ae1ac61168c1811839`. Base thực thi bàn giao là nhánh closure `f07ce6838dfe420ce11df3a881add24dbf56e491`. Regression lịch sử 781 đạt, 5 skip, 4 deselect, exit 0 thuộc runtime closure. Đối chiếu kết quả của ứng viên đã sửa theo receipt kiểm thử bàn giao riêng. Kết quả đo RTSP replay chỉ áp dụng cho phần cứng và tải trên. Docker chưa xác minh chạy trên host có engine. Telegram DEFERRED_BY_USER và tiêu chí ảnh tới điện thoại ≤5 giây chưa nghiệm thu.

## 7. Phân tích lỗi và giới hạn

- **Nhãn sự kiện và nguồn dữ liệu.** Khói xuất hiện chậm và có thể khó phân biệt với hơi nước hoặc bụi. Phản chiếu và đèn màu là ứng viên gây nhiễu. Catalog Tuần 6 có 60 ứng viên và 0 lỗi đã xác minh theo báo cáo nguồn E04. Chưa thể dùng catalog này để kết luận tỷ lệ lỗi theo nguyên nhân. Khi xem lại, phân loại bỏ sót, báo giả, cảnh báo trùng và sai onset trên clip đã pin.
- **Thước đo và khả năng tổng quát hóa.** Nhiều cảnh báo trong cùng camera có tương quan. CI 95% lịch sử phụ thuộc mẫu số và mô hình đếm của lần chạy. Dữ liệu ít hoặc thiếu đối chứng làm thu hẹp phạm vi suy luận. Không có kết quả xác minh đủ cho ma trận ablation kích thước ảnh, confidence, k/N và ngày/đêm trên cohort đã duyệt.
- **Runtime.** Benchmark trước sửa từng ghi H.264/slow-reader và giới hạn FPS theo pacing. Biên nhận closure sau khi bỏ fixed-period capture sleep trên RTSP ghi số lỗi decoder bằng 0 trong soak đã đo, trong khi drop pipeline vẫn hiện diện. Tải 15 FPS trên GPU dưới ngưỡng và kết quả không suy rộng sang phần cứng/camera sản xuất. Phân phối artifact, chạy Docker và bảo mật host/máy nhận có biên nhận riêng.
- **Ranh giới sử dụng.** FireWatch phát hiện khói/lửa nhìn thấy được bằng camera trong phạm vi đã thiết kế. Hồ sơ hiện đủ làm cơ sở diễn tập và xem xét bản bàn giao kỹ thuật PARTIAL, với video demo, phê duyệt dữ liệu và xác nhận GVHD theo checklist bàn giao.

## 8. Kết luận

Kết quả đã kiểm chứng gồm mã luồng tích hợp, bảng đánh giá detector lịch sử, phép đo bốn RTSP trên GPU/CPU, soak hơn hai giờ và bản thảo IEEE. Hiệu quả giảm FAR vẫn là kết quả provisional. Đối chứng thích nghi miền một seed cho thấy replay giảm mức quên so với full fine-tune trong pilot nhưng chưa đạt cả hai ngưỡng. Các kết luận khoa học chỉ có thể mở rộng sau khi kiểm chéo GT, xác nhận exposure và thành phần split, chốt OP trên validation rồi đánh giá trên Test độc lập. Luồng bàn giao kỹ thuật và quyết định công bố được ghi riêng trong hồ sơ nghiệm thu.

## 9. Tài liệu tham khảo

1. P. Foggia, A. Saggese và M. Vento, “Real-Time Fire Detection for Video-Surveillance Applications Using a Combination of Experts Based on Color, Shape, and Motion”, IEEE Transactions on Circuits and Systems for Video Technology, 2015. Nguồn được dẫn trong đề cương E01.
2. Gaia, “D-Fire: an image dataset for fire and smoke detection”. [Kho dữ liệu](https://github.com/gaiasd/DFireDataset).
3. Y. Zhao và cộng sự, “DETRs Beat YOLOs on Real-time Object Detection”, CVPR, 2024. [Bản tác giả](https://arxiv.org/abs/2304.08069).
4. Y. Zhang và cộng sự, “ByteTrack: Multi-Object Tracking by Associating Every Detection Box”, ECCV, 2022. [Bản tác giả](https://arxiv.org/abs/2110.06864).
5. Nhóm FireWatch, “Nghiên cứu ứng dụng computer vision để phát hiện và cảnh báo cháy từ hình ảnh camera giám sát”, đề cương nội bộ, 2026. [Đề cương](../../DeCuong_NCKH_PhatHienChay_Camera.docx).

## 10. Phụ lục truy nguyên bằng chứng

| ID | Artifact và phiên bản | Phạm vi sử dụng |
|---|---|---|
| E01 | `DeCuong_NCKH_PhatHienChay_Camera.docx`, SHA-256 bắt đầu `768a0d0b` | Ngưỡng MT1–MT5, vai trò, tên GVHD. |
| E02 | `runs/audits/week6/validation_gate_result.json`, SHA-256 bắt đầu `0b5ed84a` | Cohort gate, exposure và điều kiện Phase 3. |
| E03 | `runs/benchmarks/week4_final/operating_point.json`, SHA-256 bắt đầu `21f11e41`, run `256065e7` | Chỉ số lịch sử, OP PROVISIONAL, checkpoint `f3631798…`. |
| E04 | `FIREWATCH_WEEK6_FINAL_ACCEPTANCE_REPORT.md`, run `run_20261129_cbb0ad36` | Catalog ứng viên lỗi và giới hạn thực nghiệm. Raw bundle không có trong checkout đã kiểm. |
| E05 | `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv`, SHA-256 bắt đầu `5394a5c2` | Bảng adaptation pilot seed 42. |
| E08 | `docs/benchmark_eval_cache.json`, SHA-256 bắt đầu `a6c4cb03`, ghép tên và checkpoint theo từng run | Benchmark detector D-Fire Test lịch sử. Baseline có báo cáo riêng. |
| E20 | [Biên nhận closure](validation/CLOSURE_INTEGRATION_RECEIPT.json), [CSV theo luồng](validation/CLOSURE_BENCHMARK_RESULTS.csv), [sổ hash](validation/CLOSURE_RAW_ARTIFACT_HASHES.json) | RTSP `bench_gpu_final`, `bench_onnx-cpu_final`, `soak_7200`, runtime `cd404ea4`. Đã đối chiếu 12/12 mục raw. |

Checkpoint `best.pt` SHA-256 `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`. Binary ONNX `firewatch-best-416.onnx` SHA-256 `4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18`. [Sổ bằng chứng](EVIDENCE_REGISTRY.md) ghi thêm nguồn và phạm vi quyền truy cập. [Phiếu GVHD](SUPERVISOR_ACCEPTANCE.md) theo dõi quyết định nghiệm thu.
