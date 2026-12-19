"""Resolve fresh decode evidence only for four previously unresolved negatives."""
import csv,json,tempfile,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from ground_truth_studio.config import Settings
from src.video_audit_v2 import audit_video

settings=Settings.load()
assert settings.ffmpeg and settings.ffprobe
source=settings.repo/"reports/audits/week6/controlled_remediation_v9_20261218T085833Z/NEGATIVE_EXPOSURE_LEDGER.csv"
with source.open(encoding="utf-8-sig",newline="") as stream:
    rows={r["video_id"]:r for r in csv.DictReader(stream)}
targets=["VN_NEG_44","VN_NEG_45","VN_NEG_47","VN_NEG_49"]
dest=Path(tempfile.mkdtemp(prefix="firewatch-closure-eof-"))
def run(video):
    entry={"video_id":video,"relative_path":f"datasets/negative_videos/{video}.mp4","sha256":rows[video]["current_sha256"]}
    try:
        result=audit_video(entry,settings.repo,dest/video,settings.ffmpeg,settings.ffprobe,timeout=300)
    except (ValueError,OSError) as error:
        return {"video_id":video,"decode_status":"NOT_VERIFIED","reason_code":type(error).__name__,"source_path":entry["relative_path"]}
    # Retain tool facts and cryptographic integrity receipts, not private absolute paths.
    keys=("video_id","source_path","source_sha256","source_sha256_after_decode","sha256_verified",
          "decode_status","reason_code","ffprobe_nb_read_packets","ffprobe_nb_read_frames","opencv_actual_decoded_frames",
          "duration_seconds","duration_exact_rational","stream_start_pts","time_base","tool_versions","artifact_sha256")
    return {**{key:result.get(key) for key in keys},"tool_exits":{name:item["exit_code"] for name,item in result["tools"].items()}}
with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(run,targets))
Path(sys.argv[1]).write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
print(json.dumps(records,indent=2))
