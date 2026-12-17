# Error Catalog capacity

| Measure | Count |
|---|---:|
| Archived candidates | 60 |
| Archive split | 40 Train, 1 Val, 19 Test |
| Submitted | 22 |
| Draft | 1, ERR_044 |
| No review and technically held | 37 |
| NO_HOLD waiting for first submission | 0 |
| Technically reconciled HOLD candidates | 38 |
| Operational holds | 38 |
| Submitted reviewer FP claims | 21 |
| Submitted uncertain observations | 1, ERR_006 |
| Submitted true positives | 0 |
| Independently verified distinct errors | 0 |
| Exact duplicate candidate pairs | 0 |
| Invalid source/JPEG among archived candidates | 0 |
| Missing original bounding box | 60 |
| Original or reproduced bounding box recovered | 0 |
| Verified shortfall against minimum 50 | 50 |
| Additional archival review proposals | 59 Train |

All 60 candidates were compared pairwise. Among 1,770 comparisons, 304 pairs share source SHA and have distinct archived alert intervals. The remainder have different source digests. The listed pairs have no exact duplicate source/frame/JPEG binding. Difference-hash distance is a supporting observation; even identical-looking frames do not establish the same alert. The archive has no matching tracks or boxes to support causal or cross-episode merger. The 60 archive episode IDs are archive-level units. Future verified event accounting must respect independently accepted event identity. [Pair inventory](14_DUPLICATE_ERROR_ANALYSIS.csv)

The exact pinned B2 alert log contains 421 rows. Re-running only its catalog extractor, with the archived five-second same-class merge rule and the cap removed, yielded 353 archival episodes. We identified 59 extra proposals on seven SHA-pinned Train sources after excluding Test and uncertain splits, keeping the Recovery `NORMAL_EOF` criterion, and reserving separation from existing and proposed intervals with the extractor's five-second gap regardless of class. These are review leads. Native frame evidence, bbox where available, two blind reviews and adjudication as required still apply. No model was executed and the source archive remains unchanged. [Proposal queue](16_ADDITIONAL_REVIEW_QUEUE.csv)

The original M0 frame and temporal event files report summaries without coordinates. Other Week 4 JSONL files contain boxes, but their source IDs cover only POS and REAL_NEG videos, outside the M0 catalog. The M0 checkpoint SHA matches. The historical source script configures input size 416 and the related provenance audit reports 640. Complete preprocessing/NMS replay and exact alert-to-frame binding remain unresolved, so reproduced boxes were not attempted. [Box audit](12_BOUNDING_BOX_RECOVERY.csv) · [Checkpoint and candidate archive provenance](13_CHECKPOINT_PROVENANCE.json)
