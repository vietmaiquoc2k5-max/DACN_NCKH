# FireWatch Ground Truth Studio & Video Evaluation Recovery V1 — Final Status (`gt_recovery_v1_20261212T025600Z`)

## Final Verdicts

- **GT Technical Preparation:** **PASS** (All 241 local videos inventoried & decoded, `POS_07/08/17/18` root cause proven, 104 BLIND/ASSISTED contact sheets generated outside repo, 3-level exposure reconciled, 17 Studio/BBox/EOF/Gate test suites `163 passed / 0 failed`, Ground Truth Studio initialized, backed up, and live on `http://127.0.0.1:8514` HTTP `200 ok`).
- **Human Review:** **PENDING** (`0` submitted human reviews in Studio; `0/50` failure catalog verified; `0/5` positive consensus; `0/13` validation negatives human-verified).
- **Official Scientific Acceptance:** **BLOCKED** (`Validation Gate status: BLOCKED`, `phase_3_eligible = false`, `FAR = UNDEFINED` at `0.0000 h` human-verified exposure).

---

## 1. Local Video Inventory & Technical Integrity (`241` Files · `217` Unique SHA-256)

| Metric | Count / Value | Source Artifact |
|---|---:|---|
| Total Physical Video Files Scanned | `241` | [VIDEO_INVENTORY_SUMMARY.csv](VIDEO_INVENTORY_SUMMARY.csv) |
| Unique SHA-256 Identities | `217` (`24` exact duplicate groups) | [DUPLICATE_SPLIT_AUDIT.md](DUPLICATE_SPLIT_AUDIT.md) |
| Groups (`VN_POS` / `VN_NEG` / `VN_NEG_NEW` / `VN_POS_NEW` / `POS_HISTORICAL` / `LEGACY_NEGATIVE` / `FSL_DUPLICATE_COPY`) | `79` / `63` / `25` / `10` / `24` / `16` / `24` | [VIDEO_INVENTORY_SUMMARY.csv](VIDEO_INVENTORY_SUMMARY.csv) |
| Newly Discovered Unassigned Candidates (not in `video_catalog_local_v2.json`) | `35` (`VN_NEG_66..90`, `VN_POS_81..90`) | [VIDEO_INVENTORY_SUMMARY.csv](VIDEO_INVENTORY_SUMMARY.csv) |
| Previously Missing `LEGACY_NEGATIVE` Now Found on Disk | `16 / 16` (`datasets/test_videos/neg/*.avi`) | [VIDEO_INVENTORY_SUMMARY.csv](VIDEO_INVENTORY_SUMMARY.csv) |
| Full Sequential Decode `NORMAL_EOF` | **`238 / 241`** (`0 TIMEOUT`, `0 UNKNOWN_EOF`) | [VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv](VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv) |
| Full Sequential Decode `DECODE_ERROR` | **`3 / 241`** (`VN_NEG_10`, `VN_NEG_48`, `VN_POS_28`) | [VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv](VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv) |

## 2. `POS_07` / `POS_08` / `POS_17` / `POS_18` Root Cause Resolved

Cryptographic and `ffprobe` stream metadata verification proved that `POS_07` (`posVideo5.874.avi`, `80.28s`, SHA `dd0461b4fc58`) and `POS_08` (`posVideo6.875.avi`, `25.80s`, SHA `94bd37ea4a95`) match their `data/ground_truth/events.jsonl` intervals (`0.1–80.28s` and `0.4–25.80s` / `8.8–25.80s`) **exactly**. The historical `+6.400s` and `+15.094s` anomalies resulted from conflating `POS_07/08` AVIs with completely unrelated Vietnamese MP4s (`VN_POS_07.mp4` `73.88s`, `VN_POS_08.mp4` `10.71s`). Zero timestamps were clamped or modified. See [POSITIVE_TIMELINE_INVESTIGATION.md](POSITIVE_TIMELINE_INVESTIGATION.md) and [ANNOTATION_RECONCILIATION.csv](ANNOTATION_RECONCILIATION.csv).

## 3. Three-Level Negative Exposure Reconciliation ([NEGATIVE_EXPOSURE_SUMMARY.json](NEGATIVE_EXPOSURE_SUMMARY.json))

| Exposure Level | Unique Neg Videos | Stream Duration (s) | Stream Duration (h) | Status |
|---|---:|---:|---:|---|
| **Level A — Physical Inventory** (`VN_NEG` 6.9695h + `VN_NEG_NEW` 1.9811h + `LEGACY_NEGATIVE` 0.1623h) | `104` | `32,806.447` | **`9.1129 h`** | Inventory only (not FAR) |
| **Level B — Technically Admissible Candidates** (`NORMAL_EOF`, 0 decode errors; excludes `VN_NEG_10`, `VN_NEG_48`) | `102` | `32,276.804` | **`8.9658 h`** | **`READY_FOR_HUMAN_REVIEW`** (`> 5.0 h` target) |
| **Level C — Human-Verified Eligible Exposure** | `0` | `0.000` | **`0.0000 h`** | **`BLOCKED`** (`FAR = UNDEFINED`, missing `5.0 h`) |

## 4. Ground Truth Studio & Contact Sheets Ready for Human Review

- **Local URL:** `http://127.0.0.1:8514` (loopback-only, verified HTTP `200 ok`).
- **Launch Command:** `.venv\Scripts\python.exe -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514`
- **Private Storage Directory:** `D:\week4_private_human_review` (outside repo; initial SQLite backup verified via SQLite Backup API at `D:\FireWatch_Audit\gt_recovery_v1_20261212T025600Z\sqlite_backup\ground_truth_studio_initial_backup.sqlite3`, `446,464` bytes).
- **Contact Sheets Generated Outside Repo:** `104` JPG contact sheets (`blind/` and `assisted/` strictly separated) + `1` existing failure catalog HTML sheet indexed in [CONTACT_SHEET_INDEX.csv](CONTACT_SHEET_INDEX.csv) (`105` rows).
- **Prioritized Queue:** [HUMAN_REVIEW_QUEUE.csv](HUMAN_REVIEW_QUEUE.csv) (`217` unique non-duplicate videos ranked `P0 → P1 → P2`).
- **Tests:** 17 GT Studio / BBox QA / Preannotation / EOF / Gate fail-closed suites **`163 passed, 6 subtests passed, 0 failed`** ([GT_STUDIO_TEST_REPORT.md](GT_STUDIO_TEST_REPORT.md)).
- **Read-Only Gate Audit:** `Validation Gate status: BLOCKED`, `phase_3_eligible = false` ([validation_gate_result.json](raw/gate_audit/validation_gate_result.json)).
