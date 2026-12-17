# Positive GT · source recovery

The worksheet still identifies VAL_POS_07_FIRE, VAL_POS_08_FIRE, VAL_POS_08_SMOKE, VAL_POS_17_SMOKE and VAL_POS_18_SMOKE. V6 reads the current Studio catalog and review heads and compares local hashes plus ffprobe stream headers with those worksheet identities. The [receipts](POSITIVE_SOURCE_RECEIPTS.json) contain stream time base/start, rate, duration and available frame counts for each source.

| Video | Studio AVI stream duration (s) | Worksheet MP4 stream duration (s) |
|---|---:|---:|
| POS_07 | 80.280200 | 73.880000 |
| POS_08 | 25.800000 | 10.706089 |
| POS_17 | 20.100000 | 1500.440000 |
| POS_18 | 70.100000 | 4425.000000 |

POS_07 and POS_08 refer to different AVI and MP4 bytes in Studio and the worksheet. The same source-alignment block applies to POS_17 and POS_18. Their archived V3 Studio timing is reusable only for the SHA-pinned AVI. Separate canonical source/linkage approval is required before copying boundaries or opening a Gate-bound round. A full VFR frame probe timed out on VN_POS_17; the successful retry verifies stream headers. No timestamp mapping or frame-level adjudication was invented. The report and queue preserve the owner’s draft revisions and evidence. The [blind queue](POSITIVE_QUEUE_BLIND.csv) contains one assignment per video, four held assignments for the five target events.
