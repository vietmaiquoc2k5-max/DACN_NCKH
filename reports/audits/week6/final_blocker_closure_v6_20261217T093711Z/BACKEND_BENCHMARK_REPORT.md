# Deployment benchmark evidence (technical)

Reuse native ONNX/OpenVINO export/parity receipts from [V3 export manifest](../final_blocker_closure_v3_20261216T155930Z/EXPORT_MANIFEST.json). The [CPU receipt](../final_blocker_closure_v3_20261216T155930Z/CPU_BENCHMARK_REPORT.md) reports four AVI replay streams with slowest 4.858–4.958 FPS at 11 threads, below the 5 FPS target. At 8 threads throughput declined. Inference dominated the measured 60-second rounds, and replay ended at NMS. Receipt includes drops and p50/p95; tracker, verifier and RTSP are outside that benchmark. Preserve the CPU target and investigate inference/queue stages on a native setup.

The [strict CUDA receipt](../final_blocker_closure_v3_20261216T155930Z/CUDA_PARITY_REPORT.md) reports maximum coordinate delta 0.010009765625 against bound 0.01, including sample 19, so GPU closure remains blocked. Isolate that input against the same graph/provider and compare raw head, scaling and NMS stages before measuring slowest stream. No tolerance was raised.

See the [V6 runtime probe](PHYSICAL_SPLIT_AND_RUNTIME_RECEIPT.json). Current project venv cannot import ONNX Runtime, OpenVINO or TensorRT. Fresh native replay and TensorRT engine execution are BLOCKED_ENVIRONMENT in this venv. No alternate backend execution was promoted. The 15 FPS/GPU-per-stream production requirement remains unverified.
