# Scientific Gate · Read-only audit V5

**BLOCKED.** `phase_3_eligible=false`. The CLI exited 0 after producing a report. Admission remains blocked by 0/5 positive consensus, 0/13 verified negatives, and 0.0/5.0 admissible hours. FAR is undefined at zero admissible exposure. [Gate JSON](raw/gate_audit/validation_gate_result.json)

- The auditor rehashed five inputs including the existing split manifest and GT events. Its provenance status `VALID` describes those local input checks. The separate blocker `PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED` remains active.
- POS_07 and POS_08 have historical AVI versus current MP4 timeline discrepancies. Require pinned original sources, decoded timestamp mapping and independent positive reviews. Existing GT is preserved.
- VN_NEG_48 is recorded `FAIL_TRUNCATED_STREAM`. Other candidates remain pending human review with legacy `PASS_OPENCV_PROBE_UNVERIFIED_EOF` records. The Gate checks admissible EOF/verdict combinations, hashes, source identity and trusted review/cohort approval before accepting exposure.
- The protocol lacks an approved integrated trust root, review signature policy and verified positive attestations. A signed, bound cohort needs the approved operating evidence and ≥5 h eligible after exclusions. Treat any status or digest ambiguity as a hold.
- Physical byte overlap checks and training-time lineage are documented in [physical lineage](raw/physical_supplement.json) and [MT2 checkpoint inventory](raw/mt2_supplement.json). Image digests alone cannot establish source/scene independence or the membership used by historical training.

See [human actions](WEEK6_REMAINING_HUMAN_ACTIONS.md) for authority and dependencies.

Physical D-Fire contains 17,221 Train, 4,700 Val and 2,153 Test images. Of the exact-byte groups, 2,547 cross Train and Val and zero include Test; 26 handoff image claims disagree with current bytes. The handoff lists no source-video SHA for those rows, so near-duplicate and scene lineage stay open. The VN manifest lists 1,868 Train, 623 Val and 630 Test images, with no missing declared files, cross-split video IDs or duplicate-byte groups among these rows.
Fresh ffprobe stream durations are 73.880000 s for POS_07 and 10.706089 s for POS_08. Their open event offsets are 80.28 s and 25.80 s. VN_NEG_48 reports 86.566667 s of video versus 281.505624 s declared by the container. Container metadata provides a cross-check for the existing EOF hold. [Pinned hashes and timestamp metadata](raw/timeline_probe.json)
