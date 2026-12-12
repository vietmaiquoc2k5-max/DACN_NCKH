# Week 6 Ground Truth audit and review preparation

The validation gate returned **BLOCKED** on 2026-12-12. Phase 3 eligibility is false. Phase 3 and MT3 were not run.

## Baseline

The audit ran against branch `week6/technical-closure-20261208` at `ee5bcd3f275a07209e9f565219e55e4482a70cd0`. The remote branch matched the audited commit. Its parent is `b20872ef840af780098cb5658d22fabf24fc4fc2`.

The history scan covered 96 commits across local refs, including all ten requested Git objects. The 18 published V1 artifact hashes matched their manifest. Both frozen ground-truth files and the split manifest matched the audited Git tree.

## Inventory and review preparation

| Measurement | Result |
| --- | ---: |
| Physical files, including fixtures | 5,149 |
| Distinct SHA-256 identities, including fixtures | 396 |
| Byte-identical copies beyond the first per SHA-256 | 4,753 |
| Media files outside identified fixture directories | 358 |
| Distinct media SHA-256 identities outside fixture directories | 226 |
| Media identities with normal EOF | 212 |
| Media identities with unknown EOF | 11 |
| Media identities with truncated streams | 3 |
| Media identities with incomplete technical metadata | 119 |
| Media identities with provenance awaiting verification | 226 |
| Media identities lacking an acquisition reference | 220 |
| Model box candidates awaiting human review | 8,372 |
| Human review queue entries | 2,033 |
| Blind and assisted contact sheets generated | 275 each |

Full-stream integrity used FFmpeg and ffprobe. The three truncated media sources were `VN_NEG_10`, `VN_NEG_48`, and `VN_POS_28`. The inventory confirmed the 35 unassigned review candidates from V1 by source hash and includes 44 uncataloged media identities. The audit carried forward 83 near-duplicate candidates for human confirmation.

Every media identity outside fixture directories has a new blind and assisted contact sheet. The failure-catalog HTML was reused after hash verification. The image assessment uses sampled frames. All model proposals retain the `AI_CANDIDATE_NOT_GROUND_TRUTH` status. Geometry checks covered 1,922 existing Studio queue items, including 1,307 empty labels that require human adjudication.

## Exposure and gate

| Negative exposure, deduplicated by SHA-256 | Hours |
| --- | ---: |
| Physical media | 9.1129 |
| Technically admissible from the audit passes | 6.8331 |
| Human-verified and eligible for FAR | 0.0000 |
| Shortfall to the proposal target | 5.0000 |

FAR is undefined. Five validation positive events lack agreement, and thirteen validation negatives await full-view human review. Signed review attestations and physical split and checkpoint lineage remain gate blockers.

## Studio and tests

Ground Truth Review Studio supports the existing review workflow and can be reused. The production database had 192 catalog entries and zero review sessions. The audit verified the database read-only and confirmed its hash before and after inspection.

The Studio suite passed 42 of 42 tests. Across 486 distinct test IDs, the latest results after isolated fixture retries were 474 passed, 11 failed, and 1 skipped. Remaining failures concern Windows symlink and open-handle behavior. The JUnit report records a skip for a Git clone subtest because the Windows process could not create its signal pipe.

## Human review priorities

1. Verify source identity and onset/offset for the five validation positive events. Resolve the competing source bindings for `POS_07`, `POS_08`, `POS_17`, and `POS_18`.
2. Review the thirteen validation negative videos in full and resolve the technical finding for `VN_NEG_48`.
3. Verify acquisition records, review the sixty failure candidates, adjudicate box candidates, and confirm the protocol sample for the planned 1,000 Vietnamese frame reviews and 100 cross-reviews.

The private audit package contains 17 deliverables. The package verifier checked 4,847 manifest entries and 550 generated sheets. The SHA-256 of its final checksum manifest is `da34f301d091895f77b3967f3443d296503e7819fe1d6240815c6e95ee485556`.
