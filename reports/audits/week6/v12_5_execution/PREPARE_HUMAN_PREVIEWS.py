import csv,hashlib,json,sqlite3
from contextlib import closing
from pathlib import Path
from collections import defaultdict
o=Path('reports/audits/week6/v12_5_execution')
b=o.parent
db_path=Path('D:/week4_private_human_review/ground_truth_studio.sqlite3')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sidecars=[Path(str(db_path)+x) for x in ('-wal','-shm','-journal')]
assert not any(p.exists() for p in sidecars)
before=sha(db_path)
targets={'POS_07','POS_08','POS_17','POS_18','VN_NEG_03','VN_NEG_51','VN_NEG_42','VN_NEG_43','VN_NEG_50','VN_NEG_52','VN_NEG_53','VN_NEG_46'}
result=defaultdict(list)
with closing(sqlite3.connect(db_path.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
    db.execute('PRAGMA query_only=ON')
    q="""SELECT r.id,r.video_id,r.slot,r.revision,r.status,r.payload,r.source,
       h.review_id=r.id,r.submitted_at
       FROM review_sessions r LEFT JOIN review_heads h ON r.slot=h.slot AND r.video_id=h.video_id"""
    for rid,vid,slot,rev,status,payload,source,head,submitted in db.execute(q):
        if vid not in targets or (not head and (vid!='POS_08' or status!='SUBMITTED')):continue
        p=json.loads(payload)
        pin=hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()
        bind=any(json.loads(log[0])=={'revision':rev,'payload_sha256':pin} for log in db.execute(
                 "SELECT data FROM audit_log WHERE ref=? AND action='SUBMIT_REVIEW'",(rid,)))
        result[vid].append(dict(role=slot,review_id=rid,revision=rev,status=status,is_current_head=bool(head),
            source_sha256=json.loads(source or '{}').get('source_sha256'),payload_sha256=pin,
            locked_audit_valid=bool(submitted and bind),existing_interval_count=len(p.get('events',[])),
            full_view_attestation=p.get('attest_full_view') is True))
    amend=db.execute("SELECT count(*) FROM audit_log WHERE action='POS08_AMENDMENT_REQUESTED'").fetchone()[0]
assert sha(db_path)==before and not any(p.exists() for p in sidecars)
exports=[]
for id in ('07','08','17','18'):
    for root in (Path('runs/benchmarks/vn_pos_preannotation'),Path('D:/FIREWATCH_REVIEW_PACKAGE/runs/benchmarks/vn_pos_preannotation')):
        for p in root.glob(f'*/records/VN_POS_{id}/record.json'):
            exports.append(dict(object_id='VN_POS_'+id,artifact=p.name,sha256=sha(p),
                disposition='NOT_BOUND_TO_REVIEWER_A_POS_DRAFT_OR_CANONICAL_SOURCE'))
canonical=b/'v10_1_final_independent_tasks_20261219/AVI_CANONICAL_APPROVAL_PACKAGE.md'
(o/'HUMAN_RECEIPT_PREVIEW.json').write_text(json.dumps(dict(scope='COORDINATOR_ONLY_UNSIGNED_METADATA',
    live_database_sha256=before,pos08_amendment_count=amend,records=result,
    export_disposition=exports,canonical_proposal_sha256=sha(canonical),
    pending='Independent attestation, canonical source approval and native-PTS scope are required before signing.'),
    indent=2)+'\n',encoding='utf-8')
print('Coordinator preview only; signer and annotation states unchanged.')
