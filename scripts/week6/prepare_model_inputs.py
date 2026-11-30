"""Prepare authorized Train/Val metadata only. Never trains or reads Test labels."""
import argparse, hashlib, json, math, os
from pathlib import Path
from PIL import Image

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def prepare(path, approval, protocol, root, output):
    doc=json.loads(path.read_text(encoding="utf-8"))
    ticket=json.loads(approval.read_text(encoding="utf-8"))
    if doc.get("status")!="APPROVED_RELEASE" or ticket.get("approval_status")!="APPROVED":
        raise ValueError("A separately controlled approved release and protocol receipt are required.")
    if ticket.get("dataset_sha256")!=sha(path) or not ticket.get("approval_reference"):
        raise ValueError("Approval receipt does not bind this dataset.")
    if ticket.get("allowed_scope")!=["train","val"] or ticket.get("protocol_sha256")!=sha(protocol):
        raise ValueError("Only the signed Train/Val technical preparation scope is supported.")
    root=root.resolve(strict=True)
    if output.resolve().is_relative_to(Path(os.environ.get("FIREWATCH_RESEARCH_ROOT",Path(__file__).resolve().parents[2])).resolve()):
        raise ValueError("Output must stay outside protected research workspace")
    outputs={}
    seen={k:{} for k in ("image_sha256","pixel_sha256","source_group","scene_group")}
    accepted=[r for r in doc["candidates"] if r["split"] in {"train","val"}]
    for row in accepted:
        for field,idx in seen.items():
            val=row.get(field)
            if not val or (val in idx and idx[val]!=row["split"]):
                raise ValueError("Missing provenance or cross-split collision")
            idx[val]=row["split"]
    for split in ("train","val"):
        coco=dict(images=[],annotations=[],categories=[dict(id=i,name=x) for i,x in enumerate(("smoke","fire"))])
        images=[]
        for imgid,row in enumerate((x for x in accepted if x["split"]==split),1):
            image=(root/row["image"]).resolve(strict=True)
            label=(root/row["label"]).resolve(strict=True)
            if not image.is_relative_to(root) or not label.is_relative_to(root):
                raise ValueError("Asset outside approved root")
            image_parts=list(image.parts)
            if "images" in image_parts:
                last=len(image_parts)-1-image_parts[::-1].index("images")
                image_parts[last]="labels"
            expected_label=Path(*image_parts).with_suffix(".txt")
            if expected_label.resolve()!=label:
                raise ValueError("Approved label path differs from Ultralytics image-to-label mapping")
            if sha(image)!=row["image_sha256"] or sha(label)!=row["label_sha256"]:
                raise ValueError("Dataset changed after approval")
            w,h=int(row["width"]),int(row["height"])
            with Image.open(image) as decoded:
                if decoded.size!=(w,h):
                    raise ValueError("Image geometry disagrees with the approved manifest")
                decoded.verify()
            coco["images"].append(dict(id=imgid,file_name=image.relative_to(root).as_posix(),width=w,height=h))
            # Ultralytics uses the platform path separator when mapping image
            # paths to labels, so keep native separators in its list files.
            images.append(str(image))
            for entry in label.read_text(encoding="utf-8-sig").splitlines():
                if not entry.strip():continue
                k,*coords=entry.split()
                x,y,d,e=map(float,coords)
                if k not in {"0","1"} or not all(math.isfinite(v) for v in (x,y,d,e)) or min(x-d/2,y-e/2)<0 or max(x+d/2,y+e/2)>1 or min(d,e)<=0:
                    raise ValueError("Invalid box")
                coco["annotations"].append(dict(id=len(coco["annotations"])+1,image_id=imgid,category_id=int(k),
                   bbox=[(x-d/2)*w,(y-e/2)*h,d*w,e*h],area=d*e*w*h,iscrowd=0))
        if not images:raise ValueError("Missing Train or Val.")
        outputs[split]=(coco,"\n".join(images)+"\n")
    output.mkdir(exist_ok=False)
    for split,(coco,images) in outputs.items():
        (output/f"{split}_coco.json").write_text(json.dumps(coco,ensure_ascii=False),encoding="utf8")
        (output/f"{split}.txt").write_text(images,encoding="utf8")
    (output/"train_val.yaml").write_text("train: "+json.dumps((output/"train.txt").resolve().as_posix())+"\nval: "+json.dumps((output/"val.txt").resolve().as_posix())+"\nnames:\n  0: smoke\n  1: fire\n",encoding="utf8")
    receipt={p.name:sha(p) for p in output.iterdir()}
    (output/"inputs_receipt.json").write_text(json.dumps(dict(scope="train,val only",dataset_sha256=sha(path),approval_receipt_sha256=sha(approval),files=receipt),indent=2),encoding="utf8")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for a in ("manifest","approval","protocol","root","output"):parser.add_argument(a,type=Path)
    a=parser.parse_args()
    prepare(a.manifest,a.approval,a.protocol,a.root,a.output)
