# Benchmark CPU OpenVINO bốn luồng AVI

M0 FP32 static B4, 640 × 640, queue 2, NMS cùng cấu hình, ba batch warm-up và ba lượt 60 giây. Phạm vi đo dừng ở NMS. Tracker, temporal verifier và camera vật lý nằm ngoài phép đo này.

| Luồng OpenVINO | Lượt | FPS từng luồng | Chậm nhất | Tổng FPS | p50 / p95 (ms) | Drop | CPU hệ thống | RAM tiến trình (MiB) | Inference (s) |
|---:|---:|---|---:|---:|---|---:|---:|---:|---:|
| 11 | 1 | 4,958 / 4,958 / 4,958 / 4,958 | 4,958 | 19,832 | 194,69 / 235,99 | 8 | 94,8% | 1.989,9 | 58,341 |
| 11 | 2 | 4,954 / 4,954 / 4,954 / 4,954 | 4,954 | 19,818 | 197,18 / 235,36 | 8 | 95,3% | 1.951,0 | 58,392 |
| 11 | 3 | 4,858 / 4,858 / 4,858 / 4,858 | 4,858 | 19,434 | 200,64 / 245,72 | 8 | 95,4% | 1.959,3 | 58,396 |
| 8 | 1 | 4,562 / 4,562 / 4,562 / 4,562 | 4,562 | 18,248 | 216,76 / 247,00 | 8 | 94,6% | 1.992,8 | 58,284 |
| 8 | 2 | 4,238 / 4,238 / 4,238 / 4,238 | 4,238 | 16,950 | 229,66 / 291,83 | 8 | 94,6% | 1.993,2 | 58,373 |
| 8 | 3 | 4,484 / 4,484 / 4,484 / 4,484 | 4,484 | 17,936 | 217,51 / 267,94 | 8 | 93,8% | 1.993,6 | 58,483 |

**FAIL cho ngưỡng replay ≥5 FPS/luồng ở mọi lượt.** Trung bình và độ lệch chuẩn FPS luồng chậm nhất là 4,924 ± 0,056 với 11 threads và 4,428 ± 0,169 với 8 threads. Inference chiếm xấp xỉ 58,4 giây mỗi lượt. Giảm thread để thử giảm tranh chấp đã làm throughput giảm và được loại khỏi cấu hình đề xuất. Cả hai receipt export đều ghi CPU B1/B4 parity đạt. Frame chưa xử lý cuối cửa sổ đo được ghi vào drop trong raw receipt.

[11 threads](raw/native_cpu_benchmark.json) · [8 threads](raw/native_cpu_threads8_benchmark.json) · [Parity 11 threads](raw/native_cpu_export.json) · [Parity 8 threads](raw/native_cpu_threads8_export.json)
