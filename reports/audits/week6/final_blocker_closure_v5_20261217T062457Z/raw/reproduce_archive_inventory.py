import csv, hashlib, itertools, json, os, re, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path.cwd()))
from ground_truth_studio.m0_catalog import load_catalog, CHECKPOINT_SHA256, MANIFEST, MANIFEST_SHA256
from scripts.week6.validate_failure_catalog import APPROVED_TAXONOMY, ARCHIVED_CAUSE_GROUPS
r=Path('reports/audits/week6/final_blocker_closure_v5_20261217T062457Z')
tmp=Path(os.environ['TEMP'])/'firewatch-v5-provenance'
v4=Path('reports/audits/week6/week6_human_review_v4_20261216T173014Z')
target=Path('runs/benchmarks/week4_full_inference/run_20261111_233035_neg_full')
def load(p):return json.loads(p.read_bytes())
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csv_read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def emit_csv(name, rows):
 with (r/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def emit_json(name,obj):(r/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
m=load(target/'run_manifest.json'); pin=load(v4/'raw_prediction_evidence.json')
sources={name:sh(target/name) for name in ('run_manifest.json','inference_config.json','frame_level_events.json','temporal_confirmed_events.json','inference_log.txt')}
assert sources['temporal_confirmed_events.json']==pin['events_sha256'] and sources['run_manifest.json']==pin['run_manifest_sha256']
actual=sh(Path(m['model_checkpoint'].replace('\\','/')))
assert actual==m['checkpoint_sha256']==CHECKPOINT_SHA256
cases=load_catalog(Path.cwd())
other={}
for p in sorted(Path('runs/benchmarks/week4_final').glob('*detections.jsonl')):
 vids=set(); boxes=0
 for line in p.open(encoding='utf-8'):
  row=json.loads(line);vids.add(row['video_id'])
  boxes+=sum('xyxy' in d for d in row['detections'])
 other[p.as_posix()]={'sha256':sh(p),'video_ids':sorted(vids),'coordinate_rows':boxes,'matching_M0_video_ids':sorted(vids&{c['video_id'] for c in cases.values()})}
source_script='scripts/run_week4_complete_validation.py'
commit=m['full_git_sha']
code=subprocess.check_output(['git','show',f'{commit}:{source_script}'])
annot=json.JSONDecoder().raw_decode(Path('runs/benchmarks/week4_final/provenance_audit.json').read_text(encoding='utf-8'))[0]
manifest_now=sh(Path('data/negative_videos_manifest.json'))
emit_json('13_CHECKPOINT_PROVENANCE.json',dict(checkpoint={'name':m['model_checkpoint'].split('\\')[-1],'sha256':actual,'identity':'M0','architecture':'YOLOv8n','class_mapping_evidence':annot['authoritative_model_checkpoint']['classes'],'checkpoint_loaded':False},recorded_backend=m['device'],recorded_config=m['config'],historical_source_commit=commit,source_code_base_commit=m['source_code_base_commit'],historical_source_script=source_script,historical_source_script_blob_sha256=hashlib.sha256(code).hexdigest(),historical_source_script_explicit_imgsz=416,week4_provenance_audit_parse_note='Leading JSON document only; artifact has trailing non-JSON content',week4_provenance_audit_reported_imgsz=annot['authoritative_model_checkpoint']['imgsz'],preprocessing_and_nms_status='BLOCKED: conflicting recorded image sizes; exact backend/Ultralytics dependency defaults, NMS details and replay identity of alert-generating frames are not bound by the run receipt.',recorded_manifest_sha256=m['manifest_sha256'],current_manifest_sha256=manifest_now,run_id=m['run_id'],artifact_hashes=sources,other_coordinate_exports=other,inference_status='NOT_RUN',m0_manifest_sha256=MANIFEST_SHA256))
evt=load(target/'temporal_confirmed_events.json')['pipeline_b2_events']
frm=load(target/'frame_level_events.json')
assert not any(set(x)&{'xyxy','xywh','bbox','boxes','track_id'} for x in evt+frm)
bbox=[dict(case_id=k,video_id=c['video_id'],split=c['split_at_archive'],frame_ordinal=c['frame_index'],archived_pts=c['pts_seconds'],predicted_label=c['prediction'].split()[0],original_status='ORIGINAL_BBOX_NOT_AVAILABLE',reproduced_bbox='NOT_RUN',coordinate_archive_match='NO_MATCHING_SOURCE_IDS_IN_WEEK4_FINAL_JSONL',run_id=m['run_id'],checkpoint_sha256=actual) for k,c in sorted(cases.items())]
emit_csv('12_BOUNDING_BOX_RECOVERY.csv',bbox)
p=tmp/'archive_unlimited.csv'
from scripts.extract_week6_error_cases import extract_and_catalog_errors
if not p.exists():extract_and_catalog_errors(target/'temporal_confirmed_events.json',Path('data/negative_videos_manifest.json'),p,actual,5.0,0)
archive=csv_read(p);arch={x['error_id']:x for x in archive}
assert all(arch[k]['video_id']==x['video_id'] and arch[k]['prediction']==x['prediction'] for k,x in cases.items())
verified_evidence={k:sh(Path(c['evidence_frame_path']))==c['evidence_frame_sha256'] for k,c in cases.items()}
assert all(verified_evidence.values())
def dhash(p):
 with Image.open(p) as im:
  pixels=list(im.convert('L').resize((9,8)).getdata())
  return int(''.join('1' if pixels[y*9+x]>pixels[y*9+x+1] else '0' for y in range(8) for x in range(8)),2)
dhashes={k:dhash(c['evidence_frame_path']) for k,c in cases.items()}
def interval(row):
 s=re.findall(r'(\d+(?:\.\d+)?)s',row['timestamp'])
 return (float(s[0]),float(s[-1]))
pairs=[]
for a,b in itertools.combinations(sorted(cases),2):
 x,y=cases[a],cases[b]; ids=(x['source_video_sha256']==y['source_video_sha256'])
 xs,xe=interval(x);ys,ye=interval(y); inter=max(xs,ys)<=min(xe,ye)
 same_img=x['evidence_frame_sha256']==y['evidence_frame_sha256']
 same_ordinal=x['frame_index']==y['frame_index']
 same_pred=x['prediction']==y['prediction']
 d=(dhashes[a]^dhashes[b]).bit_count()
 same_class=x['prediction'].split()[0]==y['prediction'].split()[0]
 rel=('EXACT_DUPLICATE_FRAME' if ids and same_ordinal and same_img else 'EXACT_JPEG_DIFFERENT_FRAME' if same_img else 'SAME_SOURCE_OVERLAPPING_B2_INTERVALS_REVIEW' if ids and inter else 'SAME_SOURCE_SEPARATE_ARCHIVED_INTERVALS' if ids else 'DISTINCT_SOURCE')
 pairs.append(dict(left=a,right=b,same_source_digest=ids,same_ordinal=same_ordinal,same_pts=x['pts_seconds']==y['pts_seconds'],same_image_digest=same_img,dhash64_distance=d,same_class=same_class,same_prediction_summary=same_pred,left_interval=x['timestamp'],right_interval=y['timestamp'],interval_overlaps=inter if ids else False,left_event_id=x['legacy_event_id'],right_event_id=y['legacy_event_id'],track_and_boxes='UNAVAILABLE',relation=rel))
emit_csv('14_DUPLICATE_ERROR_ANALYSIS.csv',pairs)
known={c['video_id']:c for c in cases.values()}
recovery={row['video_id']:row for row in csv_read(Path('reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv'))}
# The archived event extractor has already merged same-class observations at its declared 5-second gap.
# In a proposal, reserve all source intervals within that gap regardless of class to avoid one-scene inflation.
proposals=[]
reserved=defaultdict(list)
for c in cases.values():reserved[c['video_id']].append(interval(c))
for c in archive:
 if c['error_id'] in cases:continue
 known_source=known.get(c['video_id'])
 if not known_source or known_source['split_at_archive'] not in {'train','val'}:continue
 v=c['video_id']; d=recovery.get(v,{}); s,e=interval(c)
 if d.get('eof_classification')!='NORMAL_EOF' or not d.get('sha256')==known_source['source_video_sha256']:continue
 if any(max(a,s)-min(b,e)<=5.0 for a,b in reserved[v]):continue
 reserved[v].append((s,e))
 proposals.append(dict(proposal_id='M0-B2-'+c['error_id'].split('_')[-1],video_id=v,split=known_source['split_at_archive'],source_path=known_source['source_video_path'],source_sha256=known_source['source_video_sha256'],checkpoint_sha256=c['model_sha256'],start_seconds=s,end_seconds=e,prediction_archive=c['prediction'],bbox='BBOX_UNAVAILABLE',source_integrity='RECOVERY_NORMAL_EOF_MATCH',status='PROPOSED_PENDING_NATIVE_FRAME_AND_BLIND_REVIEW',archive_run_id=m['run_id']))
if proposals:emit_csv('16_ADDITIONAL_REVIEW_QUEUE.csv',proposals)
else:(r/'16_ADDITIONAL_REVIEW_QUEUE.csv').write_text('proposal_id,video_id,split,source_path,source_sha256,checkpoint_sha256,start_seconds,end_seconds,prediction_archive,bbox,source_integrity,status,archive_run_id\n',encoding='utf-8')
taxonomy={'approved':sorted(APPROVED_TAXONOMY),'preserved_archive_aliases':ARCHIVED_CAUSE_GROUPS,'verified_pareto':'NOT_AVAILABLE','vehicle_exhaust':'No defined token; propose only after a versioned vocabulary and canonical grouping are approved. Original submitted raw causes must remain immutable; do not infer vehicle exhaust from light or steam.'}
(r/'17_ERROR_TAXONOMY_REPORT.md').write_text('# Taxonomy and Pareto\n\nCurrent validator permits FP/FN/TP/AMBIGUOUS and preserves documented archive aliases. Compare raw causes before grouping for agreement. Verified-error Pareto is NOT_AVAILABLE because the independently accepted sample is zero. Any confounder in a submitted review remains a reviewer observation unless independently agreed/adjudicated.\n\n```json\n'+json.dumps(taxonomy,indent=2,sort_keys=True)+'\n```\n',encoding='utf-8')
counts=Counter(x['relation'] for x in pairs)
print('archive',len(archive),'known splits',Counter(c['split_at_archive'] for c in cases.values()),'pairs',counts,'new proposals',len(proposals),'proposal spread',Counter(p['video_id'] for p in proposals))
print('archive sample',archive[60])

