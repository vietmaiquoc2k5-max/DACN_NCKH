import csv, hashlib,json,sqlite3,os
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
from contextlib import closing
out=Path('reports/audits/week6/v12_4_recovery_closure')
b=out.parent
private=Path('D:/week4_private_human_review')
old=json.loads((b/'v12_3_final_gate/HUMAN_RECEIPT_STATUS.json').read_bytes())
focus={r['video_id'] for r in old['heads_without_labels']}
def sha(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for data in iter(lambda:f.read(1024*1024),b''):h.update(data)
    return h.hexdigest()
def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def emit_csv(name, rows):
    with (out/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader();w.writerows(rows)
def inspect(path, read):
    sidecars=[Path(str(path)+s) for s in ('-wal','-shm','-journal')]
    before={p.name:sha(p) for p in (path,*sidecars) if p.is_file()}
    if not path.exists():return dict(status='NOT_FOUND')
    if sidecars[0].exists() and not sidecars[1].exists() or sidecars[2].exists():
        return dict(status='BLOCKED_ACTIVE_JOURNAL_NEEDS_STABLE_READONLY_SNAPSHOT', sidecars=list(before)[1:])
    wal=sidecars[0].exists() or sidecars[1].exists()
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro'+('' if wal else '&immutable=1'),uri=True,timeout=3)) as db:
            db.execute('PRAGMA query_only=ON')
            db.execute('BEGIN')
            assert db.execute('PRAGMA quick_check').fetchall()==[('ok',)]
            data=read(db)
            assert db.total_changes==0
    except (sqlite3.Error,AssertionError) as error:
        return dict(status='BLOCKED_READONLY',error=type(error).__name__)
    after={p.name:sha(p) for p in (path,*sidecars) if p.is_file()}
    if before!=after:return dict(status='BLOCKED_SNAPSHOT_CHANGED')
    return dict(status='READ_ONLY_STABLE',wal_included=wal,db_sha256=before[path.name],**data)
def studio(db):
    heads=[]
    query="""SELECT r.id,h.video_id,r.slot,r.status,r.revision,r.submitted_at,r.source,r.payload
    FROM review_heads h JOIN review_sessions r ON r.id=h.review_id ORDER BY h.video_id,r.slot"""
    for rid,vid,slot,state,rev,stamp,source,raw in db.execute(query):
        p=json.loads(raw)
        digest=hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()
        audits=[json.loads(x[0]) for x in db.execute("SELECT data FROM audit_log WHERE action='SUBMIT_REVIEW' AND ref=?",(rid,))]
        heads.append(dict(video_id=vid,slot=slot,status=state,revision=rev,submitted_at=stamp,
                          source_sha256=json.loads(source or '{}').get('source_sha256') if source else None,
                          events=len(p.get('events',[])),uncertain=len(p.get('uncertain_intervals',[])),
                          full_view_attested=p.get('attest_full_view') is True,
                          submit_audit_matches=any(x=={'revision':rev,'payload_sha256':digest} for x in audits)))
    amendments=[]
    for created,payload in db.execute("SELECT created_at,data FROM audit_log WHERE action='POS08_AMENDMENT_REQUESTED'"):
        p=json.loads(payload)
        amendments.append(dict(created_at=created,status=p.get('status'),source_sha256=p.get('source_sha256'),
                               revisions={k:v['revision'] for k,v in p.get('locks',{}).items()}))
    return dict(heads=heads,amendments=amendments,
        adjudications=[{'video_id':x[0],'records':x[1]} for x in db.execute('SELECT video_id,count(*) FROM adjudications GROUP BY video_id')],
        blind_links=db.execute('SELECT count(*) FROM blind_review_links').fetchone()[0],
        historical_submissions=db.execute("SELECT count(*) FROM review_sessions WHERE status='SUBMITTED'").fetchone()[0])
def catalog(db):
    latest=Counter()
    for case, status, raw, pin in db.execute("""SELECT case_id,status,payload,payload_sha256 FROM revisions r WHERE revision=(
        SELECT max(h.revision) FROM revisions h WHERE h.case_id=r.case_id AND h.reviewer=r.reviewer)"""):
        assert hashlib.sha256(raw.encode()).hexdigest()==pin
        latest[(case,status)]+=1
    return dict(head_count=sum(latest.values()),submissions=len({case for case,state in latest if state=='SUBMITTED'}),
        revision_count=db.execute('SELECT count(*) FROM revisions').fetchone()[0])
live=inspect(private/'ground_truth_studio.sqlite3',studio)
m0=inspect(private/'m0_error_reviews.sqlite3',catalog)
backups=list((private/'backups').glob('*.sqlite3'))
archives=[]
for p in sorted(backups,key=lambda x:x.stat().st_mtime,reverse=True)[:3]:
    r=inspect(p,lambda db:{'locked_submissions':db.execute("SELECT count(*) FROM review_sessions WHERE status='SUBMITTED'").fetchone()[0]})
    archives.append(dict(modified_utc=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat(),**r))
prev={(r['video_id'],r['slot']):r for r in old['heads_without_labels']}
result=[]
for r in live.get('heads',[]):
    if r['video_id'] not in focus:continue
    earlier=prev.get((r['video_id'],r['slot']),{})
    result.append({**r,'v12_3_revision':earlier.get('revision'),'changed_since_v12_3':
                   any(earlier.get(k)!=r[k] for k in ('status','revision','submitted_at')),
                   'recovery_class':'EXISTING_LOCKED_AUDIT_VERIFIED' if r['submit_audit_matches'] else
                   'EXISTING_DRAFT' if r['status']=='DRAFT' else 'LOCKED_AUDIT_UNVERIFIED'})
if result:emit_csv('HUMAN_REVIEW_RECOVERY_MATRIX.csv',result)
history=read_csv(b/'final_blocker_closure_v6_20261217T093711Z/NEGATIVE_EXPOSURE_LEDGER.csv')
current=read_csv(b/'v12_3_final_gate/EXPOSURE_RECOVERY_LEDGER.csv')
old_by_id={r['video_id']:r for r in history}
heads={r['video_id'] for r in live.get('heads',[]) if r['status']=='SUBMITTED'}
roots=[Path('datasets/negative_videos'), Path('datasets/test_videos'),Path('D:/Validation_Negative_12_Videos'),
       Path('D:/FIREWATCH_WEEK6_REVIEW_CENTER')]
found={}
for root in roots:
    if not root.is_dir():continue
    for here,ds,fs in os.walk(root):
        ds[:]=[d for d in ds if not d.startswith('.') and d not in ('cache','checkpoints')]
        for name in fs:
            p=Path(here)/name
            if p.suffix.lower() in {'.avi','.mp4','.mkv','.mov'} and p.stem.upper().startswith('VN_NEG_'):
                found.setdefault(p.stem.upper(),[]).append(p)
exposure=[]
for r in current:
    vid=r['video_id']; h=old_by_id.get(vid,{})
    file=Path(h['source_path']) if h.get('source_path') else Path(f'datasets/negative_videos/{vid}.mp4')
    copies={p.resolve() for p in [file,*found.get(vid,[])] if p.is_file()}
    expected=r['current_cohort_sha256'] or r['history_sha256']
    checked=[sha(p) for p in sorted(copies)]
    exposure.append({**r,'present_copies':len(checked),'pinned_bytes_present':expected in checked,
        'alternate_distinct_hashes':len(set(checked)-{expected}),'locked_review_exists':vid in heads,
        'historical_split_evidence':h.get('archived_split_snapshot',''),
        'historical_rights_evidence':h.get('source_rights',''),
        'self_capture_verified':False,'physical_independence_verified':False,
        'eligible_for_cohort_proposal':'OWNER_REVIEW_REQUIRED' if expected in checked else 'SOURCE_UNVERIFIED'})
emit_csv('HISTORICAL_EXPOSURE_RECOVERY.csv',exposure)
metadata=dict(live={k:v for k,v in live.items() if k!='heads'},m0=m0,backup_count=len(backups),latest_three_backups=archives,
    v12_3_db_sha=old['sha256'],head_rows_in_scope=len(result),changed_focus_heads=sum(r['changed_since_v12_3'] for r in result),
    locked_focus_heads=sum(r['status']=='SUBMITTED' for r in result),cohort_only_ids=sorted(set(r['video_id'] for r in current)-set(old_by_id)),
    searched_media_roots=[str(p) for p in roots if p.exists()],
    media_alternates={r['video_id']:r['alternate_distinct_hashes'] for r in exposure if r['disposition']=='TECHNICAL_HOLD'},
    outside_cohort_present=sum(r['pinned_bytes_present'] for r in exposure if r['disposition']=='OUTSIDE_CURRENT_COHORT'),
    outside_cohort_locked_review=sum(r['locked_review_exists'] for r in exposure if r['disposition']=='OUTSIDE_CURRENT_COHORT'))
(out/'RECOVERY_READBACK.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
print(json.dumps(metadata,indent=2))
