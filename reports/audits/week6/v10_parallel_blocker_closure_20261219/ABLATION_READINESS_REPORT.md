# Task H — Ablation & Evaluation Readiness Report (V10.0)

- **Source Commit:** `a6d94e4850a2b7b98f7b62ae86b2fe81dfd2e102`
- **Trạng thái Task H:** `PASS` (kỹ thuật sẵn sàng 100%; thực nghiệm khoa học chính thức `NOT_RUN` theo quy tắc fail-closed vì `phase_3_eligible=false`).

## 1. Kiểm tra Pipeline & Công cụ Đánh giá

| Thành phần | File nguồn | Trạng thái kiểm thử | Ghi chú |
| --- | --- | :---: | --- |
| Protocol bất biến | `configs/experiments/week6_protocol.yaml` | `VERIFIED` | Khóa lưới `imgsz=[416,640,960]`, `conf=[0.25,0.35,0.50]`, `(K,N)=[(2,8),(3,8),(4,10)]`, `iou_nms=0.70`, `5.0 FPS NATIVE_PTS_SAMPLING` |
| Ablation Runner & Resume Guard | `scripts/run_week6_ablation.py` | `PASS` (`test_week6_ablation_execution_guard.py`) | Có config/checkpoint hash binding, ngăn ghi đè run cũ, chặn thực thi khi Gate chưa mở |
| Event Matching & Metrics | `src/week6_event_metrics.py`, `src/event_eval.py` | `PASS` (`test_week6_event_metrics.py`, `test_week4_event_eval.py`) | Tính Event Recall, Precision, F1, Detection Delay, FAR/h, Exact Poisson 95% CI, Wilson 95% CI |
| Fail-Closed Zero Denominator | `reports/audits/week6/scientific_technical_closure/raw/ABLATION_FIXTURE_RECEIPT.json` | `PASS` (`SYNTHETIC_ONLY`) | Xác minh `negative_observation_sec == 0.0 -> far_per_hour = null` (`UNDEFINED`, không trả `0.0`) |
| Gate Validator | `scripts/validate_week6_gate.py` | `PASS` (`test_week6_gate_fail_closed.py`) | Khóa chặt `phase_3_eligible=false` khi exposure hoặc GT chưa đủ điều kiện |

## 2. Trạng thái Thực nghiệm Khoa học Tuần 6 (Trung thực, không số liệu giả)

| Trục thực nghiệm | Trạng thái khoa học | Điều kiện mở khóa |
| --- | :---: | --- |
| Operating Point chính thức | `PROVISIONAL / UNLOCKED` | Cần `5/5` Val positive events đồng thuận + `>= 5.0h` Val negative exposure verified |
| Ablation `imgsz` (`416 / 640 / 960`) | `NOT_RUN` | Gate `phase_3_eligible=true` |
| Ablation `conf` (`0.25 / 0.35 / 0.50`) | `NOT_RUN` | Gate `phase_3_eligible=true` |
| Ablation Temporal `(K, N)` (`2/8, 3/8, 4/10`) | `NOT_RUN` | Gate `phase_3_eligible=true` |
| Day / Night Strata | `NOT_RUN` | Gate `phase_3_eligible=true` + metadata reviewer day/night |
| Baseline Detector vs. Temporal Verifier (FAR, Recall, Delay, FAR–Delay trade-off) | `NOT_RUN` | Gate `phase_3_eligible=true` |
| Error Taxonomy Pareto (`>= 50` lỗi) | `NOT_AVAILABLE` (`0/50` verified) | Cần human review độc lập trên 60 ứng viên M0 |

Mọi kết quả synthetic fixture đều được cách ly hoàn toàn (`scope: SYNTHETIC_ONLY`), không sử dụng làm kết quả khoa học và không dùng tập Test để chọn ngưỡng hay Operating Point.
