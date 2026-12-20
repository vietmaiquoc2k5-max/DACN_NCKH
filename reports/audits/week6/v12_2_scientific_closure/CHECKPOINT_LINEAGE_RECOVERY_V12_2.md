# KHÔI PHỤC LINEAGE CHECKPOINT (V12.2)

- **M0 (`yolov8n_seed42`):** `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` (`matches_expected=True`). Huấn luyện trên D-Fire lịch sử; **không** gán nhãn đã huấn luyện trên `DFIRE_CLEAN_V1` (`c246458a`).
- **Strategy C:** `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df` — tìm thấy tại: `runs/benchmarks/week5_domain_adaptation/gpu_training/run_replay_20_percent_seed42/fit/weights/best.pt`.
- **Replay Manifest:** `data/vn_replay_20_manifest.json` (`SHA-256 = 8250616ad7b32a90dec46a8bca063ccec392dced25ad200ec6e5968bf9d8018c`) — tỷ lệ `463/2312 = 20,026%` chỉ là bằng chứng pilot kỹ thuật.
- **Tổng số checkpoint tìm thấy trong `runs/`:** `9`.
- **Khoảng trống Lineage cho Ma trận Tuần 6:**
  1. Chưa có run chính thức gắn với `DFIRE_CLEAN_V1` (`c246458a`) và `Training Permit`.
  2. Chưa đủ lineage đầy đủ cho 4 kiến trúc detector × 3 seed và Baseline B2 MobileNetV3.
  3. Không tự huấn luyện lại khi chưa có phê duyệt và permit hợp lệ của chủ dự án.
