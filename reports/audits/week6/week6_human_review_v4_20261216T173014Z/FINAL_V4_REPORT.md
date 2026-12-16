# FireWatch Week 6 · V4 final evidence

## Git

Branch `week6/technical-closure-20261208`. Audited baseline, current local commit and verified remote tip `b2af5d2aeabb5cf0bdaf6f243651748c6d00c7ec`. V4 publication is pending. The [manifest](RUN_MANIFEST.json) records the working-source fingerprint and normalized Git blob identities. The [Git scope report](02_GIT_BASELINE_AND_SCOPE.md) identifies the inputs and the [commit proposal](COMMIT_PROPOSAL.md) lists changed paths.

## Results

| Workstream | State | Evidence |
|---|---|---|
| Negative review persistence | VERIFIED | 15 negative heads; 8 submitted by one reviewer (1,197.360 s), 7 drafts (4 with decisions), 0 second-review pairs, 0 consensus and 0 adjudication. All 8 submissions match the saved audit revision and digest. |
| Negative exposure | BLOCKED | 60 filtered technical candidates and 19,044.436 candidate seconds. All 60 source digests rechecked. 48 amendment candidates await approval. 0 admissible seconds, 18,000 remaining. |
| M0 17-case handoff | VERIFIED archive / PENDING_REVIEW semantics | 17 of 17 video/image pairs match original hashes. All are Test, `AUDIT_ONLY_NO_TUNING`. The user's viewing report remains separate from independent receipts. `ERR_034`: SMOKE, 0.7866, one recorded detection, frame 128802, archived PTS 4293.400000000 s. |
| Original boxes | NOT VERIFIED | No coordinates or track ID in the original temporal and frame-event files or associated log. Local checkpoint hash matches archival pin. Inference NOT RUN. |
| Duplicate analysis | PARTIAL | Five compared pairs have distinct archive frames. Box IoU, underlying event independence and track identity are unverified. No candidates merged. |
| PTS HOLD | PARTIAL | 38 before and after in the pinned Studio ledger. Native PTS correction verified for `ERR_009`, 79.80 → 79.84 s. Independent image/PTS binding remains unresolved for 37. |
| Error Catalog Studio | IMPLEMENTED / TESTED | Authenticated role-isolated draft/resume, filters and context evidence, explicit lock-on-submit, private receipt export and separate SQLite store. |
| Verified errors | BLOCKED | 0 verified independent errors, 50 remaining. At most 22 candidates are reviewable under the current HOLD ledger, subject to scientific review. |
| Scientific Gate | BLOCKED | Recovery V1 receipt, referenced by V3: 0/5 positive agreed, 0/13 negative verified, FAR null, `phase_3_eligible=false`. |
| Regression | PARTIAL | Final targeted suite: 110 passed, exit 0. Full suite: 1,187 passed, 5 failed, 6 skipped, 20 setup errors, exit 1. See [full test evidence](REGRESSION_REPORT.md). |

The A3 technical shortlist relied on directory naming for Test protection. V4 protects archived Test ID and SHA aliases in queue preparation and the existing Studio shortlist. BBOX absence originates in the summary-only M0 event archive. The PTS discrepancy originates in a frame ordinal mismatch: the retained manifest-index JPEG differs from the frame at the archive's earlier native PTS. For 37 cases the exact independent rendering remains unresolved.

## Handoff

Use the [reviewer actions](USER_ACTIONS_REQUIRED.md) to finish the specific missing intervals, assign independent coverage, and evaluate the proposed amendment. Use the [commit proposal](COMMIT_PROPOSAL.md) for explicit Git approval. Scientific acceptance, Test tuning and Phase 3 remain blocked.
