# Task 2 — Branch Integration Analysis (2026-12-24)

**Policy:** Read-only analysis; NO merge into `main`, NO overwrite of uncommitted teammate work (`D:\DACN_NCKH_WEEK6` has 2 uncommitted files: `ground_truth_studio/m0_page.py` and `tests/test_gt_studio_m0_reviews.py` — left untouched).

## 1. Branch Topology & Candidate Selection

| Branch / Ref | HEAD | Merge-Base vs `origin/main` | Role |
|---|---|---|---|
| `origin/main` | `862c2b74` | `862c2b74` | Recommended integration base (contains FireWatch V1.1 camera discovery, two-level verification, Docker ONNX CPU staging, `src/detector.py` `GpuMicroBatchScheduler` + `OnnxCpuModel`) |
| `audit/continuation-20261224` (active) | `0806f343` + V2 fixes | `862c2b74` | Clean integration candidate on top of `origin/main` with **1,690 passed, 0 failed** |
| `week6/technical-closure-20261208` | `6bde974f` | `3f9ee7d8` | Latest Week 6 Studio, M0 PTS R2 closure (`34/34` released, `4` held), OpenVINO/TensorRT 4-AVI parity receipts |
| `origin/integration/firewatch-final-closure-20261218` | `cc4ca38e` | `cc4ca38e` | Ancestor of `origin/main` (already integrated) |
| `fix-4` | `ac2ad282` | `0275afeb` | Historical Week 4–6 baseline (superseded) |

## 2. Overlap & Conflict Surface (`origin/main@862c2b74` vs `week6@6bde974f`)

- **Backend parity module (`src/detector_backends.py`):** **0 lines diff** — already 100% identical between `origin/main` and `week6`.
- **16 overlapping `src/` files** since merge-base `3f9ee7d8`:
  `src/bytetrack_adapter.py`, `src/camera_manager.py`, `src/config.py`, `src/detector.py`, `src/detector_backends.py`, `src/domain_adaptation/train_da.py`, `src/event_eval.py`, `src/negative_video_ingestion.py`, `src/official_event_evidence.py`, `src/scientific_gate_scope.py`, `src/training_guard.py`, `src/trust_verifier.py`, `src/video_audit_v2.py`, `src/week6_ablation_io.py`, `src/week6_event_metrics.py`, `src/week6_native_trace.py`.
- **Recommendation:** Do NOT bulk-merge `week6` into `main` (would regress `src/detector.py` by 569 lines of Week 7/8 runtime hardening). After owner commits/clears the 2 modified files in `D:\DACN_NCKH_WEEK6`, selectively cherry-pick only the Studio PTS R2 / positive-remediation commits onto a dedicated integration branch after owner approval.
