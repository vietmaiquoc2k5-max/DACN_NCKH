# FireWatch Ground Truth Studio & Video Evaluation — Historical Commit Review (`gt_recovery_v1_20261212T025600Z`)

**Verified HEAD:** `b20872ef840af780098cb5658d22fabf24fc4fc2` (`week6/technical-closure-20261208`)

## 1. Reference Commits Audit (16 Reference SHAs + Related History)

| Commit | Branch(es) | Key Files / Area | Functionality | Available in Current HEAD (`b20872ef`) | Reuse Decision |
|---|---|---|---|---|---|
| `2f2e363b` | `week6/technical-closure-20261208` (ancestor) | `data/ground_truth/events.jsonl`, `src/event_eval.py` | Week 4 benchmark evaluation pipeline and initial 35-event GT dataset | **YES** (ancestor of HEAD) | **REUSE** (`events.jsonl` read-only frozen baseline) |
| `148cf3c5` | `week6/technical-closure-20261208` (ancestor) | `src/bytetrack_adapter.py`, `data/ground_truth/` | Tracking adapters and GT event benchmark suite | **YES** | **REUSE** |
| `9c727caf` | `week6/technical-closure-20261208` (ancestor) | `src/event_eval.py`, `data/ground_truth/` | Enforce verified-only GT policy (`only_verified=True`) and onset matching | **YES** | **REUSE** (mandatory fail-closed policy) |
| `a41988cf` | `week6/technical-closure-20261208` (ancestor) | `src/event_eval.py`, `src/video_audit.py` | Independent GT enforcement, full-frame FAR, honest multicamera benchmarks | **YES** | **REUSE** |
| `fdaa4d8e` | `week6/technical-closure-20261208` (ancestor) | `src/video_audit.py`, `tests/test_video_audit_and_consistency.py` | Scientific revalidation and video audit reliability hardening | **YES** | **REUSE** |
| `30239cc1` | `week6/technical-closure-20261208` (ancestor) | `src/ground_truth_integrity.py`, `data/ground_truth/events_v1.1_snapshot.jsonl` | Frozen GT v1.1 snapshot + SHA-256 checksum validation | **YES** | **REUSE** (frozen snapshot immutable) |
| `b6a5d086` | `week6/technical-closure-20261208` (ancestor) | `ground_truth_studio/*`, `week4_recovery_toolkit/` | Ground Truth Review Studio v1 (SQLite WAL, auth, blind dual-reviewer, HTTP Range player, adjudication, export) | **YES** | **REUSE** (core Studio engine) |
| `6ec06e40` | `week6/technical-closure-20261208` (ancestor) | `ground_truth_studio/single_reviewer.py`, `catalog_recovery.py`, `scripts/recover_week4_dataset.py` | Dataset recovery pipeline, `video_catalog_local_v2.json`, Single Reviewer Research Mode | **YES** | **REUSE** |
| `97397091` | `week6/technical-closure-20261208` (ancestor) | `ground_truth_studio/*`, `tests/test_gt_studio_*.py` | Research configurations, GT Studio hardening, and Studio test suite | **YES** | **REUSE** |
| `73034262` | `week6/technical-closure-20261208` (ancestor) | `ground_truth_studio/preannotation.py`, `data/vn_pos_preannotation_*`, `src/video_audit_v2.py` | 80 VN_POS strict v2 audit, exact/near-duplicate grouping, preannotation split manifest | **YES** | **REUSE** (reuse SHA-verified v2 PTS audits) |
| `ed406cca` | `week6/technical-closure-20261208` (ancestor) | `ground_truth_studio/*`, `scripts/run_week5_domain_adaptation.py` | GT Studio integration & Week 5 domain adaptation recovery pipeline | **YES** | **REUSE** |
| `5df62d8a` | `week6/technical-closure-20261208` (ancestor) | `docs/WEEK5_DOMAIN_ADAPTATION_REPORT.md`, GT audits | Week 5 DA pipeline, GT audits, closure artifacts | **YES** | **REUSE** (reference audit) |
| `2e4b73a5` | `week6/technical-closure-20261208` (ancestor) | `ground_truth_studio/bbox_*.py`, `ground_truth_studio/bbox_canvas/` | Bounding Box QA workspace, queue, snapshot, export adapter | **YES** | **REUSE** (BBox QA workspace) |
| `0b736e8b` / `85d8f6b3` | `week6/technical-closure-20261208` (ancestor) | `ground_truth_studio/bbox_resolution.py`, `tests/test_bbox_qa.py` | BBox QA integrity recovery and quarantine resolution workflow | **YES** | **REUSE** |
| `e1a48f2a` | `audit/week6-human-review-20261206`, `origin/main` | `reports/audits/week6/WEEK6_HUMAN_REVIEW_AND_GATE_BLOCKER_AUDIT.md`, `runs/week6_human_review_audit_20261206_ebf22804/*` | Week 6 human review blocker package, blind worksheets, PTS audit summary | **NO** (not ancestor of Week 6 branch; read-only reference only) | **READ_ONLY_REFERENCE** (do not cherry-pick blindly; V5/V6 + V1 cover all worksheets & PTS reconciliation cleanly) |
| `b9c6a2e0` | `week6/technical-closure-20261208` (ancestor) | Human review provenance reconciliation docs | Reconcile FireWatch human review provenance | **YES** | **REUSE** |
| `ec6656eb` | `week6/technical-closure-20261208` (ancestor) | `scripts/week6/validate_failure_catalog.py`, `tests/test_week6_failure_catalog_validator.py` | Fail-closed M0 60-case failure catalog validator | **YES** | **REUSE** |
| `b20872ef` | `week6/technical-closure-20261208` (HEAD) | `scripts/week6/run_export_parity_and_bench.py`, `reports/audits/week6/week6_closure_v6_*` | Week 6 V6 ORT CUDA EP parity, CPU 4-stream optimization, Gate read-only evidence | **YES (HEAD)** | **BASE_HEAD** |

## 2. Key Architectural Takeaway

15 of 16 referenced commits (including the entire `ground_truth_studio/` application, BBox QA workspace, `single_reviewer.py`, `preannotation.py`, `video_audit_v2.py`, `validate_week6_gate.py`, and `validate_failure_catalog.py`) are already present in `HEAD` (`b20872ef`). No code reconstruction or cherry-picking from `main` or other branches is needed.
