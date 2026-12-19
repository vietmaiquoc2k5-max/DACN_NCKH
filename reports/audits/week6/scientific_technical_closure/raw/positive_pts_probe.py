"""Verify frame ordinals against elapsed native PTS on the pinned AVI sources."""
import csv,json,subprocess
from collect_readonly_evidence import OUT,ROOT,SETTINGS,confined,dump,sha,video_preflight

proofs={}
heads,history,_,_,_=video_preflight(proofs)
head_ids={r["id"] for r in heads}
sources={}
for row in json.loads((OUT/"raw/POSITIVE_SOURCE_PROBE.json").read_text(encoding="utf-8")):
    if row["encoding"]!="AVI":
        continue
    path=confined(ROOT,row["relative_path"])
    assert sha(path)==row["sha256"]
    command=[SETTINGS.ffprobe,"-v","error","-select_streams","v:0","-show_entries","frame=best_effort_timestamp_time",
             "-of","json",str(path)]
    process=subprocess.run(command,capture_output=True,timeout=90,check=False)
    assert process.returncode==0 and not process.stderr
    frames=json.loads(process.stdout)["frames"]
    pts=[float(x["best_effort_timestamp_time"]) for x in frames]
    assert len(pts)>1 and all(a<b for a,b in zip(pts,pts[1:])) and sha(path)==row["sha256"]
    sources[row["video_id"]]=(row["sha256"],pts)
with (OUT/"POSITIVE_GT_BLOCKERS.csv").open(encoding="utf-8",newline="") as stream:
    cases=list(csv.DictReader(stream))
out=[]
for case in cases:
    video=case["video_id"]
    label=case["event_id"].rsplit("_",1)[-1]
    digest,pts=sources[video]
    matched=[]
    for record in history:
        if record["video_id"]!=video or record["source"].get("source_sha256")!=digest:
            continue
        for event in record["payload"].get("events",[]):
            if event["label"]!=label:
                continue
            a,b=event["frame_start"],event["frame_end"]
            ok=type(a) is int and type(b) is int and 0<=a<b<len(pts)
            if ok:
                ok=all(abs(float(event[field])-(pts[index]-pts[0]))<=0.000001
                       for field,index in (("start_sec",a),("end_sec",b)))
            matched.append({"revision":record["revision"],"is_current_head":record["id"] in head_ids,
                            "source_pts_provenance":event.get("timestamp_provenance")=="SOURCE_PTS",
                            "frame_ordinals_and_elapsed_native_pts_match":ok})
    out.append({"event_id":case["event_id"],"video_id":video,"source_sha256":digest,
                "native_pts_frames":len(pts),"candidate_review_checks":matched})
dump("raw/POSITIVE_PTS_READBACK.json",{"events":out,"read_only_snapshot":proofs})
for case in out:
    print(case["event_id"],case["candidate_review_checks"])
