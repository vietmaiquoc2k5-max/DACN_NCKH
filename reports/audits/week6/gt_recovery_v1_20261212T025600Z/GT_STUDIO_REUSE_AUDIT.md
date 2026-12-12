# Ground Truth Review Studio — Reuse & Readiness Audit (`gt_recovery_v1_20261212T025600Z`)

## 1. Existing Studio Capabilities Verified (`ground_truth_studio/`)

All 25+ modules of the existing standalone Streamlit application (`ground_truth_studio/app.py`) were inspected and verified intact at HEAD `b20872ef`:

| Component | File(s) | Verified Capabilities |
|---|---|---|
| Entrypoint & UI | `app.py`, `player/index.html`, `bbox_canvas/` | Dark UI, Overview, Positive Review, VN_POS Candidate Review, Negative Review, BBox QA, Review Progress, Single Reviewer Export, Adjudication, Export Report. Zero YOLO/detector imports. |
| Config & Path Confinement | `config.py`, `settings.example.json` | Confines repo paths against traversal/symlink escapes; enforces private storage strictly outside repo (`D:\week4_private_human_review` by default or `GT_STUDIO_PRIVATE_DIR`). |
| Source Integrity & Catalog | `integrity_service.py`, `catalog_recovery.py`, `preannotation.py` | Authenticates frozen `events_v1.1_snapshot.jsonl` SHA-256; loads `video_catalog_local_v2.json` (`183` entries); exposes read-only provisional split hints without leaking predictions/labels; reuses authenticated v2 source PTS for `VN_POS`. |
| Video & PTS Service | `video_service.py`, `background_jobs.py` | Verifies source SHA-256 before opening; extracts native `ffprobe` PTS (falls back explicitly to `ESTIMATED_FRAME_INDEX_OVER_FPS`, never hides uncertainty); sequential ordinal frame decode (no VFR seek assumptions); 64 KiB HTTP Range proxy streaming in private cache. |
| Persistence & Auth | `review_repository.py`, `admin.py`, `models.py` | SQLite WAL + optimistic revision locking + SQLite backup API (`backups/`); salted PBKDF2 accounts; 12h opaque tokens; 1 `person_id` = 1 role; Annotator 02 isolated from Annotator 01 & historical GT. |
| Single Reviewer & Dual Adjudication | `single_reviewer.py`, `annotation_service.py`, `adjudication_service.py`, `export_service.py` | Supports single real human (`SINGLE_HUMAN_REVIEWED_PROVISIONAL`, never opens Gate) AND independent dual reviewer + adjudicator (`HUMAN_ADJUDICATED_CANDIDATE`, `pending_verification`); exports 6 compatible CSVs + JSONL + SHA-256 manifest to private `exports/`. |
| BBox QA Workspace | `bbox_page.py`, `bbox_queue.py`, `bbox_service.py`, `bbox_snapshot.py`, `bbox_resolution.py`, `bbox_export_adapter.py` | Frame-level bounding box inspection, quarantine resolution, and lineage-bound export adapter. |

## 2. Catalog Coverage Gap Identified (Without Modifying Frozen Manifests)

- `data/video_catalog_local_v2.json` (generated `2026-11-13`) contains `183` records (`80 VN_POS`, `63 VN_NEG`, `24 POS_HISTORICAL`, `16 LEGACY_NEGATIVE` marked `source_available=False`).
- Local filesystem scan in V1 found **241 video files**:
  - All `16` `LEGACY_NEGATIVE` AVIs now exist on disk at `datasets/test_videos/neg/negsVideo1..16*.avi`.
  - **35 newly added candidate videos** exist in `datasets/negative_videos/` (`VN_NEG_66..90.mp4` = 25, `VN_POS_81..90.mp4` = 10) not yet in `video_catalog_local_v2.json`.
  - `FireSmokeLabeler/videos/` holds `24` AVI copies duplicating `datasets/test_videos/pos/`.
- **Policy Compliance:** Frozen `data/video_catalog_local_v2.json` and `data/ground_truth/*` are preserved untouched; the new full inventory (`VIDEO_INVENTORY_SUMMARY.csv`) and prioritized `HUMAN_REVIEW_QUEUE.csv` capture all 241 files and 35 new candidates without altering frozen membership or splits.

## 3. Private Directory & Pre-Existing Data Check

- Checked `D:\week4_private_human_review` and `D:\workspace\week4_private_human_review`: neither directory existed prior to V1 (`False`). Zero prior Studio SQLite reviews or accounts at risk.
- Verified external review records at `D:\Validation_Negative_12_Videos\03_Review_Evidence\Human_Review_Worksheet_12_Candidates.csv`: all 12 rows currently remain `PENDING_REVIEW` / `admissible_far_sec = 0.00` (preserved read-only).
- Studio local environment verified: `Python 3.10.11`, `Streamlit 1.65.0`, `SQLite 3.40.1`, `OpenCV 5.0.0`, `ffmpeg` & `ffprobe` available on PATH.
