import csv,hashlib,json,os,sqlite3,sys
from collections import Counter
from pathlib import Path
from contextlib import closing
from types import SimpleNamespace
from ground_truth_studio.config import Settings
from ground_truth_studio.dfire_review import DFireReview, ROUNDING

out=Path(sys.argv[1])
s=Settings.load()
run=Path(Path(os.environ["TEMP"],"firewatch-v925-pointer.txt").read_text().strip())
prior=run/"dfire_bbox_review.sqlite3"
live=s.private/prior.name
def read(path):
    sidecars=[Path(str(path)+suffix) for suffix in ("-wal","-shm","-journal")]
    assert not any(p.exists() for p in sidecars)
    before=hashlib.sha256(path.read_bytes()).hexdigest()
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        rows=set(db.execute("SELECT case_id,reviewer,revision,decision,payload,created_at FROM decisions"))
    assert not any(p.exists() for p in sidecars) and hashlib.sha256(path.read_bytes()).hexdigest()==before
    return before,rows
previous,baseline=read(prior)
current,now=read(live)
proof=json.loads((out/"raw/DATASET_READONLY_RECEIPT.json").read_text(encoding="utf-8"))["review_stores"][live.name]
assert previous=="f7de9449a62db13a01354d79b5edc882035d5083ad29fafc56218ce6ad877f6f"
assert len(baseline)==141 and baseline<=now
confirmed_batch=[r for r in baseline if json.loads(r[4]).get("rounding_batch",{}).get("size")==53]
assert len(confirmed_batch)==53 and set(confirmed_batch)<=now
reviewer,={r[1] for r in confirmed_batch}
service=DFireReview(SimpleNamespace(settings=s))
latest={r[0]:r for r in sorted(now,key=lambda r:r[2]) if r[1]==reviewer and service.cases[r[0]]["bucket"]==ROUNDING}
queue_file=out/"BBOX_HUMAN_REVIEW_QUEUE.csv"
with queue_file.open(encoding="utf-8",newline="") as stream:
    old_queue=list(csv.DictReader(stream))
by_path={r["image"]:r for r in old_queue}
geometry=[r for r in old_queue if r["group"]=="GEOMETRY_149"]
rounding=[]
counts=Counter()
for case,pin in sorted(service.cases.items()):
    if pin["bucket"]!=ROUNDING:
        continue
    head=latest.get(case)
    state=head[3] if head else "PENDING"
    counts[state]+=1
    if state in {"CONFIRM","REJECT"}:
        continue
    rel=f"datasets/dfire/{case}"
    prior_entry=by_path.get(rel,{})
    payload=json.loads(head[4]) if head else None
    pins_match=payload is None or (payload["source_image_sha256"],payload["source_label_sha256"])==(pin["raw_sha256"],pin["annotation_sha256"])
    rounding.append({"group":"ROUNDING_95","image":rel,"state":state,"revision":head[2] if head else 0,
                     "source_sha256":pin["raw_sha256"],"coordinate_proposal_sha256":prior_entry.get("coordinate_proposal_sha256",""),
                     "preview_file":"","preview_sha256":"","action":"REVIEW_CONTENT_REUSE_STORED_GEOMETRY" if pins_match else "SOURCE_HOLD"})
with queue_file.open("w",encoding="utf-8",newline="") as stream:
    writer=csv.DictWriter(stream,fieldnames=list(old_queue[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rounding+geometry)
result={"baseline_count":len(baseline),"preserved":len(baseline),"current":len(now),"new_since_baseline":len(now-baseline),
        "earlier_closure_snapshot_sha256":proof["sha256"],"final_snapshot_sha256":current,
        "concurrent_progress_detected":proof["sha256"]!=current,"rounding_state":dict(counts),"remaining_queue":len(rounding),
        "baseline_batch_approvals_preserved":len(confirmed_batch),"read_only":True}
(out/"raw/BBOX_PRESERVATION_DELTA.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
lead=json.loads((out/"raw/PUBLIC_LEAD_RECEIPT.json").read_text(encoding="utf-8"))
pool=[
    ("PUBLIC_LEAD_STREET_TRAFFIC","PUBLIC_CLIP","traffic/day",lead["source_url"],"CC BY 3.0",35.004,lead["source_sha256"],lead["decode_status"],"Exact negative-ledger hashes distinct; physical overlap, license scope and privacy still to review"),
    ("PUBLIC_LEAD_ROAD_COBBLESTONE","METADATA_LEAD","traffic/day","https://commons.wikimedia.org/wiki/File:Road_traffic_%E2%80%93_cobblestone_road.webm","CC BY 3.0 listed",106,"","NOT_RUN","Review title, author, media bytes and rights before download/import"),
    ("PUBLIC_LEAD_CLOUDS_ORNANS","METADATA_LEAD","cloud stress fixture","https://commons.wikimedia.org/wiki/File:Clouds_Time_Lapse.webm","CC BY-SA 2.0 listed",20,"","NOT_RUN","Time lapse; use as a stress lead only, not continuous camera exposure"),
]
groups=[("day traffic",60,2),("night vehicles",60,2),("reflections/LED",45,1),("fog/dust/weather",60,2),
        ("sunset/sunrise",45,1),("industrial/indoor",60,2),("ordinary camera",60,3)]
plan=[(f"LOCAL_ACQUISITION_{i:02}","PROPOSED_CAPTURE",name,"","written approval required",mins*60,"","NOT_ACQUIRED",
       f"{slots} proposed sessions; distinct physical groups; no allocation to frozen cohorts") for i,(name,mins,slots) in enumerate(groups,1)]
with (out/"EXPOSURE_CLOSURE_PLAN.csv").open("w",encoding="utf-8",newline="") as stream:
    writer=csv.writer(stream,lineterminator="\n")
    writer.writerow(("candidate_id","scope","scene","source_url","rights_evidence","target_or_header_seconds","source_sha256",
                     "decode_status","admissible_seconds","condition_before_consideration"))
    for id,scope,scene,url,rights,seconds,sha,decode,note in pool+plan:
        writer.writerow((id,scope,scene,url,rights,seconds,sha,decode,0,note))
print(json.dumps(result))
