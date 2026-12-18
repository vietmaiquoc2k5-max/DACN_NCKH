# UI performance on synthetic fixtures

The baseline code immediately sent a mark from the cached frame, so its dispatch time and the post-fix confirmed-frame time describe different work. These single-session measurements do not establish a throughput improvement or reproduce the reported production hang.

```text
V6.1 VFR seek and mark confirmed: 547.0 ms
Baseline VFR immediate mark: 0.8 ms, emitted stale frame 0.000 s for seek to 0.5 s
.fixture browser rapid seek to confirmed frame: 312.0 ms
```

Over 30 repeated read-only snapshot calls, the median baseline owner query was 1.318 ms, and the additional draft dashboard query was 1.566 ms. The queries return different projections, so these are latency measurements rather than a speedup claim.

The Studio retains its player grant and bridge across ordinary reruns. It caches the last source frame per session and preserves the editor during proxy preparation. Preparation jobs still deduplicate by key and support retry on failure. No production workload benchmark was run. Cold source decode can still delay display of the first exact source frame, and a production freeze has not been reproduced.
