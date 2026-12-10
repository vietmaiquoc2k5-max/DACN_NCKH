# Human Action Checklist (Mandatory Owner / Reviewer Tasks)

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch / HEAD:** `fix/week6-eof-auditor-closure-20261208` (`634563bfda03fab08ad61f78ff5e038177b9d67f`)
- **Rule:** AI/agents CANNOT perform any item below (no self-signing, no synthetic GT, no editing splits/hashes, no unlocking Gate).

## Priority P0 — Must Complete Before Scientific Gate Can Open

1. **Resolve `POS_07 / POS_08 / POS_17 / POS_18` Worksheet ID Collision (`POS_07_POS_08_FORENSIC.csv`):**
   - Inspect visual evidence in `human_review_pack/POS_07_*.jpg` and `POS_08_*.jpg` plus raw videos.
   - Confirm whether Validation evaluates the original `datasets/test_videos/pos/{posVideo5.874.avi, posVideo6.875.avi, testpos06.822.avi, testpos07.823.avi}` (which match `events.jsonl` lines 11–13, 27–28 durations `80.28s, 25.8s, 20.1s, 70.1s`) OR replace lines 11–13, 27–28 with fresh human-annotated events on `VN_POS_{07,08,17,18}.mp4` (**never clamp timestamps!**).
   - **Privacy Action:** Strip/redact raw location tags from `VN_POS_08.mp4` before sharing outside private local storage.
2. **Complete Independent Dual-Human Review on All 5 Validation Positive Events:**
   - Have a second real human (`annotator_02 != annotator_01`) independently inspect raw streams (`[onset-5s, offset+5s]`), sign `onset_02`, `offset_02`, `annotator_02`, timestamp UTC, and adjudicate any disagreement.
3. **Verify 13 Validation Negative Videos Full-Stream & Expand Clean Val Exposure to >= 5.0 Hours:**
   - Review all `12` clean-decoding Validation videos (`VN_NEG_03`, `VN_NEG_42..47`, `VN_NEG_49..53`) end-to-end (`10` sheets in `D:\Validation_Negative_12_Videos\03_Review_Evidence\`, `3` supplemental in `human_review_pack\`) for accidental fire/smoke/nuisances and sign reviewer fields + eligible intervals.
   - **Keep `VN_NEG_48` excluded** (or re-acquire an intact source copy from original upstream with new SHA).
   - **Fix/Reconcile manifest `reported_frames` discrepancy** across `VN_NEG_42..47, 49..53` (currently `2–6` frames higher than stream `nb_frames` -> triggers `UNKNOWN_EOF` despite clean `ffmpeg rc=0`).
   - **Add `>= 3.60h` additional clean, Val-split negative video footage** (existing 12 clean Val videos only total `5,046.89s = 1.4019h` vs `5.0h` target).
4. **Source/Scene Provenance & Cross-Split Leakage Decision (`SOURCE_SCENE_SPLIT_AUDIT.csv` & `dfire_overlap_investigation.csv`):**
   - Document original sources/URLs/licenses for the `333` `SOURCE_UNVERIFIED` rows and `176` `SCENE_UNVERIFIED` rows; blur faces/license plates per proposal requirement.
   - Decide disposition of `VN_POS_50 == VN_POS_51` exact SHA duplicate and cross-split scene groups (`SCENE_38c9947cd3542ea2` across `train|val|test`, `SCENE_0cb59466783f80a1` `train|val`, `SCENE_8c22d4ca64fb20b9` `train|val`).
   - Address D-Fire `train` vs `val` overlap (`2,547` exact SHA duplicates + `1,851` near-dups).
5. **Dual-Human Blind Cross-Review (`CROSS_REVIEW_PLAN.md`):**
   - Two independent human reviewers sign all `60` candidates in `reviewer_1_blind_worksheet.csv` & `reviewer_2_blind_worksheet.csv` (from `audit/week6-human-review-20261206` merged to `main`) and adjudicate `>= 50` verified cases.
   - Perform `>= 10%` dual-human cross-review on VN frame annotations (`>= 313/3,121` frames stratified by split/video/scene/class).

## Priority P1 — After Owner Decisions / Approvals

6. **MT2 Missing Training & Baselines (`MT2_EVIDENCE_AUDIT.md`):**
   - Confirm `RT-DETR-R18` vs `rtdetr-l`, then approve & run missing training (`yolo11n` seed 42; `yolov8s`, `yolo11s`, `rtdetr-r18` × seeds `42,123,456`) plus `baselines/train_b2.py` (`MobileNetV3-Small`) and `B1 (use_motion=True)` on temporal sequence split.
7. **MT4 Multi-Seed & Tuning Decision:**
   - Decide next step after Strategy C `seed 42` pilot failure (`+1.58% VN / -3.05% D-Fire`), run seeds `123/456`, evaluate Independent Test strictly post-Gate.
8. **Environment Install & Real RTSP / 2h Soak (`EXPORT_PARITY_REPORT.md`, `BENCHMARK_RECONCILIATION.md`):**
   - Install `onnx`, `onnxruntime`/`onnxruntime-gpu`, `openvino`, `fastapi` in `.venv` (plus enable Windows Developer Mode for SEC-F1 native symlink privilege if local full clean test is desired).
   - Integrate `optimization/firewatch-v2` (V2.3 micro-batching + V1.4 guards) carefully with `fix/week6` & `main`, fix V2.3 memory growth, re-benchmark M0/`strategy_c` on 4 real/MediaMTX RTSP streams (`>=15 FPS/stream GPU`, `>=5 FPS/stream CPU`, `<=5s` Telegram/email alert latency, `>=2h` soak).
