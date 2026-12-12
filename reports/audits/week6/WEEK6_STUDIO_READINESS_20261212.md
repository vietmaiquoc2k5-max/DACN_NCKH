# Week 6 Studio readiness preflight

**Status: BLOCKED.** The media preflight on 2026-12-12 stopped at a source-binding conflict for `POS_07` and `POS_08`. The audited branch was `week6/technical-closure-20261208` at `405f2dde74b63c1dad984e333e760e6f2f4437fb`. The [full Ground Truth audit](WEEK6_GT_FULL_AUDIT_20261212.md) records the earlier inventory and evaluation.

## Verified source-binding conflict

| ID | Studio catalog source | Validation worksheet source | Frozen event end |
| --- | --- | --- | ---: |
| `POS_07` | `posVideo5.874.avi` (80.280200 s) | `VN_POS_07.mp4` (73.880000 s) | 80.28 s |
| `POS_08` | `posVideo6.875.avi` (25.800000 s) | `VN_POS_08.mp4` (10.706089 s) | 25.80 s |

The four files were rehashed and probed in read-only mode. The source SHA-256 values differ between the catalog and worksheet for each ID. Three worksheet events remain `PENDING_REVIEW`. The event ends exceed the worksheet-bound stream durations by 6.400000 s for `POS_07` and 15.093911 s for both `POS_08` events.

`POS_07` and `POS_08` require the project owner to confirm the authoritative source for each event and verify the event boundaries against that source. Full inventory verification, contact-sheet QC, Studio verification, and test execution were stopped for this preflight. The preflight preserved the worksheet, frozen annotations, split membership, and review records.

## Acceptance order

1. Complete the inventory and verify each file's SHA-256, metadata, duration, decode status, provenance, and split.
2. Pass contact-sheet QC for temporal coverage, frame timestamps, image integrity, and source identity.
3. Verify that Studio opens the correct original video, contact sheet, and existing annotation together.
4. Have the project owner review `POS_07` and `POS_08` first, then the remaining positive videos and all negative videos.
5. Update review status and sign off after the owner verifies the content.

The private preflight evidence report has SHA-256 `0c4799d06648b9d99820bd8259dfb79c90d4730df97dc68fcf1d2ac6f8507a0c`.
