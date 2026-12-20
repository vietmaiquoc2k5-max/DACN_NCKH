import hashlib

import pytest

from scripts.week6.controlled_remediation_v9 import (
    assert_isolation, csv_file, digest, exact_plan, json_file, label_counts,
    materialize, near_groups, replay_candidate,
)
from scripts.week6.intake_negative_candidate_v9 import classify_candidate


def sample(root, split, key, content, label=b"0 0.5 0.5 0.2 0.2\n"):
    image = f"{split}/images/{key}.jpg"
    annotation = f"{split}/labels/{key}.txt"
    for path, data in ((image, content), (annotation, label)):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return {"split":split, "path":image, "resolved_path":image, "annotation":annotation,"bytes":len(content),
            "raw_sha256":digest(root/image), "pixel_sha256":hashlib.sha256(b"image"+content).hexdigest(),
            "annotation_sha256":digest(root/annotation), "normalized_annotation_sha256":digest(root/annotation)}


def test_exact_plan_respects_mirror_and_keep_test(tmp_path):
    train = sample(tmp_path,"train","a",b"a")
    val = sample(tmp_path,"val","a",b"a")
    test = sample(tmp_path,"test","a",b"a")
    mirror = {val["path"]:(val["raw_sha256"],val["annotation_sha256"])}
    with pytest.raises(ValueError,match="Cross-split"):
        assert_isolation([train,val])
    kept, removed, groups = exact_plan([train,val],mirror)
    assert [r["path"] for r in kept] == [val["path"]]
    assert removed[0]["path"] == train["path"]
    assert groups[0]["reason"] == "AUTHOR_LINKED_MIRROR_BYTE_MATCH"
    assert exact_plan([val,train],mirror) == (kept,removed,groups)
    kept, removed, groups = exact_plan([train,val,test],mirror)
    assert [r["path"] for r in kept] == [test["path"]]
    assert len(removed) == 2


def test_near_group_remains_unresolved_and_deduplicates_edges(tmp_path):
    a,b,c = [sample(tmp_path,s,k,k.encode()) for s,k in (("train","a"),("val","b"),("test","c"))]
    rows={r["path"]:r for r in (a,b,c)}
    edge=lambda p,q:{"path_a":p["path"],"path_b":q["path"]}
    groups, members=near_groups([edge(a,b),edge(b,a),edge(b,c)],rows)
    assert len(groups) == 1 and len(members) == 3
    assert groups[0]["unique_edges"] == 2 and groups[0]["resolution"] == "UNRESOLVED"


def test_replay_filters_train_bytes_pixels_and_group_and_is_deterministic(tmp_path):
    rows = [sample(tmp_path,s,k,d) for s,k,d in (
        ("train","a",b"a"),("val","a",b"a"),("train","b",b"b"),("test","b-alt",b"other"),
        ("train","c",b"c"),("train","d",b"d"),("train","e",b"e"))]
    rows[3]["pixel_sha256"] = rows[2]["pixel_sha256"]
    retained, _, _ = exact_plan(rows,{})
    legacy = ["datasets/dfire/"+r["path"] for r in rows if r["split"]=="train"]
    unresolved = {rows[4]["pixel_sha256"]:"GROUP"}
    audit, picked, target = replay_candidate(legacy,rows,retained,unresolved,5,42)
    assert target == len(picked) == 2
    assert [r["disposition"] for r in audit[:3]] == [
        "HOLDOUT_EXACT_MATCH","HOLDOUT_PIXEL_MATCH","UNRESOLVED_SOURCE_GROUP"]
    assert replay_candidate(legacy[::-1],rows,retained,unresolved,5,42)[1] == picked


@pytest.mark.parametrize("raw",[b"2 .5 .5 .1 .1", b"0 .05 .5 .2 .2", b"0 .5 .5 0 .1", b"0 nan 0 1 1", b"0 1/2 .5 .1 .1"])
def test_invalid_labels(raw):
    with pytest.raises(ValueError):
        label_counts(raw)


