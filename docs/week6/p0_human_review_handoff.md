# Week 6 P0 human review handoff

The handoff was built on 2026-12-14 from source commit `9a271eb177e58577a73e88694f8c99626f324aea` on `week6/technical-closure-20261208`. The package is local at `runs/week6_human_review_20261214_c27a91f6/`. Its media, Draft snapshots, worksheets, and logs are excluded from Git.

| Check | Observed result |
| --- | --- |
| Review cohort | 5 positive events and 13 negative videos, with 18 coordinator tasks |
| Source integrity | 21 source hashes checked. Video, original annotations, Gate inputs and SQLite hashes matched before and after. SQLite was read in immutable query-only mode with zero changes. |
| Positive evidence | 5 preview timelines. Four AVI/MP4 pairs have distinct hashes and require an approved mapping for all five events. |
| Negative evidence | 12 contact sheets with 66 native-PTS samples. VN_NEG_48 returned a strict decode error after 2,533 frames and needs an authorized disposition. |
| Drafts | 16 of 17 Drafts matched their `SAVE_DRAFT` audit hashes. VN_NEG_48 was at revision 0 without a matching save event. The four positive Drafts had empty event lists. |
| Worksheets | The 54 rows across the independent reviewer and adjudicator sheets had blank decision, identity and signature fields. |
| Artifact checks | 202 reused files matched the prior manifest. The new package contained 56 files, including its checksum list. The verifier matched all 55 listed checksums. |

The build and independent package verifier both exited `0` using Python 3.10.11. These results apply to the local evidence package and its recorded source.

| Local evidence | SHA-256 |
| --- | --- |
| `manifest.json` | `cbaa467d87c5d56de15e82dedeb7c10885673dfb14ce2a3cfe1cd530b3e1755c` |
| `SHA256SUMS` | `cbd329d3e7b28da7ab66b540326a34a9243f017b92e00cdab82ce2245e911bb5` |
| Build log | `fd66b5e5e6037aa7d13252e56f79e4cc5e47be3c623f765b45f507d864da24f3` |
| Verification log | `4c85658b9cb48fd5c4f9d65c881c52ea5fc45fbf18bcca4e451efa7892f0c523` |

The [Recovery V1 Gate receipt](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) remains `BLOCKED` with `phase_3_eligible=false`, 0/5 positive events, 0/13 verified negatives and 0/18,000 seconds of admissible exposure. The project owner must confirm source authority and approve the VN_NEG_48 disposition. Two independent reviewers then record signed decisions and frame/PTS evidence on the authorized sources. The coordinator handles disagreements.
