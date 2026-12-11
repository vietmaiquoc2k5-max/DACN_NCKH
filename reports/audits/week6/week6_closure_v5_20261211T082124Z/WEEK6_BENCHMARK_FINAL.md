# Week 6 benchmark · V5

**Benchmark correction implemented and tested. CPU target FAIL. Physical MT5 BLOCKED.** The matched replay uses the pinned V4 code at `37fc9b38d6c05f6a2b948192380e1aa8d7fc1f2c` and the V5 working source digest recorded in the receipt. Both use M0 and four byte-identical AVIs, 640×640, B=4, two queue slots per stream, 5 seconds, three repeats, and the same CPU/GPU runtime settings. Warmup is 8 batches on CUDA and 3 on CPU. [Matched replay JSONL](raw/benchmark.jsonl) · [Command and exit](COMMANDS_AND_EXIT_CODES.md)

## Measurement

V4 consumed one prefilled item per stream before timing, ended the clock after cleanup, assigned queue capacity to queue depth and reported zero drops. V5 starts the clock after warmup and before launching decoders, keeps the first prepared item, and timestamps stop before cleanup. Input opens, batch assembly, completed inference and optional NMS are included. A batch begun before the duration limit can finish beyond it and is counted with its actual elapsed time. Startup and shutdown results are reported separately as measured or excluded by that boundary.

- Total FPS = completed real frames ÷ monotonic elapsed seconds. Per-stream FPS = that stream's completed frames ÷ the same interval. The slowest stream is the minimum. Each stream also records first and last completion time and their span. Equal rates follow synchronized batch assembly while sources are active. Static-shape padding after an EOF, error or timeout is reported and excluded from counts.
- Per-batch p50/p95 use quantiles over assembly through completed inference, including NMS when enabled. Decode and preprocessing times are worker totals that overlap the consumer. Batch assembly includes waiting and packing. Queue depth is the measured aggregate high-water mark.
- Prepared frames minus completed frames are the reported drops. At run stop these were two queued frames per stream. Work still inside decode/preprocess at cutoff falls outside the prepared-frame count. The benchmark uses a bounded queue and backpressure and records timeout, decode errors, EOF count and cleanup duration. It reports incomplete cleanup as an error.

## Matched replay

Values are ranges across three 5-second repeats. Latency values are medians of the repeat p50/p95 values in ms.

| Backend and scope | V4 accounting FPS per stream | V5 accounting FPS per stream | V5 total FPS | V5 p50 / p95 | V5 queued at cutoff |
|---|---:|---:|---:|---:|---:|
| PyTorch CUDA FP16, decode through inference | 13.019–16.060 | 15.811–16.175 | 63.244–64.699 | 60.2 / 76.4 | 8 per repeat |
| ORT CPU FP32, 6 intra-op | 2.640–2.890 | 2.633–2.821 | 10.532–11.283 | 344.2 / 424.0 | 8 per repeat |
| OpenVINO CPU FP32, throughput | 2.518–2.643 | 2.550–3.172 | 10.202–12.689 | 365.7 / 403.8 | 8 per repeat |

The archived V4 report recorded CUDA 16.183–18.006, ORT 3.218–3.238 and OpenVINO 2.765–2.777 using two repeats and V4 accounting. The new matched V4 replay differs on this host. Keep the archived values with their own receipt and scope. The corrected GPU result covers synchronized local AVI processing through inference. Independent camera FPS, GPU performance with NMS, and four-camera soak remain unverified. [Archived V4 benchmark receipt](raw/v4_bench_receipt.json)

## CPU optimization with NMS

| CPU configuration | FPS per stream | Total FPS | p50 / p95 ms | Mean-stage inference / assembly / NMS ms | Median process CPU / RSS MiB |
|---|---:|---:|---:|---:|---:|
| ORT 6 intra-op, 1 inter-op | 2.611–2.678 | 10.443–10.712 | 371.6 / 418.8 | 364.0 / 11.2 / 2.2 | 648.4% / 1629.3 |
| ORT 3 intra-op, 1 inter-op | 2.255–2.465 | 9.022–9.860 | 420.5 / 460.7 | 411.6 / 9.2 / 1.8 | 426.6% / 1438.7 |
| OpenVINO throughput | 3.088–3.162 | 12.354–12.647 | 316.1 / 349.4 | 310.3 / 7.7 / 1.7 | 402.8% / 1629.4 |
| OpenVINO latency, 1 stream, 3 threads | 2.724–2.979 | 10.898–11.915 | 339.6 / 387.5 | 335.5 / 8.2 / 2.1 | 419.3% / 1343.1 |

The profile shows inference dominating the batch critical path. All corrected rows reached queue high-water 8 and reported zero decoder errors and timeouts. The tested lower-thread alternatives reduced memory and also reduced throughput. Keep the 640 protocol. A faster CPU or a strictly verified accelerator requires another matched E2E run on approved hardware. Layout changes beyond the measured B=4 configuration remain untested.

See [RTSP readiness](WEEK6_RTSP_READINESS.md) for separate network transport evidence.

The 5 FPS target for each of four synchronized streams requires a completed B=4 batch every 200 ms on average. The best profiled configuration spends about 310 ms in inference alone, so reaching the target needs substantial inference acceleration under the same protocol.
