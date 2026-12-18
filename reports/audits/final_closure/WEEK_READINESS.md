# Đối chiếu đề cương ngày 18/12/2026

Bản đối chiếu V7 dùng đề cương DOCX SHA-256 `768a0d0b6ecd6a4e86fe077296e178303555e226fb80e0e566ab35682b995951` và main `cdb403f8a04036c33702c6ac0b8f73de0d707e0b`. Các lệnh mới chạy trong worktree tích hợp. SHA bản sửa đi cùng lịch sử Git của tệp và checksum bàn giao. Không chạy training, Phase 3 hay Test chính thức.

## Tuần 1 · Cơ sở thiết kế

| Tài liệu | Điểm cần kiểm chứng trong FireWatch |
|---|---|
| Foggia, Saggese và Vento (2015), đề cương [3] | Dùng chuỗi video so màu, hình dạng và chuyển động |
| Çelik và Demirel (2009), đề cương [4] | Tách vùng màu lửa, kiểm tra đèn vàng tĩnh |
| Muhammad, Ahmad và Baik (2018), đề cương [5] | CNN phân loại ảnh làm đối chứng B2 |
| [YOLO](https://arxiv.org/abs/1506.02640) | Detector trả hộp trên frame |
| [RT-DETR](https://arxiv.org/abs/2304.08069) | So sánh detector Transformer với YOLO trên cùng split |
| [D-Fire](https://github.com/gaia-solutions-on-demand/DFireDataset) | Kiểm tra ảnh âm và thứ tự nhãn smoke, fire |
| [ByteTrack](https://arxiv.org/abs/2110.06864) | Theo dõi khi độ tin cậy giảm |
| [Deep SORT](https://arxiv.org/abs/1703.07402) | Xem xét lỗi mất định danh qua che khuất |
| [MobileNetV3](https://arxiv.org/abs/1905.02244) | So sánh classifier nhẹ ở mức frame |
| [COCO](https://arxiv.org/abs/1405.0312) | Báo AP ở nhiều mức IoU |
| [EWC](https://arxiv.org/abs/1612.00796) | Đối chiếu tùy chọn cho hiện tượng quên |
| [Experience Replay](https://arxiv.org/abs/1811.11682) | Đo lại chất lượng miền cũ khi trộn ảnh |
| [ResNet](https://arxiv.org/abs/1512.03385) | Xác minh backbone R18 theo đề cương |
| [Focal Loss](https://arxiv.org/abs/1708.02002) | Phân tích mất cân bằng nền và vật thể |
| [DETR](https://arxiv.org/abs/2005.12872) | Phân biệt ghép hộp trong detector và ghép sự kiện |

Đọc `README.md`, `docs/dfire_analysis.md`, `data/video_dataset_list.csv` và `docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md`. Khi thu thập âm tính, ghi điều kiện sáng, thời điểm, camera, quyền và biên đoạn cho từng tình huống đèn đỏ đứng yên, áo cam di chuyển, phản chiếu hoàng hôn, hơi nước khuếch tán, đèn xe quét ban đêm. Đóng băng theo nguồn trước khi chia tập. Kiểm tra biến đổi màu và chuyển động riêng cho mỗi cảnh.

## Tuần 2 · MT1 PARTIAL

Kiểm kê thư mục nguồn cục bộ `datasets/negative_videos` bằng FFprobe 9.0.2, lệnh `ffprobe -v error -show_entries format=duration -of csv=p=0 FILE` cho từng MP4 thuộc hai nhóm. Exit 0 cho 63/63 VN_NEG (25 345,309316 s) và 80/80 VN_POS (17 764,053549 s). Đây là thời lượng container. Không cộng số liệu từ manifest khác phiên bản. Danh mục CSV còn ghi 11 fire_pos và 13 smoke_pos, thiếu URL ở các dòng này. Chưa chứng minh 20 nguồn công khai hợp lệ hay 5 giờ tự quay. Trong `data/vn_pos_preannotation_inventory.csv` có 80 SHA nguồn đối chiếu được, 79 hợp lệ kỹ thuật, VN_POS_28 bị lỗi giải mã. Xem `data/vn_pos_near_duplicate_candidates.csv` và `data/vn_pos_scene_review_required.csv` trước khi kết luận độc lập.

Manifest VN cục bộ SHA-256 `2e7567b16d0aa378bb700a52fbc18e025440bb8131083422baa908a86f7c5fd4` có 1 868/623/630 frame Train/Val/Test. Nhóm theo video_id cho 0 ID nằm nhiều tập. Đếm tệp TXT khác rỗng được 750/258/214. Sổ review SHA-256 `4787ec05847131c7454cb08ffb260323cbf05a7a43b7cad1d305f8bd48881f18` có 459 dòng vừa có hộp vừa bật cờ reviewed và 902 dòng đã review không có hộp. Cờ này chưa chứng minh người thứ hai kiểm tra chéo 10%. Không suy ra tính hợp lệ chỉ từ kích thước TXT.

`baselines/baseline_b1.py` đã giao HSV, YCrCb và RGB với mặt nạ MOG2. Test mới chạy MOG2 thật trên chuỗi tổng hợp, học nền 40 frame, giữ vật cam di chuyển tại ba vị trí và loại biển tĩnh. Đây là kiểm thử kỹ thuật. Đánh giá khoa học B1 vẫn cần video đủ điều kiện.

## Tuần 3 · MT2 BLOCKED

`WORKSPACE_INVENTORY.csv` và `docs/benchmark_detectors_dfire.md` cùng chỉ ra YOLOv8n seed 42/123/456 và YOLO11n 123/456. Báo cáo cũ có P/R từng lớp, AP50, AP50–95 và tốc độ. Không dùng kết luận đạt từ đó khi thiếu nguồn train và split được duyệt. Chưa xác nhận đủ ba seed cho YOLOv8s, YOLO11n/s, RT-DETR-R18 và B2. RT-DETR-L trong `scripts/train_benchmarks.py` là cấu hình bổ sung, không thay R18. Không gộp AP detector với phân loại MobileNetV3. Sau phê duyệt cần ≥4 mô hình so sánh được, cùng 640 và ngân sách epoch, trung bình ± SD ba seed, khóa Val trước Test và kiểm mAP50 ≥0,75.

[Biên nhận B+](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/3a7241d62fda82d15134a04feb5ef69c6f4c62b5/deliverables/week8/validation/TRAINING_READINESS_RECEIPT.json) khớp JSON bản ngoài Git theo từng trường. Dry-run nguồn `78c4c364eba9a70875361a6edc8ace8cd7fac28b` chỉ chuẩn bị 6 run YOLOv8n/11n × 42/123/456, 640, 50 epoch. Chưa cấp quyền. Cấu hình SHA `6d370405bca753ded12f69cecc821ce9db16d18ef1779703a4226fd60fb3f27d`. Manifest B+ checkout CRLF khớp SHA `75af6e54f05b7220da395fd715276f5d737377bb8e70104fe4e1b22c75989770`, blob LF SHA `a108dc22d7c171b139efbed6483cdd0604a536ae4c28ce679c96fe11f6a095cd`. Nếu hash sai, dừng để phục hồi bản byte đúng. Không đổi pin. B+ có 9 325/1 790/4 306 ảnh, tách biệt bộ vật lý lịch sử [V6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/2d96ab620cf0a417c5ee8ae928328d849b44223a/reports/audits/week6/final_blocker_closure_v6_20261217T093711Z/PHYSICAL_SPLIT_AND_RUNTIME_RECEIPT.json) có 2 547 hash trùng Train và Val. B+ không hợp thức hóa lựa chọn cũ.

## Tuần 4–5 · MT3, MT4 BLOCKED

`src/week6_event_metrics.py` và bộ test ghép cặp dùng cùng khóa video/camera/PTS. Phải cố định hash checkpoint, cohort, sampling, quy tắc ghép và gộp frame thành sự kiện trước khi đánh giá. Cần ≥18 000 s âm hợp lệ, giảm FAR ≥50%, mất Event Recall ≤5 điểm %, trễ trung bình ≤10 s. Exposure 0 cho FAR undefined. Chưa báo F1, CI hoặc OP chính thức.

`configs/research/week5_execution_protocol_v2.json` quy định 30 epoch cùng M0 trên 3 seed. A cập nhật toàn mạng. B và C giữ nguyên tham số và buffers backbone, chỉ tối ưu neck/head. C thêm ceil(VN train/4) ảnh D-Fire Train không hoàn lại mỗi epoch, ghi tỷ lệ thực sau làm tròn. Chưa đủ bằng chứng pilot, lineage và tái đánh giá video. Chỉ xét tăng VN mAP50 ≥5 điểm và giảm D-Fire ≤2 điểm khi có đủ run ghép cặp.

## Tuần 6 · Kỹ thuật

`EXECUTION_MATRIX.csv` có 60 cấu hình dự kiến, gồm 27 cấu hình ablation (9 hàng gốc × toàn bộ/ngày/đêm). Lệnh lập kế hoạch từ chối ghi đè và tạo thư mục riêng theo SHA-256. Chưa có nhãn ánh sáng độc lập. `scripts/run_week6_ablation.py` chỉ đo detector, chặn K/N khi chạy thật. Còn thiếu kết nối tự động từ dữ liệu sự kiện đã duyệt sang runner ngày/đêm và K/N.

[Catalog V6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/2d96ab620cf0a417c5ee8ae928328d849b44223a/reports/audits/week6/final_blocker_closure_v6_20261217T093711Z) có 60 ca, 38 HOLD, 22 trong hàng đợi mù, 0 xác minh độc lập. Dùng REVIEWER_2_QUICKSTART_V6.md, ERROR_CATALOG_QUEUE_BLIND.csv và PTS_APPROVAL_QUEUE.csv ở bản này. Tái chạy 14 ca yêu cầu trong `PTS_REPLAY.csv`, khớp 14/14. Tick gốc cộng start_pts bằng tick native. FFprobe và FFmpeg trả đúng hai tick, SHA hai mặt phẳng Y phân biệt khớp biên nhận, OpenCV 5.0.0 tái tạo JPEG tại frame_index đúng SHA ảnh lưu trong V5. Không có bản ảnh gốc rời để mở lại. Giữ HOLD đến khi có phê duyệt độc lập và ledger mới.

[Biên nhận V3](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/2d96ab620cf0a417c5ee8ae928328d849b44223a/reports/audits/week6/final_blocker_closure_v3_20261216T155930Z) ghi M0 ONNX/OpenVINO FP32 B1/B4. Xem EXPORT_MANIFEST.json, CPU_BENCHMARK_REPORT.md và CUDA_PARITY_REPORT.md. AVI qua NMS chậm nhất 4,858–4,958 FPS, dưới 5. ORT CUDA sai khác tọa độ 0,010009765625 vượt 0,01. Không nới sai số. Chưa xác nhận TensorRT FP16 native hay parity trên source tích hợp. Giữ riêng benchmark replay và RTSP.

## Tuần 8 · Bàn giao

`deliverables/week8` có MODEL_CARD, DATASET_CARD, FINAL_SCIENTIFIC_REPORT, bản IEEE_MANUSCRIPT.pdf có 6 trang theo cây Pages và DEFENSE_PRESENTATION.pptx có 11 slide XML. Chưa chứng nhận toàn bộ metric lịch sử. Dùng DEMO_VIDEO_PLAN.md với SHA nhánh đang duyệt, chỉ trình bày số có biên nhận nguồn. Chưa có bản quay được duyệt. Công cụ PowerShell đã qua kiểm tra cú pháp, chưa quay. Sau khi duyệt cửa sổ sạch và quyền video, dùng FFmpeg gdigrab trên Windows với `./scripts/record_firewatch_demo.ps1 -WindowTitle 'Approved demo' -Output '<private>/demo.mp4' -ApprovedWindow`. Kiểm lại quyền và khung hình trước công bố.

## Lệnh tại worktree V7

Python 3.11.9. Đưa ffmpeg và ffprobe 9.0.2 lên PATH. `../..` là checkout có video tại thời điểm chạy. Thay bằng gốc dữ liệu hợp lệ khi tái lập. Tạo đường dẫn đầu ra mới. Lần thử pytest bằng venv thiếu pytest (exit 1), Python hệ thống thiếu dotenv (exit 4). Đã chạy lại với thư viện bổ sung. Kết quả cuối 86 passed, 0 skipped trong `WEEK_TESTS.log`.

```powershell
../../.venv/Scripts/python.exe scripts/replay_v7_pts.py ../.. reports/audits/final_closure/PTS_REPLAY.csv # exit 0
python scripts/plan_v7_runs.py ../v7-week-plans # exit 0
$env:PYTHONPATH="$(Resolve-Path ../v7deps)"; $env:CUDA_VISIBLE_DEVICES='-1'; python -m pytest -q -rs tests/test_b1_motion.py tests/test_week6_ablation_execution_guard.py tests/test_week5_comparison.py tests/test_week4_event_eval.py tests/test_camera_tracker_isolation.py tests/test_temporal_features.py tests/test_week6_event_metrics.py tests/test_v7_plan.py # exit 0
```
