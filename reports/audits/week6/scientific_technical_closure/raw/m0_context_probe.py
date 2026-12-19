"""Prepare source-only context clips for review-ready M0 cases, locally."""
import csv,hashlib,json,subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from ground_truth_studio.config import Settings, confined

s=Settings.load()
out=Path(sys.argv[1])
with (out.parent/"ERROR_CATALOG_REVIEW_QUEUE.csv").open(encoding="utf-8",newline="") as stream:
    rows=list(csv.DictReader(stream))
selected=[r for r in rows if r["review_readiness"]=="PENDING_REVIEW"]
private=Path(tempfile.mkdtemp(prefix="firewatch-m0-blind-context-"))
def prepare(row):
    window_start=max(0.0,float(row["archived_pts_seconds"])-5)
    source=confined(s.repo,row["source_path"])
    clip=private/(row["case_id"]+".mp4")
    flags=[s.ffmpeg,"-nostdin","-v","error","-xerror","-threads","2","-ss",f"{window_start:.6f}",
           "-i",str(source),"-map","0:v:0","-an","-t","10","-vf","scale=640:-2",
           "-c:v","libx264","-threads","2","-preset","ultrafast","-pix_fmt","yuv420p",str(clip)]
    try:
        p=subprocess.run(flags,capture_output=True,timeout=60,check=False)
        valid=p.returncode==0 and not p.stderr and clip.is_file() and clip.stat().st_size>0
    except subprocess.TimeoutExpired:
        valid=False
        p=None
    return {"case_id":row["case_id"],"source_sha256":row["source_sha256"],"context_seek_seconds":window_start,
            "requested_context_seconds":10,"exit_code":p.returncode if p else None,
            "clip_file":clip.name if valid else None,"clip_sha256":hashlib.sha256(clip.read_bytes()).hexdigest() if valid else None,
            "scope":"LOCAL_BLIND_CONTEXT_ONLY_NO_PREDICTION_OVERLAY",
            "stderr_sha256":hashlib.sha256(p.stderr).hexdigest() if p else None}
with ThreadPoolExecutor(max_workers=3) as pool:
    clips=list(pool.map(prepare,selected))
(out/"M0_BLIND_CONTEXT_RECEIPT.json").write_text(json.dumps(clips,indent=2)+"\n",encoding="utf-8")
print("Private clip folder:",private)
print(f"Ready {sum(c['clip_file'] is not None for c in clips)}/{len(clips)} local candidate context clips.")
