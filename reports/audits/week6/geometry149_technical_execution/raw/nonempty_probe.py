"""Compare pinned exports with native CPU/GPU on an independent image fixture."""
import hashlib
import json
import os
from pathlib import Path
import sys

import cv2
import numpy as np
import onnx
import onnxruntime as ort
import openvino as ov
import torch
from ultralytics import YOLO

from scripts.week6.run_export_parity_and_bench import _compare_outputs, _decode_yolo_nms, _letterbox


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def details(reference, candidates):
    comparison = _compare_outputs(reference, candidates)
    sample, coord, error = max(
        ((i, np.unravel_index(np.abs(r[:, :4] - c[:, :4]).argmax(), r[:, :4].shape),
          float(np.max(np.abs(r[:, :4] - c[:, :4])))) for i,(r,c) in enumerate(zip(reference,candidates))),
        key=lambda entry: entry[2],
    )
    return {**comparison, "worst_coordinate": {"fixture_index": sample, "axis": int(coord[1]), "anchor": int(coord[2]),
            "reference": float(reference[sample][coord]), "candidate": float(candidates[sample][coord]), "abs_delta": error},
            "nms": [_decode_yolo_nms(x).tolist() for x in candidates]}


def main(scratch, output):
    root = Path.cwd()
    source = scratch / "flames-closeup.jpg"
    picture = cv2.imread(str(source))
    assert picture is not None
    inputs = [_letterbox(frame) for frame in (picture, np.ascontiguousarray(picture[:, ::-1]))]
    export_folder = Path(os.environ["TEMP"]) / "firewatch-week6-v3-20261216-ov-baseline"
    manifest = json.loads((root/"reports/audits/week6/final_blocker_closure_v3_20261216T155930Z/EXPORT_MANIFEST.json").read_text())
    pins = manifest["runs"]["week6-v3-20261216-ov-baseline"]
    ckpt = root / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
    assert sha(ckpt)==pins["checkpoint_sha256"]
    onnx_pin, ir_pin = (pins["artifacts"][key] for key in ("onnx_fp32_b1", "openvino_fp32_b1"))
    onnx_path, xml = export_folder/onnx_pin["path"], export_folder/ir_pin["xml_path"]
    binary = xml.with_suffix(".bin")
    assert (sha(onnx_path),sha(xml),sha(binary))==(onnx_pin["sha256"],ir_pin["xml_sha256"],ir_pin["bin_sha256"])
    graph = onnx.load(onnx_path)
    onnx.checker.check_model(graph)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    cpu = ort.InferenceSession(str(onnx_path),sess_options=options,providers=["CPUExecutionProvider"])
    cpu.disable_fallback()
    assert cpu.get_providers()==["CPUExecutionProvider"]
    assert cpu.get_inputs()[0].shape==[1,3,640,640] and cpu.get_outputs()[0].shape==[1,6,8400]
    core = ov.Core()
    ir = core.read_model(xml)
    assert list(ir.input().shape)==[1,3,640,640]
    index, = [i for i,port in enumerate(ir.outputs) if list(port.shape)==[1,6,8400]]
    compiled = core.compile_model(ir,"CPU",{"INFERENCE_PRECISION_HINT":ov.Type.f32,"INFERENCE_NUM_THREADS":1})
    assert list(compiled.get_property("EXECUTION_DEVICES"))==["CPU"]
    torch.set_num_threads(1)
    yolo = YOLO(str(ckpt))
    model = yolo.model.eval().float()
    assert yolo.names=={0:"smoke",1:"fire"}

    def torch_outputs(device):
        model.to(device)
        with torch.inference_mode():
            result = [model(torch.from_numpy(frame).to(device)) for frame in inputs]
            return [(raw[0] if isinstance(raw,(list,tuple)) else raw).cpu().numpy() for raw in result]

    reference = torch_outputs("cpu")
    cpu_arr = [cpu.run(None,{cpu.get_inputs()[0].name:frame})[0] for frame in inputs]
    ov_arr = [compiled([frame])[compiled.output(index)].copy() for frame in inputs]
    receipt={"fixture":"Justin Smith / Wikimedia Commons, CC BY-SA 3.0 (original and horizontal flip)",
             "source_url":"https://commons.wikimedia.org/wiki/File:Flames,_closeup.jpg","fixture_sha256":sha(source),
             "inputs_sha256":hashlib.sha256(b"".join(x.tobytes() for x in inputs)).hexdigest(),
             "checkpoint_sha256":sha(ckpt),"onnx_sha256":sha(onnx_path),"openvino_xml_sha256":sha(xml),"openvino_bin_sha256":sha(binary),
             "shapes":{"input":[1,3,640,640],"detection":[1,6,8400]},"class_mapping":yolo.names,
             "reference_provider":"PyTorch CPU FP32","coordinate_bound":.01,"score_bound":.001,"nms_iou_match_floor":.99,
             "nms_confidence":.35,"nms_suppression_iou":.70,"versions":{"torch":torch.__version__,"ort":ort.__version__,"ov":ov.__version__},
             "reference_nms":[_decode_yolo_nms(x).tolist() for x in reference],
             "ort_cpu":{"providers":cpu.get_providers(),**details(reference,cpu_arr)},
             "openvino_cpu":{"providers":list(compiled.get_property("EXECUTION_DEVICES")),**details(reference,ov_arr)},
             "ort_available_providers":ort.get_available_providers()}
    if torch.cuda.is_available():
        for enabled in (True,False):
            torch.backends.cuda.matmul.allow_tf32 = enabled
            torch.backends.cudnn.allow_tf32 = enabled
            output_cuda = torch_outputs("cuda:0")
            receipt[f"pytorch_cuda_tf32_{enabled}"]={"provider":torch.cuda.get_device_name(0),
                                                       "tf32":enabled,**details(reference,output_cuda)}
    output.write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k: {field:v[field] for field in ("reference_detections","fully_matched_frames","coord_max_abs_diff","parity_pass_fp32")}
                      for k,v in receipt.items() if isinstance(v,dict) and "parity_pass_fp32" in v},indent=2))
    return 0 if receipt["ort_cpu"]["reference_detections"] and all(receipt[k]["parity_pass_fp32"] for k in ("ort_cpu","openvino_cpu")) else 1


if __name__=="__main__":
    raise SystemExit(main(*map(Path,sys.argv[1:])))
