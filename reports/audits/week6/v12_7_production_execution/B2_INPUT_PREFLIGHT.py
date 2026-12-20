import json
from collections import Counter
from pathlib import Path
import csv
import torch
from torchvision.models import MobileNet_V3_Small_Weights
from baselines.train_b2 import validate_b2_input
from baselines.baseline_b2_mobilenet import MobileNetV3FireClassifier
from src.scientific_gate_scope import digest_file

dataset = Path(".tools/datasets/dfire_clean_v1").resolve(strict=True)
manifest = Path("reports/audits/week6/v11_1_scientific_closure_20261219/DFIRE_CLEAN_V1_MANIFEST_PREVIEW.csv")
url = MobileNet_V3_Small_Weights.DEFAULT.url
name = url.rsplit("/",1)[-1]
initial = Path(torch.hub.get_dir()) / "checkpoints" / name
manifest_hash = digest_file(manifest)
assert manifest_hash == "c246458a7bf274b1c55ba06f578ef2125009e66d688b604e3f384045286ab3c2"
weights_hash = digest_file(initial)
assert weights_hash.startswith(name.split("-")[-1].split(".")[0])
validate_b2_input(dataset,manifest)
counts = Counter()
with manifest.open(encoding="utf-8-sig",newline="") as stream:
    for row in csv.DictReader(stream):
        if row["original_split"] in ("train","val"):
            counts[row["original_split"]] += 1
assert counts == {"train":9037,"val":1793}
torch.set_num_threads(2)
model=MobileNetV3FireClassifier(num_classes=2,pretrained=False)
state=torch.load(initial,map_location="cpu",weights_only=True)
missing,unexpected=model.backbone.load_state_dict({k:v for k,v in state.items() if k.startswith("features.")},strict=False)
assert not unexpected and all(name.startswith("classifier.") for name in missing)
model.eval()
with torch.inference_mode():
    shape=list(model(torch.zeros(1,3,224,224)).shape)
assert shape==[1,2]
print(json.dumps(dict(status="B2_INPUT_PREFLIGHT_PASS",dataset=str(dataset),manifest=str(manifest),
  manifest_sha256=manifest_hash,checked_images=dict(counts),test_files_opened=0,
  initial_weights_filename=name,initial_weights_origin=url,initial_weights_sha256=weights_hash,
  initial_weights_source="TORCHVISION_LOCAL_CACHE",feature_weights_loaded=True,synthetic_output_shape=shape,
  config_candidate=dict(model="MobileNetV3-Small",seed=42,epochs=15,batch=32,learning_rate=0.001,device="cpu",input_size=224),
  production_training="NOT_RUN_PENDING_PERMIT"),indent=2))
