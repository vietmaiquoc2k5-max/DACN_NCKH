# P0 Human Review Readiness Report

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Source Commit SHA:** `634563bfda03fab08ad61f78ff5e038177b9d67f` (HEAD)
- **Environment:** Windows 10 (`10.0.26300`), Python `3.10.11`, OpenCV `5.0.0`, FFmpeg/FFprobe `9.1-full_build-www.gyan.dev`
- **Status:** `PARTIAL` (technical viewer & evidence pack complete; **BLOCKED** pending human sign-off `0/5` positive, `0/13` negative, `0/50` error cases)
- **Raw Log / Evidence Paths:**
  - `D:\FireWatch_Audit\week6_p0_p1_closure_20261210T102200Z_634563bf\human_review_pack\supplemental_contact_sheets_manifest.json`
  - `D:\FireWatch_Audit\week6_p0_p1_closure_20261210T102200Z_634563bf\negative_13_audit.json`
  - `D:\FireWatch_Audit\week6_p0_p1_closure_20261210T102200Z_634563bf\POS_07_POS_08_FORENSIC.csv`
  - `D:\FireWatch_Audit\week6_p0_p1_closure_20261210T102200Z_634563bf\NEGATIVE_VIDEO_FULL_AUDIT.csv`
  - `D:\FireWatch_Audit\week6_p0_p1_closure_20261210T102200Z_634563bf\failure_catalog_validation.json`
- **Commands & Exit Codes:**
  - `build_human_review_pack.py` -> `exit 0` (7 supplemental contact sheets generated read-only, `source_unchanged=True` verified via SHA-256)
  - `run_13_neg_audit.py` -> `exit 0` (all 13 validation negative videos sequentially probed & hashed, `sha_unchanged=True` for all 13)
  - `python -B -m scripts.week6.validate_failure_catalog --manifest runs\week6_m0_error_catalog_20261206_ebf22804\human_review_manifest.csv ...` -> `exit 0` (`VALID_INTEGRITY` / gate `BLOCKED`)

## 1. Two Sets of Contact Sheets Verified

