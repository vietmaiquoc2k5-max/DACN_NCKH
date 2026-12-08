# SCIENTIFIC GATE, MT1–MT5 & WEEK 6 CLOSURE AUDIT

- **HEAD Audited:** `e4cfd5a0727d589cbc8ee6b376430c8a1e3cfb7d` (`week6/technical-closure-20261208`)
- **Overall Scientific Verdict:** **`WEEK 6: BLOCKED`** (`phase_3_eligible = false`)
- **Strict Policy:** No status inflation (`PENDING`/`HOLD`/`BLOCKED`/`NOT_RUN` preserved). All metrics below trace directly to committed manifests, evaluation receipts, and gate artifacts in `D:\DACN_NCKH`.

---

## 1. Scientific Gate State (`runs/audits/week6/validation_gate_result.json`)

| Gate Component | Status | Observed Values | Primary Blockers |
|---|---|---|---|
| `validation_gate_status` | **`BLOCKED`** | `phase_3_eligible = false` | Gate fail-closed across all three pre-Phase-3 requirements |
| `positive_events_gate` | **`BLOCKED`** | `0 / 5` agreed (`5 PENDING_REVIEW`, `0 disputed`, `0 invalid`) | Missing independent Annotator 2 blind review; source AVI vs pinned MP4 mismatches (`POS_07` +6.40s, `POS_08` ~15.09s, `POS_17`/`POS_18` container vs AVI mismatch) |
| `negative_videos_gate` | **`BLOCKED`** | `0 / 13` verified (`13 PENDING_HUMAN_REVIEW`, `1 technical_fail_count`: `VN_NEG_48`) | All 13 Val cohort videos lack human content sign-off + FFmpeg EOF certification; `VN_NEG_48` permanently disqualified (`FAIL_TRUNCATED_STREAM`) |
| `exposure_reconciliation_gate` | **`BLOCKED`** | `0.0h / 5.0h` (`0.0s / 18,000.0s`, shortfall `5.0h`) | Per `far_exposure_reconciliation.json`: `79` videos (`7.1312h` metadata, `7.1228h` technical), `37` `TRAIN_CONTAMINATED`, `13` `VAL_SPLIT`, `13` `TEST_SPLIT`, `16` `CLEAN_HELD_OUT`, `0` `VERIFIED_NEGATIVE` |
| `VN_NEG_10` Audit Discrepancy | **`FINDING`** | `far_exposure_reconciliation.json:110` & `negative_video_integrity_manifest.csv:9` still list `VN_NEG_10` as `PASS / NORMAL_EOF` | Contradicted by `data/negative_videos_manifest.json` (`TRUNCATED_STREAM`), `runs/audits/week6/negative_video_audit.csv:9` (`TRUNCATED_STREAM`), and Objective D forensics (`DECODE_FAILED`: final packet `#26557` corrupted + 54.15s audio tail without video) |

---

## 2. MT1–MT5 & Week 6 Criteria Verification Matrix

