import csv,hashlib,json,re,subprocess
from pathlib import Path
from functools import lru_cache
base=Path('reports/audits/week6')
out=base/'v12_5_execution'
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as s: return list(csv.DictReader(s))
@lru_cache
def sha(p):
    if not p.is_file():return None
    h=hashlib.sha256()
    with p.open('rb') as f:
        for d in iter(lambda:f.read(1024*1024),b''):h.update(d)
    return h.hexdigest()
queue={r['case_id']:r for r in rows(base/'v11_1_scientific_closure_20261219/ERROR_CATALOG_REVIEW_QUEUE.csv')}
ledger=rows(base/'v11_2_blocker_closure/M0_PTS_APPROVAL_LEDGER.csv')
validated=[]
for m in ledger:
    q=queue[m['case_id']]
    source=sha(Path(q['source_path']))
    still=sha(Path(q['evidence_frame_path']))
    flags=dict(source_matches=source==m['source_sha256'],evidence_frame_matches=still==m['evidence_frame_sha256'],
               ordinal_matches=int(m['archived_frame'])==int(q['archived_frame_index']))
    validated.append(dict(case_id=m['case_id'],**flags,technical_status='TECHNICALLY_RECONCILED_PINS_CURRENT'
       if all(flags.values()) else 'UNVERIFIED_ARTIFACT',signed_approval_status='PENDING'))
with (out/'M0_PTS_REVALIDATION.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(validated[0]))
    w.writeheader()
    w.writerows(validated)
canonical=base/'v10_1_final_independent_tasks_20261219/AVI_CANONICAL_APPROVAL_PACKAGE.md'
pins=[]
for line in canonical.read_text(encoding='utf-8-sig').splitlines():
    v=re.search(r'\| `(POS_\d+)`.*?`(datasets/test_videos/pos/[^\x60]+)`.*?`([a-f0-9]{64})`',line)
    if not v:continue
    id,path,pin=v.groups()
    cmd=['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=time_base,start_pts,duration,nb_frames,avg_frame_rate','-of','json',path]
    proc=subprocess.run(cmd,capture_output=True,timeout=15)
    pins.append(dict(video_id=id,path=path,source_sha256=sha(Path(path)),approved_candidate_pin=pin,
            bytes_match=sha(Path(path))==pin,ffprobe_exit=proc.returncode,
            metadata=json.loads(proc.stdout) if proc.returncode==0 else None,approval='PENDING_OWNER_RIGHTS_AND_CANONICAL'))
assert len(pins)==4
(out/'CANONICAL_AVI_DOSSIER.json').write_text(json.dumps(pins,indent=2)+'\n',encoding='utf-8')
print('PTS validated',sum(r['technical_status']=='TECHNICALLY_RECONCILED_PINS_CURRENT' for r in validated),
      'of',len(validated),'canonical pins',sum(r['bytes_match'] for r in pins),'of',len(pins))
