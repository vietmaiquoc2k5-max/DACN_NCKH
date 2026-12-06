import json,tempfile,unittest
from pathlib import Path
from PIL import Image
from unittest.mock import patch
from scripts.week6.prepare_model_inputs import prepare, sha

def prepare_in_test_workspace(manifest, receipt, protocol, root, output):
    # Keep the guard's protected-root rule intact while isolating its test root
    # from the repository workspace selected by conftest.py.
    with patch.dict("os.environ", {"FIREWATCH_RESEARCH_ROOT": str(root)}):
        return prepare(manifest, receipt, protocol, root, output)

class ModelInputs(unittest.TestCase):
    def test_synthetic_pending_rejected_approved_generates_train_val_without_test(self):
        with tempfile.TemporaryDirectory(prefix="SYNTHETIC_MODEL_") as t:
            p=Path(t)
            rows=[]
            for split in ("train","val"):
                i=p/"images"/split/"frame.jpg"
                i.parent.mkdir(parents=True)
                Image.new("RGB",(16,16),(40 if split=="train" else 90,20,10)).save(i)
                l=p/"labels"/split/"frame.txt"
                l.parent.mkdir(parents=True)
                l.write_text("1 0.5 0.5 0.25 0.25")
                rows.append(dict(split=split,image=i.relative_to(p).as_posix(),label=l.relative_to(p).as_posix(),image_sha256=sha(i),label_sha256=sha(l),pixel_sha256=sha(i),source_group=split,scene_group=split,width=16,height=16))
            rows.append(dict(split="test",image="must_not_exist",label="must_not_exist"))
            manifest=p/"manifest.json";receipt=p/"approved.json";output=p.parent/(p.name+"_prepared")
            protocol=p/"protocol.json";protocol.write_text("{}")
            manifest.write_text(json.dumps(dict(status="CANDIDATE_PENDING_APPROVAL",candidates=rows)))
            approval=dict(approval_status="APPROVED",dataset_sha256=sha(manifest),approval_reference="SYNTHETIC",allowed_scope=["train","val"],protocol_sha256=sha(protocol))
            receipt.write_text(json.dumps(approval))
            with self.assertRaises(ValueError):prepare_in_test_workspace(manifest,receipt,protocol,p,output)
            self.assertFalse(output.exists())
            manifest.write_text(json.dumps(dict(status="APPROVED_RELEASE",candidates=rows)))
            approval["dataset_sha256"]=sha(manifest);receipt.write_text(json.dumps(approval))
            protocol.write_text("{bad}")
            with self.assertRaises(ValueError):prepare_in_test_workspace(manifest,receipt,protocol,p,output)
            protocol.write_text("{}")
            protected_root=p/"protected-research"
            protected_root.mkdir()
            with patch.dict("os.environ", {"FIREWATCH_RESEARCH_ROOT": str(protected_root)}):
                forbidden=protected_root/"forbidden"
                with self.assertRaisesRegex(ValueError,"outside protected research workspace"):
                    prepare(manifest,receipt,protocol,p,forbidden)
                self.assertFalse(forbidden.exists())
            prepare_in_test_workspace(manifest,receipt,protocol,p,output)
            self.assertFalse((output/"test.txt").exists())
            coco=json.loads((output/"train_coco.json").read_text())
            self.assertEqual(coco["annotations"][0]["bbox"],[6.,6.,4.,4.])
            self.assertEqual(coco["annotations"][0]["category_id"],1)
            self.assertEqual([v["id"] for v in coco["categories"]],[0,1])
            from ultralytics.data.utils import img2label_paths
            generated=Path((output/"train.txt").read_text(encoding="utf-8").strip())
            self.assertEqual(Path(img2label_paths([str(generated)])[0]),p/rows[0]["label"])
            displaced=p/"alternative.txt"
            displaced.write_bytes((p/rows[0]["label"]).read_bytes())
            rows[0]["label"]=displaced.name
            manifest.write_text(json.dumps(dict(status="APPROVED_RELEASE",candidates=rows)))
            approval["dataset_sha256"]=sha(manifest)
            receipt.write_text(json.dumps(approval))
            bad_output=p.parent/(p.name+"_bad")
            with self.assertRaisesRegex(ValueError,"image-to-label mapping"):
                prepare_in_test_workspace(manifest,receipt,protocol,p,bad_output)
            self.assertFalse(bad_output.exists())
if __name__=="__main__":unittest.main(verbosity=2)
