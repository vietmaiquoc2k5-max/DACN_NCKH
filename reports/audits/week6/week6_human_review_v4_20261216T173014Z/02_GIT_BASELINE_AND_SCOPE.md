# Git baseline and source scope

| Ref or milestone | SHA |
|---|---|
| Local HEAD and live GitHub Week 6 branch | `b2af5d2aeabb5cf0bdaf6f243651748c6d00c7ec` |
| V3 publication parent | `8f43d7cd001491039668b2ff0a9d93d1f73f852b` |
| Live GitHub main | `cdb403f8a04036c33702c6ac0b8f73de0d707e0b` |
| Merge base with main | `3f9ee7d8858c18059e56915224c8f3715382bdb3` |
| Main-only / Week-6-only | 21 / 92 |

The audited branch is `week6/technical-closure-20261208`. The V4 source is a working-tree change over the pinned baseline. See [RUN_MANIFEST.json](RUN_MANIFEST.json) for raw and LF-normalized hashes.

Source inspected includes `ground_truth_studio/app.py`, `config.py`, `review_repository.py`, `annotation_service.py`, `models.py`, `video_service.py`, `negative_exposure.py`, `scripts/week6/inspect_m0_candidate.py`, `scripts/week6/prepare_negative_exposure_review.py`, `scripts/week6/validate_failure_catalog.py`, `scripts/extract_week6_error_cases.py`, and `scripts/validate_week6_gate.py`. Evidence inputs include the V3 M0 queue, V5 HOLD ledger, the Recovery V1 Gate receipt, A3 queue, pinned local M0 manifest, source videos, original stills, and archive inference/PTS receipts.

The index already contained `DACN_NCKH.bundle`, `branches.txt`, and `commits.txt`. The proposed V4 publication excludes those three indexed paths.
