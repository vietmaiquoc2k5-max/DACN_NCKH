# Đối chiếu Tuần 1–8

|Tuần|Trạng thái|Bằng chứng và giới hạn|
|---|---|---|
|1|REFERENCE|Đọc [.agents/rules/de_cuong_nckh.md](../../../.agents/rules/de_cuong_nckh.md). Tách chỉ tiêu đề cương khỏi các tuyên bố nghiệm thu cũ.|
|2|PARTIAL|[8.924 tham chiếu](ARTIFACT_PROVENANCE_MATRIX.csv), [split](SPLITS.json). Quyền và nguồn độc lập còn thiếu.|
|3|PARTIAL|[R18](RTDETR_R18_READINESS.md), [B1/B2 và YOLO](BASELINE_READINESS.md). Chưa có ba seed chính thức.|
|4|BLOCKED khoa học|[Event matching](../../../src/event_eval.py) và [test](TARGET.log). Exposure 0, OP chưa khóa.|
|5|PARTIAL|[Tìm checkpoint](RUN_SEARCH.csv), fixture freeze, resume và replay. Chưa chọn chiến lược.|
|6|PARTIAL|[CUDA B4](PRODUCTION_PARITY_REPORT.md), [native khác nhánh](TENSORRT_REPORT.md), ablation và catalog giữ Gate.|
|7|PASS_STAGING một phần|[Hệ thống](SYSTEM_ACCEPTANCE_REPORT.md). Không kết luận hiện trường.|
|8|PARTIAL|[Demo](DEMO_READINESS.md), [render](RENDER.json), [runbook](POST_GATE_EXPERIMENT_RUNBOOK.md), [regression](REGRESSION_REPORT.md). Chưa có phê duyệt phát hành.|