| Objective / Workstream | Lifecycle Status | Acceptance Verdict | Exact Quantitative Evidence & Blockers |
|---|---|---|---|
| **MT1 — Data & Ground Truth** | `IMPLEMENTED` + audited | **`BLOCKED`** | D-Fire mirror `14,122 train / 3,099 val / 4,306 test` (commit receipts; standardized D-Fire split `train=17,221 / val=2,153 / test=2,153` in `data_dfire.yaml` SHA `86cf24ba...`). VN frames: `3,121` rows / `143` videos (`cross_review_10_percent = NOT_VERIFIED`, `VN_POS_50 == VN_POS_51` duplicate SHA `FE0FF123...`). Negative FAR exposure: **`0.0h / 5.0h`** eligible. `VN_NEG_10`, `VN_NEG_48`, `VN_POS_28` all `DECODE_FAILED`. Positive GT: `0/5` Val agreed. |
| **MT2 — Detectors + Baselines** | `IMPLEMENTED` + `TESTED` (partial runs) | **`PARTIAL`** | Receipt `deliverables/week6/mt2_standardized_eval_20261208.json` (D-Fire `test`, `2,153` imgs, `imgsz=640`): **YOLOv8n (3 seeds: 42/123/456)**: `mAP@0.5 = 0.76670 ± 0.00051` (**`PASS >= 0.75`**), `mAP@0.5:0.95 = 0.43596 ± 0.00664`, `smoke=0.83009`, `fire=0.70331`. **YOLO11n (2/3 seeds: 123/456)**: `mAP@0.5 = 0.76856 ± 0.00038` (**`PARTIAL`**, missing `seed=42`). **YOLOv8s, YOLO11s, RT-DETR-L**: **`NOT_RUN`** (9 runs missing; 10 YOLO runs total missing). **Baseline B1**: **`MEASURED`** (`P=0.01244`, `R=0.16660`, `F1=0.02314`, `FPR_neg=974/1002=97.21%`, `29.115 FPS CPU`). **Baseline B2 (MobileNetV3-Small)**: **`BLOCKED_MISSING_CHECKPOINT`**. |
| **MT3 — Temporal Verifier & FAR** | `IMPLEMENTED` + `TESTED` (unit/mock) | **`BLOCKED`** (`PROVISIONAL`) | `phase_3_eligible = false`, `admissible_far_exposure_hours = 0.0` => **`official_far = null` (`UNDEFINED`)**. Operating Point (`conf=0.35, K=3, N=8, feat=0.02, cooldown=5.0s, gap=2.0s`) remains **`PROVISIONAL / UNLOCKED`**. |
| **MT4 — Domain Adaptation** | `IMPLEMENTED` + pilot run | **`FAIL`** (Pilot `seed=42`) / **`NOT_RUN`** (3 seeds & Test) | Receipt `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv` (Baseline `M0`: `vn_map50=0.47723`, `dfire_map50=0.83877`): `full_finetune` (`-0.12 pp VN`, `-4.02 pp D-Fire`), `freeze_backbone` (`-0.54 pp VN`, `-2.60 pp D-Fire`), `replay_20_percent` (**`+1.58 pp VN < +5 pp target`**, **`-3.05 pp D-Fire > 2 pp forgetting limit`**). 3-seed replication & independent clean VN Test = `NOT_RUN`. |
| **MT5 — Export, Runtime & System** | `IMPLEMENTED` + `TESTED` (CPU/local/synthetic) | **`PARTIAL`** | **Exports (`week6_export_parity_receipt_20261208.json`, M0 `f3631798...`):** ONNX CPU FP32 (opset 17, 12.25 MB) & OpenVINO CPU FP32 **`PARITY_VERIFIED`** (`48/48` frames, `42/42` detections, `min_IoU=0.999997`); ONNX CUDA EP, OpenVINO GPU, TensorRT FP16 all **`BLOCKED_ENVIRONMENT` (`exit=3`)**. **Benchmarks `imgsz=640, b=1` (`LOCAL_AVI_FILE_PLAYBACK`, `week6_runtime_benchmark_receipt_20261208.json`):** OpenVINO CPU 1-cam `14.28/12.56 FPS`, 2-cam `6.447/6.938 FPS/stream` (**`PASS >=5 CPU`**), 4-cam `3.381/3.434 FPS/stream`; CUDA FP16 1-cam `18.568/18.874 FPS`, 4-cam `batch=1` `4.479/4.418 FPS/stream`. **Branch `optimization/firewatch-v2` (`PERFORMANCE_BENCHMARK_RECEIPT_V2_3.json`, MediaMTX synthetic RTSP, demo `best.pt` `b9163379...` `BLOCKED_PROVENANCE`):** CUDA FP16 `640, batch=4` 4-cam `23.800–23.963 FPS/stream`, 9-cam `23.920–24.004 FPS/stream`; ONNX CPU `416` 4-cam `13.255–14.896 FPS/stream` (accuracy parity `416` vs `640` `NOT_RUN`). **Soak (`recovered/mt5/soak_7200.json`):** `7200.38s` on RTX 3060 at `416` using `b9163379...` (`BLOCKED_PROVENANCE`). **Docker ONNX CPU staging:** `PASS_STAGING_SYNTHETIC_RTSP` (`b6b34856`, `9.727–10.044 FPS` slowest per `FINAL_RELEASE_GATE.json` / `FINAL_HUMAN_ACTIONS.md`). **Physical RTSP cameras:** `NOT_VERIFIED`. **Telegram end-to-end phone latency (`<=5s`):** `DEFERRED_BY_USER` / `NOT_VERIFIED`. |
| **Week 6 Ablation Study** | `IMPLEMENTED` (guard `TESTED`) | **`NOT_RUN_GATE_BLOCKED`** | Fail-closed by `phase_3_eligible = false`. Cannot run scientifically until Scientific Gate opens. |
| **Error Analysis (`>= 50` errors)** | `IMPLEMENTED` + `TESTED` (validator `5/5`) | **`BLOCKED`** | Receipts `deliverables/week6/failure_catalog_validation_20261208.json` & `runs/audits/week6/error_review_validation.json`: `60/60` candidates (30 FIRE / 30 SMOKE, M0 `f3631798...`, 0 schema violations), **`0 / 50` human-verified** (`60 PENDING`), split=`40 train / 19 test / 1 val`. |

---

## 3. Provenance Caution for `best.pt` (`b9163379...`)

Per `deliverables/week8/validation/FINAL_DETECTION_VALIDATION_RECOVERY.md` (`6d33e7be` / `5bebec60` on `optimization/firewatch-v2`, merged into `origin/main`):
- Demo/root `best.pt` (`6,229,802` bytes, SHA-256 `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`, embedded `runs/fire-smoke/yolov8n-dfire`, Ultralytics 8.4.51, MPS seed 0) is **`BLOCKED_PROVENANCE`** (`accuracy_evaluation = NOT_RUN`, missing parent training receipt & locked dataset YAML/membership).
- Therefore, V2.3/Soak performance receipts pinned to `b9163379...` demonstrate **runtime engineering throughput only**, NOT scientifically admissible MT2/MT3/MT5 detection acceptance. Scientifically tracked model M0 on `week6/technical-closure-20261208` is `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`).
