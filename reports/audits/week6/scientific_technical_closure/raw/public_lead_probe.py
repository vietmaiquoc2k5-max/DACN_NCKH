"""Verify a public held-out lead in temp, without production intake."""
import csv,hashlib,json,os,sys
from pathlib import Path
from ground_truth_studio.config import Settings
from src.video_audit_v2 import audit_video

s=Settings.load()
cache=Path(Path(os.environ["TEMP"],"firewatch-week6-heldout-pointer.txt").read_text().strip())
video=cache/"Street_traffic.webm"
blob=video.read_bytes()
assert len(blob)==26490572 and hashlib.sha1(blob).hexdigest()=="7f916030f14d84a65aa92077339f472897915fef"
digest=hashlib.sha256(blob).hexdigest()
record=audit_video({"video_id":"PUBLIC_LEAD_STREET_TRAFFIC","relative_path":video.name,"sha256":digest},
                   cache,cache/"decode",s.ffmpeg,s.ffprobe,timeout=90)
ledger=s.repo/"reports/audits/week6/controlled_remediation_v9_20261218T085833Z/NEGATIVE_EXPOSURE_LEDGER.csv"
with ledger.open(encoding="utf-8-sig",newline="") as stream:
    pinsets={r[k] for r in csv.DictReader(stream) for k in ("current_sha256","historical_source_sha256")}
result={k:record.get(k) for k in ("source_sha256","source_sha256_after_decode","decode_status","reason_code","duration_seconds",
                                 "time_base","stream_start_pts","artifact_sha256","tool_versions")}
result.update({"source_url":"https://commons.wikimedia.org/wiki/File:Street_traffic.webm","media_url":"https://upload.wikimedia.org/wikipedia/commons/7/70/Street_traffic.webm",
               "license_listed":"CC BY 3.0","attribution":"Editor (YouTube account), via Wikimedia Commons",
               "file_size":len(blob),"matches_known_negative_ledger_hash":digest in pinsets,
               "physical_source_duplicate_check":"PENDING","proposed_split":"HELD_OUT_VAL_UNAPPROVED",
               "admissible_seconds":0,"rights_and_privacy_acceptance":"OWNER_REVIEW_REQUIRED",
               "tools_exit_codes":{name:entry["exit_code"] for name,entry in record["tools"].items()}})
Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print(json.dumps(result,indent=2))
