# Strict EOF verification

Executed src.video_audit_v2 on the 13 official cohort sources. Current classification counts: {'NORMAL_EOF': 8, 'NEEDS_REVIEW': 4, 'DECODE_ERROR': 1}. Strict complete decode total 1197.360000 s before scientific filters. VN_NEG_48: DECODE_ERROR (COUNTS_DECODER_OR_PROBE_ERRORS). Tool exit counts, native/decoder fields and private log fingerprints are preserved. VN_NEG_48 used the same pinned bytes; the strict run reports 2,533 read frames versus 2,597 packets. This fresh DECODE_ERROR leaves the official FAIL_TRUNCATED_STREAM hold intact. No source repaired or replaced.

Full decoder duration and native timeline come from the strict receipts when present. A header probe or OpenCV grab failure alone cannot establish EOF. Current technical diagnostics were not published as Gate admission.
