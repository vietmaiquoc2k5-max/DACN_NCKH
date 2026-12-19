# Protocol thực nghiệm Tuần 6 — chuẩn bị khi Gate khóa

Nguồn bất biến là `configs/experiments/week6_protocol.yaml`. Operating Point giữ PROVISIONAL/UNLOCKED. Chỉ Validation có Gate receipt và phê duyệt cùng run mới được dùng để chọn OP. Khóa tham số, split, checkpoint, hoàn cảnh ngày/đêm và tiêu chí trước khi mở Test. Tất cả xếp hạng khoa học hiện `NOT_RUN`.

| Trục | Cấu hình ứng viên trong protocol | Invariant |
| --- | --- | --- |
| Image size | 416, 640, 960 | Canonical source, native PTS, detector/checkpoint |
| Confidence | 0,25 / 0,35 / 0,50 | NMS IoU 0,70, cùng coverage |
| Temporal K/N | 2/8, 3/8, 4/10 | Cùng detections, tracking, cooldown, pipeline A/B |
| Ngày/đêm | Strata có metadata reviewer đủ căn cứ | Cùng cặp pipeline; không suy diễn từ tên file |

Dùng `scripts/run_week6_ablation.py` và `src/week6_event_metrics.py`. So sánh event episodes trên cùng hợp interval PTS đủ điều kiện, theo camera/source. Với mỗi run lưu numerator FAR, exposure, số event thật, số match, từng delay, config/checkpoint/source/manifest hash, sample positions, source coverage, hardware, tool versions, command, exit code và raw output. FAR bằng `null` khi mẫu số bằng 0. Tiêu chí MT3 là FAR giảm ≥50%, event recall giảm ≤5 điểm phần trăm và delay trung bình ≤10 giây. Khi FAR baseline bằng 0, tỷ lệ giảm cũng không xác định.

Báo cáo CI 95% Garwood cho FAR với giả định Poisson ghi rõ, Wilson cho tỷ lệ recall mô tả. Với chênh lệch paired và delay, chốt trước bootstrap theo camera hoặc nguồn độc lập, resample cùng cặp A/B, thống kê số cluster và số lượt resample không xác định. Báo `NOT_ESTIMABLE` khi không đủ cụm độc lập. Không coi công thức CI là tiêu chí thay thế cho scientific acceptance.

`raw/FAR_RECALL_DELAY_FIXTURE.png` và `raw/ABLATION_FIXTURE_RECEIPT.json` kiểm tra hiển thị và hành vi mẫu số 0 bằng video giả lập trong bộ evaluator hiện có. Fixture không dùng checkpoint hoặc media nghiên cứu. Chưa chạy Phase 3.
