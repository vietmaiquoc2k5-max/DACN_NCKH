# Error Catalog capacity

| Accounting item | Count |
|---|---:|
| Archived candidates (Val / Train / Test) | 60 (1 / 40 / 19) |
| Source and image bytes match archived hashes | 60 |
| Candidates with matching bytes and no recorded PTS hold | 22 |
| PTS holds reviewed / technically reconciled / released in Studio | 38 / 1 / 0 |
| Original boxes found / reproduced predictions | 0 / 0 |
| User-reported case viewings / verified new human receipts | 17 / 0 |
| Same archived frame among five requested pairs | 0 |
| Independently verified distinct errors | 0 |
| Verified TP / uncertain dispositions | 0 / 0 in inspected records |
| Remaining verified errors against target | 50 |

All 38 archived HOLD rows show a one-frame discrepancy between the manifest and the display rank for the archived PTS. OpenCV reproduced every archived JPEG at the manifest ordinal and none at the display rank of the archived PTS. An FFmpeg extraction separately confirmed the native PTS of the manifest ordinal in all 38 cases. Its re-encoded JPEG matched the archive byte-for-byte only for **ERR_009**: source `VN_NEG_13`, display ordinal `1995`, native PTS `1021952 × 1/12800 = 79.84 s`, replacing the timing reference `1021440 × 1/12800 = 79.80 s` at ordinal `1994`. This correction is additive. For the other 37, the independent rendering differs and the original capture transform still needs verification. The Studio retains its original HOLD ledger; no scientific labels were promoted.

All five examined pairs use different indices, PTS values, JPEG digests and archived candidate IDs. Four have the same prediction class and one has different classes. The archive extractor used a five-second, same-class episode rule. That rule and the available summaries establish archived candidate identity. Physical independence still requires review because track/box evidence is absent. No merge was applied.

At most 22 archived candidates can proceed before resolving any HOLD. Even if every one ultimately qualifies, at least 28 more distinct errors are needed. Recover PTS evidence and review the retained queue under the approved protocol. If insufficient, request a new provenance-bound candidate package with splits preserved. Keep Test audit-only. Count only agreed/adjudicated FP or FN instances with aligned evidence, once per independent event.

[Per-case holds](PTS_HOLD_RESOLUTION.csv) · [Ordinal re-encoding](PTS_FRAME_COMPARISON.csv) · [Native FFmpeg extraction](PTS_NATIVE_EXTRACTION.csv) · [Pair analysis](DUPLICATE_EVENT_ANALYSIS.csv) · [Archive coordinates audit](raw_prediction_evidence.json)
