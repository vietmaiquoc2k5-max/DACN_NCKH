# TASK F — STATUS TAXONOMY & P0 NEXT ACTIONS (`P0_20261208_234019`)

---

## 1. Strict Evidence & Acceptance Taxonomy Matrix

| Item | Code Status | Verification Status | Acceptance Status | Evidence Reference |
|---|---|---|---|---|
| **Scientific Gate (`validate_week6_gate.py`)** | `IMPLEMENTED` | `TESTED` (`de755fcc`) | **`BLOCKED`** (`phase_3_eligible=false`) | `runs/audits/week6/validation_gate_result.json` |
| **EOF Auditor (`audit_negative_video_technical_integrity.py`)** | `IMPLEMENTED` | **`FAIL` / `PARTIAL` (mock tests `PASS` `26/26`, real H.264 oracle reveals `EOF-01..EOF-10`)** | **`BLOCKED`** (needs PR fix before re-certifying videos) | `eof_findings.md`, `eof_validation_matrix.csv` |
| **Three Disputed Videos (`VN_NEG_10`, `VN_NEG_48`, `VN_POS_28`)** | N/A | **`VERIFIED` (FFmpeg `-xerror` + ISOBMFF/AVCC)** | **`FAIL` (`DECODE_FAILED`)** | `video_forensics.csv`, `container_box_analysis.md` |
| **MT1 — Dataset & GT** | `IMPLEMENTED` | `VERIFIED` (`143` VN videos `0` overlap; `88` neg/`89` pos unique SHA) | **`BLOCKED`** (`0/5` pos GT, `0.0h/5.0h` neg exposure, `NOT_VERIFIED` 10% VN cross-review) | `scientific_gate_status.md` |
| **MT2 — Detectors & Baselines** | `IMPLEMENTED` | `VERIFIED` (`yolov8n` 3s, `yolo11n` 2s, `B1`) | **`PARTIAL`** (`10` YOLO runs + `B2` checkpoint **`NOT_RUN`/`BLOCKED`**) | `mt2_evidence_matrix.md` |
| **MT3 — Temporal Verifier & FAR** | `IMPLEMENTED` | `TESTED` (unit tests) | **`BLOCKED`** (`official_far = UNDEFINED`, OP `PROVISIONAL`) | `validation_gate_result.json` |
| **MT4 — Domain Adaptation** | `IMPLEMENTED` | `VERIFIED` (pilot `seed=42`) | **`FAIL`** (Pilot `+1.58 pp VN / -3.05 pp D-Fire`) + 3-seed/Test **`NOT_RUN` / `NOT_VERIFIED`** | `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv` |
| **MT5 — Export, Benchmark & Deployment** | `IMPLEMENTED` | `VERIFIED` (ONNX/OV CPU `48/48`; AVI bench; V2.3 synthetic RTSP) | **`PARTIAL`** (TRT/CUDA-EP **`BLOCKED_ENVIRONMENT`**; physical RTSP **`NOT_VERIFIED`**; Telegram **`NOT_VERIFIED`**) | `mt2_evidence_matrix.md` |
| **Error Analysis (`>= 50` verified)** | `IMPLEMENTED` | `VERIFIED` (`60/60` candidates valid) | **`BLOCKED`** (`0/50` human-verified) | `deliverables/week6/failure_catalog_validation_20261208.json` |
| **Broad Regression Suite** | `IMPLEMENTED` | `VERIFIED` (`ed2acb5f` raw logs SHA-verified) | **`PARTIAL`** (`110/110` targeted **`PASS`**; `11/11` SEC-F1 Windows OS **`FAIL`** -> requires Linux CI) | `regression_failure_analysis.md` |

---

## 2. P0 Next Actions — Human-Required (`USER_ACTION_REQUIRED`)

1. **Resolve Positive Validation Timeline & Blind Review (`5/5` Val events):** Lock exact source `.avi` mappings for `VAL_POS_07` (`+6.400s` diff), `VAL_POS_08` (`~15.094s` diff), `VAL_POS_17`, `VAL_POS_18`, and complete Annotator 2 independent blind review.
2. **Quarantine Corrupt Videos & Supply Clean `>= 5.0h` Negative Exposure:** Permanently disqualify `VN_NEG_10.mp4`, `VN_NEG_48.mp4`, `VN_POS_28.mp4` (`DECODE_FAILED`), resolve `HOLD` flags on `VN_NEG_44`/`VN_NEG_45`, complete human review on remaining clean Val cohort videos (`<= 1.4023h`), and supply/review `>= 3.5977h` additional clean non-train-leaked negative video footage.
3. **Complete VN Dataset Cross-Review & Deduplication:** Sign `>= 10%` (`>= 312` frames) VN frame cross-review and adjudicate duplicate pair `VN_POS_50 == VN_POS_51`.
4. **Verify `>= 50 / 60` Error Analysis Cases:** Complete blind human verification of the 60 M0 error candidates.
5. **Approve Compute / Environment / Field Verification:** Approve GPU compute for `10` missing MT2 runs + Baseline B2 + `MT4` 3-seed/Test; provide TensorRT / ORT-CUDA / OpenVINO-GPU environment (or sign scope limitation); run physical `>= 4`-camera RTSP + live Telegram `<= 5s` phone photo tests; decide PR integration of `week6/technical-closure-20261208` + `origin/main` (excluding `-remote --heads origin` and `witch fix-4`).

---

## 3. Technical Tasks Agent Can Continue When Permitted (Code-Modification PR Scope)

1. **Fix `scripts/audit_negative_video_technical_integrity.py` (`EOF-01..EOF-08`):**
   - Pass `-xerror` cleanly (or `-err_detect +explode`) and ignore `[null]` muxer DTS noise (or decode to rawvideo/null without timestamp muxer errors).
   - Remove silent `except Exception: pass` + hardcoded 15s timeout; introduce `EOFStatus.TIMEOUT` / fail-closed `NOT_VERIFIED`.
   - Check `decoder_errors` **before** `diff <= 0` and before `UNKNOWN_EOF`/`TRUNCATED_STREAM` so corrupted packets always yield `DECODE_ERROR`.
   - Separate video-stream duration/packet counts (`ffprobe` stream `nb_frames`/`duration`) from audio container duration; expose `is_vfr` and compute PTS-span `decoded_dur`.
   - Require explicit `--output-dir` (do not silently overwrite canonical `runs/audits/week6/`).
2. **Add Real FFmpeg H.264/AAC Edge-Case Tests (`tests/test_negative_video_audit.py`) & Update `docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md` (`EOF-09..EOF-10`).**
3. **Reconcile `far_exposure_reconciliation.json` (`VN_NEG_10` -> `DECODE_ERROR / FAIL`)** via explicit non-mutating regeneration once human reviews are supplied.
4. **Prepare Controlled Selective Integration PR** (uniting `origin/main` `46999230`, `week6/technical-closure-20261208` fixes, and excluding CLI typo files `-remote --heads origin` & `witch fix-4`), then run `.github/workflows/ci.yml` on Linux `ubuntu-latest` to verify all `11/11` SEC-F1 checks pass.
