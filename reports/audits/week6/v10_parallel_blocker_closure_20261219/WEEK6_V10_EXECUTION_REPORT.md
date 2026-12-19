# FireWatch — Week 6 Parallel Blocker Closure V10.0 Execution Report

- **Branch:** `week6/technical-closure-20261208`
- **Baseline HEAD:** `a6d94e4850a2b7b98f7b62ae86b2fe81dfd2e102`
- **Run ID:** `v10_parallel_blocker_closure_20261219`
- **Hardware:** NVIDIA GeForce RTX 4050 Laptop GPU (6.140 MiB VRAM), AMD Ryzen 5 7535HS (6C/12T), Windows 10/11 (`10.0.26300`), Python `3.10.11`, PyTorch `2.5.1+cu121`, OpenVINO `2024.6.0`, TensorRT `11.2.1.2` (cô lập trong `%TEMP%`).
- **Scientific Gate:** `BLOCKED` (`phase_3_eligible=false`) — bảo toàn fail-closed 100%; không tự duyệt 149 ảnh Geometry149, không sửa 95 ảnh đã xác nhận, không sửa 27 ảnh Test, không thay đổi GT hay protocol.

## Bảng tổng hợp kết quả V10.0 (Tasks A–I)

| Task | Hạng mục | Trạng thái | Kết quả đo / Bằng chứng chính | File báo cáo / CSV |
| :---: | --- | :---: | --- | --- |
| **A** | Full Regression Closure | **`PARTIAL`** | Triệt tiêu **587/587** lỗi `WinError 3` (`0 errors`); **`1.277 passed, 17 skipped, 81 subtests passed`**. 6 `failed` đều là hạn chế quyền OS/sandbox (`5` symlink `WinError 1314`, `1` hardlink `WinError 5`), **0 hồi quy mã nguồn**. | `FULL_REGRESSION_REPORT.md`, `raw/FULL_REGRESSION.log` |
| **B** | GT & Negative Exposure Blockers | **`PARTIAL`** | Tách rõ lỗi kỹ thuật vs. bất đồng nội dung; tái sử dụng toàn bộ 5 khóa AVI dương tính + 8 video âm tính `NORMAL_EOF` (`1.197,36 s`). Lập danh sách tối thiểu `18` dòng cần con người xử lý. `admissible = 0s`, `FAR = UNDEFINED`. | `GROUND_TRUTH_BLOCKER_RESOLUTION.md`, `HUMAN_REVIEW_REMAINING.csv` |
| **C** | Error Catalog 60 Cases & 38 PTS Holds | **`PARTIAL`** | **38/38** ca `HOLD_PTS` đã `TECHNICALLY_RECONCILED` (lệch đúng 1 frame stream start, khớp byte Y-plane & JPEG); **22/60** ca ready ngay; tổng **60/60** ứng viên đủ dữ liệu (chờ duyệt ledger PTS & human semantic review; `0/50` verified). | `ERROR_CATALOG_PTS_RESOLUTION.csv`, `ERROR_CATALOG_REVIEW_QUEUE.csv` |
| **D** | TensorRT GPU 4-Stream Benchmark | **`PASS`** (Local AVI) | Cả 4 backend vượt xa 15 FPS/luồng: **TensorRT 11 FP32** đạt **`42.95 FPS/luồng`** (e2e) / `139.6 FPS/luồng` (model-only); **TensorRT 11 FP16** đạt **`37.97 FPS/luồng`** (e2e) / `213.3 FPS/luồng` (model-only); **PyTorch FP32** `23.44 FPS/luồng`; **PyTorch FP16** `21.65 FPS/luồng`. `0` decode errors. Phạm vi: phát lại AVI cục bộ (RTSP vật lý: `NOT_RUN`). | `GPU_4STREAM_BENCHMARK.csv`, `raw/GPU_4STREAM_BENCHMARK.json` |
| **E** | OpenVINO CPU 4-Stream Stability | **`PASS`** (Local AVI) | Kiểm toán thread-safety `--ov-share-batch-tensors` đạt an toàn đơn-request; 3 lượt × 60s độc lập đạt **`[6.857, 6.800, 6.782]` FPS/luồng** (TB **`6.813`**, `min = 6.782 ≥ 5.0`), `0` decode errors, parity `48/48` khung. | `CPU_STABILITY_BENCHMARK.csv`, `raw/CPU_STABILITY_V10.json` |
| **F** | Checkpoint & Replay Lineage | **`PARTIAL`** | Khớp SHA-256 `M0` & `Strategy C`; xác minh `freeze=10` & replay `463/2312 = 20.026%`; ghi nhận mismatch `imgsz` lịch sử (416 vs 640) & thiếu binding sau làm sạch D-Fire; lập remediation plan. | `CHECKPOINT_LINEAGE_REPORT.md` |
| **G** | Test27 Policy Preparation | **`PASS`** | Kiểm kê 27/27 `PIN_MATCH` (`8` sai số float + `19` vượt 1–11 px); đề xuất PA1/PA2/PA3 cho chủ dự án ký chọn; giữ khóa 100% `TEST_LOCKED_READ_ONLY`. | `TEST27_POLICY_DECISION.md` |
| **H** | Ablation & Evaluation Readiness | **`PASS`** (Tech) / **`NOT_RUN`** (Sci) | Toàn bộ runner, guard, event matching, Poisson/Wilson CI và zero-denominator fail-closed đã kiểm chứng; thực nghiệm khoa học chính thức khóa `NOT_RUN` theo Gate. | `ABLATION_READINESS_REPORT.md` |
| **I** | Geometry149 Protection | **`PASS`** | Bảo toàn 100%: `95/95` Rounding giữ nguyên, `0/149` Geometry tự duyệt, `27/27` Test khóa, không đụng SQLite người dùng. | `SCIENTIFIC_GATE_STATUS.json` |