### A. Six M0 Error-Catalog Contact Sheets (60 Candidates, 46 Rendered on Sheets)
Generated at local temp path and indexed in `reports/audits/week6/video_forensic_acceptance_20261210_160045/human_review/contact_sheet_index.json` (`LOCAL_ONLY`, not committed to Git):
- Location: `C:\Users\Admin\AppData\Local\Temp\FireWatch_Week6_Forensic_Acceptance_20261210_160045\output\contact_sheets\`
- Exact SHA-256 parity verified in this run:
  - `test_01.png` (`ERR_001..ERR_022`, 12 cases): `78d87cd8e1ed30664450a331ae981cd35c0df20820e9c09dfe5e08b8fed1bea4`
  - `test_02.png` (`ERR_024..ERR_036`, 7 cases): `bfb6735b8453a3cf8f1b4784ccd4cabad416178ab3b18c703c5662b1a8d4a105`
  - `train_01.png`: `0cc6e95a61ec06e61acbc4c32be2439ec3a367876089f55a7e8ee66e38879f5d`
  - `train_02.png`: `5ac9687c26be135c2820a5d789c4e97d3fd03eecc23e70155d926b4467e75677`
  - `train_03.png`: `3cc0f560cfff267060004ea528bbc63555f2f7f690cf17e6ce4926ebee2a2744`
  - `val_01.png`: `59d3bae41582050b599a8c477d256999549a5fa5ed2175ec72b130062db1239` *(check `val_01.png` 64-hex in `ARTIFACT_SHA256SUMS.txt`)*
- Coverage limitation: Sheets cover 46/60 candidates (remaining 14 candidates remain inspectable individually inside `runs/week6_m0_error_catalog_20261206_ebf22804/evidence_frames/`). Status of all 60 candidates per `validate_failure_catalog.py`: `human_verified=0`, `pending_human_review=60`, `violations=0`, `checkpoint=f3631798...`, split `{train:40, test:19, val:1}`, class `{FIRE:30, SMOKE:30}`.

### B. Validation Negative Video Contact Sheets (`10` Existing + `3` Supplemental = `13/13` Full Coverage)
- Existing in `D:\Validation_Negative_12_Videos\03_Review_Evidence\`: 10 sheets (`VN_NEG_43_CONTACT_SHEET.jpg`, `VN_NEG_44..47_contact_sheet.jpg`, `VN_NEG_49..53_contact_sheet.jpg`). Missing from that folder: `VN_NEG_03`, `VN_NEG_42`, `VN_NEG_48`.
- **Newly generated in `D:\FireWatch_Audit\week6_p0_p1_closure_20261210T102200Z_634563bf\human_review_pack\` (16-tile timestamped sheets with source SHA-256 headers):**
  - `VN_NEG_03_supplemental_contact_sheet.jpg` (`16/16` readable frames, `src_ok=True`)
  - `VN_NEG_42_supplemental_contact_sheet.jpg` (`16/16` readable frames, `src_ok=True`)
  - `VN_NEG_48_supplemental_contact_sheet.jpg` (`11/16` readable frames `0.50s..84.40s` showing steam locomotive; `86.50s..280.00s` marked `UNREADABLE`, confirming AVCC corruption boundary; `src_ok=True`)

### C. POS_07 / POS_08 Side-by-Side Visual & Forensic Comparison Sheets (`4` Newly Generated Sheets)
- **Root Cause Proven (`WORKSHEET_ID_COLLISION`):** `data/ground_truth/events.jsonl` lines 11–13 (`POS_07` `0.1–80.28s FIRE`, `POS_08` `0.4–25.8s FIRE`, `8.8–25.8s SMOKE`) and lines 27–28 (`POS_17` `0.4–20.1s`, `POS_18` `11.2–70.1s`) were annotated on **`datasets/test_videos/pos/{posVideo5.874.avi,posVideo6.875.avi,testpos06.822.avi,testpos07.823.avi}`** (confirmed verbatim by `data/video_dataset_list.csv` lines 8–9, 18–19 AND duration equality `80.28s`, `25.8s`, `20.1s`, `70.1s`), NOT on `datasets/negative_videos/VN_POS_{07,08,17,18}.mp4`!
- Visual sheets proving distinct scenes:
  - `POS_07_matched_AVI_posVideo5_contact_sheet.jpg` (`16/16` readable): indoor brick wood-burning fireplace (`0.1s–80.28s`).
  - `POS_07_bound_MP4_VN_POS_07_contact_sheet.jpg` (`16/16` readable): Vietnamese multi-story building fire with ladder truck & thick smoke (`73.88s`, explaining the `+6.40s` overrun).
  - `POS_08_matched_AVI_posVideo6_contact_sheet.jpg` (`16/16` readable): outdoor coastal grass pile fire (`0.4s` ignition, `8.8s` smoke rising cleanly through `25.7s`).
  - `POS_08_bound_MP4_VN_POS_08_contact_sheet.jpg` (`16/16` readable, portrait smartphone, **raw container GPS metadata strictly redacted**): smoldering outdoor trash pile (`10.706s` stream duration, explaining `+15.093911s` overrun).

## 2. Reader Viewing Guide (Without Detector Overlay / Without AI GT)
Open original files with exact seek commands (e.g. `ffplay -ss <onset-5s> -i <video_path>`):
- Inspect context `[onset - 5s, offset + 5s]` on raw frames; never rely solely on contact sheet thumbnails for full-stream negative verification (`VN_NEG_03..53` require continuous playback review for fire/smoke/steam/fog/dust/headlights/welding/clouds/shake/day-night).
- All original videos retain `sha256_before == sha256_after`.

## 3. Limitations & Next Actions
- **Limitations:** Contact sheets are static keyframes only (`16` tiles/sheet); `11/13` validation negatives (`VN_NEG_42..47, 49..53`) remain `UNKNOWN_EOF` under the current auditor solely because manifest `reported_frames` exceeds decoded stream frames by 2–6 frames due to audio/container tail & non-zero `start_time_sec` (`0.033–0.040s`), despite `ffmpeg -xerror` returning `0` with `0` errors. Total clean decoded stream exposure of the 12 healthy videos is only `5,046.89s` (`1.4019h` < `5.0h` required).
- **Next Action:** Project owner resolves `POS_07/08/17/18` source binding (`POS_07_POS_08_FORENSIC.csv`), conducts full-stream dual-human review (`HUMAN_ACTION_CHECKLIST.md`), replaces `VN_NEG_48`, and adds ≥ `3.60h` more verified Val negative footage before unlocking Gate.
