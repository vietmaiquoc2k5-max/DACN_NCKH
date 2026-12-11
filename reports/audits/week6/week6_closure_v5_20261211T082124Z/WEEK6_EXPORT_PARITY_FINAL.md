# Export parity · V5

M0 SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`. The 48 reference inputs share tensor SHA-256 `7a83a3ab97eb22f1a94bad07eb636e64ba7aef980399ee677a0015b10898abb7`. The receipt binds each source video, checkpoint, ONNX/IR artifact and input shape. Preprocessing is letterbox 640 square with 114 padding, BGR→RGB, NCHW FP32 normalized by 255. Postprocessing uses the smoke/fire class mapping, class-wise NMS with confidence 0.35 and IoU 0.70, and at most 25 detections. [Fresh CPU export and parity receipt](raw/export.json)

| Backend | Batch | Status | Actual provider or device | Frames and detections matched | Minimum IoU |
|---|---|---|---|---|---|
| ONNX Runtime CPU FP32 | 1, 4 | PASS | CPUExecutionProvider | 48/48 and 42/42 for each | 0.999997 |
| OpenVINO CPU FP32 | 1, 4 | PASS | CPU | 48/48 and 42/42 for each | 0.999997 |
| ONNX Runtime CUDA EP | 1, 4 | BLOCKED_ENVIRONMENT | CPU package only usable | | |
| OpenVINO GPU | | BLOCKED_ENVIRONMENT | Only CPU enumerated | | |
| TensorRT FP16 | | BLOCKED_ENVIRONMENT | TensorRT module and trtexec absent | | |

Maximum FP32 raw coordinate delta was 0.002350 for ORT CPU and 0.004578 for OpenVINO CPU. Maximum raw score delta was 0.000005663 and 0.000008733, respectively.

The driver reports RTX 4050 Laptop with driver 617.42. PyTorch 2.5.1+cu121 loaded CUDA 12.1 and cuDNN 9.1.0. The vendored CPU package enumerated Azure and CPU providers. The ORT CUDA 12 build of the 1.20 series is compatible with CUDA 12 and cuDNN 9. The proposed GPU runtime used an isolated scratch target. PyPI offered no matching 1.20.1 Windows wheel. The attempted compatible 1.20.2 download stalled at zero bytes and was cancelled. The subsequent bounded direct download was declined. CUDA parity could not run. The [prepared CUDA probe](check_ort_cuda.py) requires strict provider assignment and checks executed node providers before reporting parity. [Host probe](raw/gpu_environment.log) · [ORT CUDA requirements](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html)


