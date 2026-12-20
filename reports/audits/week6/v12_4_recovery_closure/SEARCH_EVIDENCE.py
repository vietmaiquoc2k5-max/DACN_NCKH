from pathlib import Path
import hashlib,os,re,json
from collections import Counter
out=Path('reports/audits/week6/v12_4_recovery_closure')
roots=[Path(p) for p in ('reports/audits/week6','runs/audits/week6','data/ground_truth','FireSmokeLabeler',
    'D:/week4_private_human_review','D:/FireWatch_Audit','D:/FIREWATCH_REVIEW_PACKAGE',
    'D:/FIREWATCH_WEEK6_REVIEW_CENTER','D:/FIREWATCH_WEEK6_EXECUTION','D:/FIREWATCH_WEEK6_HANDOFF_20261129',
    'D:/DACN_NCKH_HumanReview','D:/FireWatch_Keys')]
technical={str(n) for n in (44,45,47,48,49)}
terms=re.compile(r'approval|adjudicat|amendment|trusted|trust_root|permit|signed|review_export|signoff|canonical|lineage',re.I)
video=re.compile(r'^VN_NEG_(44|45|47|48|49)(?:$|[_ .-])',re.I)
names=[]
media={}
counts=Counter()
for root in roots:
    if not root.is_dir():continue
    for here,ds,fs in os.walk(root):
        ds[:]=[d for d in ds if not d.startswith('.') and d.casefold() not in {'playback_cache','cache','checkpoints','weights','node_modules','venv','backups'}]
        for name in fs:
            p=Path(here)/name
            if p.suffix.lower() in {'.mp4','.avi','.mkv','.mov'} and (m:=video.match(p.stem)):
                media.setdefault(m[1],set()).add(p.resolve())
            if p.suffix.lower() not in {'.json','.csv','.jsonl','.sig','.sshsig'} or not terms.search(name):
                continue
            counts[str(root)] += 1
            if p.stat().st_size>4*1024*1024:
                continue
            entry={'path':p.as_posix(),'class':'FILENAME_MATCH_ONLY'}
            if p.suffix.lower() == '.json':
                try: d=json.loads(p.read_bytes())
                except (ValueError,OSError): continue
                if isinstance(d,dict):
                    status=str(d.get('status') or d.get('approval_status') or '')
                    if re.search(r'pending|blocked|candidate|unsigned|proposal',status,re.I) or 'candidate' in name.casefold():
                        entry['class']='PROPOSAL_OR_BLOCKED'
                    elif d.get('signature_b64') and d.get('schema') in {'firewatch-signed-receipt-v1','firewatch-signed-permit-v1'}:
                        entry['class']='SIGNED_ENVELOPE_REQUIRES_TRUST_VERIFICATION'
                    elif d.get('schema')=='firewatch-trust-root-v1':
                        entry['class']='TRUST_ROOT_NEEDS_OPERATOR_PIN'
            names.append(entry)
def sha(p):
    with p.open('rb') as f:
        h=hashlib.sha256()
        for v in iter(lambda:f.read(1024*1024),b''):h.update(v)
    return h.hexdigest()
checks={}
for id in sorted(technical):
    paths=media.get(id,set()) | {Path('datasets/negative_videos',f'VN_NEG_{id}.mp4').resolve()}
    checks['VN_NEG_'+id]=[{'archive_name':p.name,'sha256':sha(p)} for p in sorted(paths) if p.is_file()]
result={'searched_roots':[str(r) for r in roots if r.is_dir()], 'matches_by_root':dict(counts),
        'candidates_with_production_form':[r for r in names if r['class'] in
        {'SIGNED_ENVELOPE_REQUIRES_TRUST_VERIFICATION','TRUST_ROOT_NEEDS_OPERATOR_PIN'}],
        'proposal_or_blocked_count':sum(r['class']=='PROPOSAL_OR_BLOCKED' for r in names),
        'technical_hold_sources':checks, 'scope':'Private keys/credentials and fixture roots excluded. A filename alone is not proof of acceptance.'}
(out/'EVIDENCE_SEARCH_INDEX.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