def test_materialize_approval_hash_publish_fingerprint_and_preservation(tmp_path):
    root=tmp_path/"source"
    original=[sample(root,s,s,s.encode()) for s in ("train","val","test")]
    retained, excluded, _=exact_plan(original,{})
    plan=tmp_path/"plan"
    plan.mkdir()
    receipt=plan/"DFIRE_CLEAN_V1_BUILD_RECEIPT.json"
    good_manifest=plan/"DFIRE_CANDIDATE_RETAINED_MANIFEST.csv"
    csv_file(good_manifest,retained[0].keys(),retained)
    csv_file(plan/"DFIRE_CANDIDATE_EXCLUDED_MANIFEST.csv",retained[0].keys(),excluded)
    csv_file(plan/"DFIRE_NEAR_DUPLICATE_GROUPS.csv",["group_id"],[])
    json_file(receipt,{"artifact_sha256":{p.name:digest(p) for p in plan.iterdir()}})
    destination=tmp_path/"candidate"
    with pytest.raises(PermissionError):
        materialize(root,destination,plan)
    with pytest.raises(ValueError,match="outside"):
        materialize(root,root/"candidate",plan,digest(receipt))
    materialize(root,destination,plan,digest(receipt))
    with pytest.raises(FileExistsError):
        materialize(root,destination,plan,digest(receipt))
    assert (destination/"images/test/test.jpg").read_bytes()==b"test"
    assert (destination/"labels/test/test.txt").read_bytes()==(root/"test/labels/test.txt").read_bytes()
    assert "0: smoke" in (destination/"data.yaml").read_text(encoding="utf-8")
    assert digest(root/"test/images/test.jpg")==original[2]["raw_sha256"]
    assert digest(destination/"split_manifest.csv")==digest(good_manifest)
    second=tmp_path/"second"
    (root/"train/images/train.jpg").write_bytes(b"mutation")
    with pytest.raises(ValueError,match="Image SHA"):
        materialize(root,second,plan,digest(receipt))
    assert not second.exists()


@pytest.mark.parametrize("split",["train","test","val"])
def test_intake_duplicate_source_groups_and_zero_official_exposure(split):
    metadata={"acquisition_reference":"fixture-a", "source_group":"camera", "rights_reference":"fixture-rights",
              "acquired_on":"2026-12-18"}
    known=[{"source_group":"camera","sha256":"different-encoding","split":split}]
    result=classify_candidate(metadata,"new-digest",known,"NORMAL_EOF")
    assert result["status"]=="QUARANTINED"
    assert result["candidate_id"]=="HELDOUT_new-digest" and result["official_admissible_seconds"]==0
    assert ("DUPLICATE_SOURCE" if split=="val" else "TRAIN_TEST_OVERLAP") in result["blockers"]


def test_intake_requires_rights_registry_and_eof():
    assert classify_candidate({},"sha",[],"UNKNOWN_EOF")["blockers"] == [
        "MISSING_ACQUISITION_REFERENCE","MISSING_OR_INVALID_ACQUISITION_DATE","MISSING_RIGHTS_REFERENCE",
        "MISSING_SOURCE_GROUP","SOURCE_REGISTRY_INCOMPLETE","STRICT_EOF_NOT_VERIFIED"]
    metadata={"acquisition_reference":"fixture-a", "source_group":"new-camera", "rights_reference":"fixture-rights",
              "acquired_on":"2026-12-18"}
    result=classify_candidate(metadata,"sha",[{"source_group":"known","sha256":"other","split":"train"}],"NORMAL_EOF")
    assert result["status"]=="PENDING_SOURCE_APPROVAL" and result["official_admissible_seconds"]==0


def test_utf8_round_trip(tmp_path):
    sample = "Phê duyệt nguồn và giữ nguyên dữ liệu"
    output=tmp_path/"receipt.json"
    json_file(output,{"status":sample})
    manifest=tmp_path/"status.csv"
    csv_file(manifest,["status"],[{"status":sample}])
    for p in (output,manifest):
        assert sample in p.read_bytes().decode("utf-8")
        assert b"\r" not in p.read_bytes()
