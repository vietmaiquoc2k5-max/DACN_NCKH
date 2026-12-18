# FireWatch Week 6 ? Hotfix V6.1

Audited base \`2d96ab620cf0a417c5ee8ae928328d849b44223a\` on \`week6/technical-closure-20261208\`. Source and evidence are prepared for review. Publication approval is pending.

- Timestamp bridge and draft recovery status: **VERIFIED (targeted scope)**. See browser and targeted results below.
- Current reviewer slot: 2 drafts with a save receipt (VN_NEG_45, VN_NEG_49), 2 started draft without a save receipt (VN_NEG_20, VN_NEG_46). Historical draft now SUBMITTED: VN_NEG_43, VN_NEG_47, VN_NEG_50, VN_NEG_51. Owner query on the final read-only snapshot returned 4 current drafts.
- Browser exit 0. .
2 passed in 58.97s
- Targeted exit 0. ..........................................                               [100%]
42 passed in 106.13s (0:01:46)
- Full regression exit 1. FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_relative_symlink_escape_is_invalid_path
6 failed, 1223 passed, 7 skipped, 1 warning, 83 subtests passed in 309.73s (0:05:09)
- Studio SHA changed during concurrent reviewer activity. The final snapshot records four new SUBMIT_REVIEW transactions with matching owner, revision and audit hash. Those four retained their source SHA and interval lists. VN_NEG_46 then received a fresh Round B draft while its submitted predecessor remained retained. All 21 preflight submissions, 202 audit rows and all 64 M0 revisions were retained.
- Scientific Gate remains BLOCKED in the last committed receipt, with phase_3_eligible=false. Phase 3 was not run.

Commit scope: five Studio files, two test files and this evidence directory. The three unrelated staged files remain staged.

## Runtime compatibility follow-up

A separate Edge regression passed for the reported missing own_saved_drafts method. The stale-backend guard presented restart guidance and the clean process resumed the identical saved review. The production Studio and M0 SQLite SHA-256 values matched before and after this follow-up.
