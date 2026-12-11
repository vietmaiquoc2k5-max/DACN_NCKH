# Failure catalog · V5

**Integrity validator PASS. Human acceptance BLOCKED.** The read-only validator reported 60/60 extracted images with matching M0 claim, zero violations, 0/50 verified, 60 pending, 30 FIRE and 30 SMOKE predictions. Splits are 40 Train, 1 Val and 19 Test. The manifest SHA-256 is `f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`. [Validator JSON](raw/catalog.json)

The [SHA manifest](raw/catalog_reconciled_sha_manifest.csv) binds each case to the rebuild run ID, on-disk source video, image and M0. The [PTS hold list](raw/catalog_reconciled_pts.csv) preserves 14 holds and records 24 additional one-frame packet-rank diagnostics without reclassifying them. It retains historical frame index, packet rank, PTS seconds and archived evidence reference. Packet rank can differ from decoded display order. Independent frame PTS/source timeline reconciliation is required before changing a hold. The [FN audit](../../../../runs/week6_m0_error_catalog_20261206_ebf22804/fn_candidate_audit.csv) records zero FN candidates pending finalized positive GT.

Use the [existing image and video contact sheet](../week6_technical_closure_eval_20261210T183940_3c22e125/error_catalog_review_sheet.html) and separate [Reviewer A](FAILURE_CATALOG_REVIEWER_A_V5.csv) and [Reviewer B](FAILURE_CATALOG_REVIEWER_B_V5.csv) worksheets. Review the pinned clip at each timestamp with at least ±5 s context, document uncertainty and refer holds or disagreements to the coordinator. The 19 Test rows are reserved for retrospective error analysis. All forms remain blank with pending status.


