import csv, hashlib, json
from collections import defaultdict, Counter
from pathlib import Path
import yaml

o=Path('reports/audits/week6/v12_5_execution')
b=o.parent
def sha(p):
    with p.open('rb') as f:
        digest=hashlib.sha256()
        for data in iter(lambda:f.read(1024*1024),b''): digest.update(data)
    return digest.hexdigest()
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def save(name, records):
    with (o/name).open('w',encoding='utf-8',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)
def receipt(name,value):
    (o/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

pins = {
'M0':('runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt','f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6'),
'Strategy C':('runs/benchmarks/week5_domain_adaptation/gpu_training/run_replay_20_percent_seed42/fit/weights/best.pt',
             '356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df')}
lineage={}
for name,(path,expected) in pins.items():
    p=Path(path)
    run=p.parents[1]
    args=run/'args.yaml'
    metrics=run/'results.csv'
    cfg=yaml.safe_load(args.read_text(encoding='utf-8')) if args.is_file() else {}
    logs=[x for x in [*run.glob('*.log'),*run.parent.glob('*.log')] if x.is_file()]
    lineage[name]={'checkpoint_path':p.as_posix(),'actual_sha256':sha(p) if p.is_file() else None,
        'expected_sha256':expected,'run_id':(run.parent.name if run.name=='fit' else run.name),
        'args_sha256':sha(args) if args.is_file() else None,'results_sha256':sha(metrics) if metrics.is_file() else None,
        'seed':cfg.get('seed'),'initial_checkpoint_claim':cfg.get('model'),'dataset_config_claim':cfg.get('data'),
        'freeze_config':cfg.get('freeze'),'logs':{x.as_posix():sha(x) for x in logs},
        'source_commit_and_approved_split_binding':'NOT_VERIFIED','training_permit':'NOT_FOUND'}
    lineage[name]['bytes_match']=lineage[name]['actual_sha256']==expected
lineage['M0']['trained_on_dfire_clean_v1']=False
lineage['Strategy C']['status']='HISTORICAL_PILOT_ONLY'
replay=Path('data/vn_replay_20_manifest.json')
lineage['replay_manifest']={'sha256':sha(replay),'path':replay.as_posix(),'historical_loader_membership_ratio':'463/2312',
                           'checkpoint_to_approved_manifest_binding':'NOT_VERIFIED'}
roots=[Path('runs'),Path('D:/FireWatch_Audit'),Path('D:/FIREWATCH_WEEK6_EXECUTION')]
matches=[]
for root in roots:
    if root.is_dir():
        for p in root.glob('**/*.pt'):
            if ('mobilenet' in str(p).lower() or any(x.lower()=='b2' or x.lower().startswith('b2_') for x in p.parts)):
                if not any('pytest' in x.lower() for x in p.parts):
                    matches.append(p.as_posix())
lineage['B2']={'candidate_named_checkpoints':matches,'status':'NO_VERIFIED_B2_CHECKPOINT'}
receipt('CHECKPOINT_LINEAGE_FINAL.json',lineage)

review=b/'v12_3_final_gate/DFIRE_SOURCE_DECISIONS.csv'
strict=b/'v11_1_scientific_closure_20261219/DFIRE_CLEAN_V1_MANIFEST_PREVIEW.csv'
strict_hash=sha(strict)
strict_rows={r['image']:r for r in rows(strict)}
groups=defaultdict(list)
for row in rows(review):
    peer=strict_rows[row['image']]
    assert row['image_sha256']==peer['image_sha256'] and row['split']==peer['original_split']
    groups[row['group_id']].append(row)
df=[]
for group,members in sorted(groups.items()):
    counts=Counter(r['split'] for r in members)
    df.append(dict(group_id=group,train=counts['train'],val=counts['val'],member_count=len(members),
        member_sha256_digest=hashlib.sha256(''.join(sorted(r['image_sha256'] for r in members)).encode()).hexdigest(),
        strict_manifest_sha256=strict_hash,physical_source='UNVERIFIED',source_usage_rights='PENDING',
        owner_decision='PENDING_GROUP_EVIDENCE',split_screen='MULTISPLIT_GROUP_REQUIRES_SOURCE_PROOF' if len(counts)>1 else 'ONE_SPLIT_IN_REVIEW_QUEUE'))
assert len(df)==257 and sum(r['member_count'] for r in df)==752
save('DFIRE_GROUP_DECISIONS.csv',df)

queue=rows(b/'v11_1_scientific_closure_20261219/ERROR_CATALOG_REVIEW_QUEUE.csv')
mapping=rows(b/'v11_2_blocker_closure/M0_PTS_APPROVAL_LEDGER.csv')
cases={r['case_id']:r for r in queue}
reconciled={r['case_id']:r for r in mapping}
assert len(cases)==60 and len(reconciled)==38
for r in mapping:
    case=cases[r['case_id']]
    assert r['source_sha256']==case['source_sha256'] and int(r['archived_frame'])==int(case['archived_frame_index'])
    assert r['evidence_frame_sha256']==case['evidence_frame_sha256']
save('ERROR_CATALOG_STATUS.csv',[dict(case_id=k,video_id=r['video_id'],split=r['split'],usage=r['usage'],
    pts_status='TECHNICALLY_PINNED_PENDING_SIGNED_APPROVAL' if k in reconciled else 'NO_HOLD',
    submitted_review_heads=r['submitted_review_heads'],scientifically_verified=False,
    action='OWNER_PTS_APPROVAL' if k in reconciled else 'PRESERVE_LOCK_AND_COMPLETE_INDEPENDENT_DECISION')
    for k,r in sorted(cases.items())])
print('M0/Strategy C hashes checked; 257 D-Fire groups; 38 PTS ledger rows pinned.')
