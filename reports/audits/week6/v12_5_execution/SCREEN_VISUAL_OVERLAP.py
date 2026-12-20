"""Sampled visual-proximity screen. This is a triage signal, not physical-source proof."""
import csv, json
from pathlib import Path
from itertools import combinations
import cv2
import numpy as np
base=Path('reports/audits/week6')
o=base/'v12_5_execution'
cv2.setNumThreads(1)
with (base/'v12_4_recovery_closure/HISTORICAL_EXPOSURE_RECOVERY.csv').open(encoding='utf-8-sig',newline='') as f:
    ledger={r['video_id']:r for r in csv.DictReader(f)}
paths={k:Path('datasets/negative_videos')/(k+'.mp4') for k in ledger}
for p in Path('datasets/test_videos/neg').glob('*'):
    if p.suffix.lower() in {'.mp4','.avi','.mkv','.mov'}:
        paths['frozen_test:'+p.name]=p
vectors={}
issues={}
for key,p in sorted(paths.items()):
    cap=cv2.VideoCapture(str(p))
    try:
        count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        hashes=[]
        for frac in (.2,.5,.8):
            if count<3 or not cap.set(cv2.CAP_PROP_POS_FRAMES,int((count-1)*frac)):break
            ok,frame=cap.read()
            if not ok:break
            gray=cv2.cvtColor(cv2.resize(frame,(9,8),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
            if np.std(gray)<8:break
            hashes.append(int.from_bytes(np.packbits(gray[:,1:]>gray[:,:-1]).tobytes(),'big'))
        if len(hashes)==3:vectors[key]=hashes
        else:issues[key]='INSUFFICIENT_SEEK_OR_VISUAL_VARIATION'
    finally:
        cap.release()
pairs=[]
for first,second in combinations(vectors,2):
    d=[(a^b).bit_count() for a,b in zip(vectors[first],vectors[second])]
    if max(d)<=6:
        pairs.append(dict(first=first,second=second,distances=d,decision='MANUAL_PHYSICAL_OVERLAP_CHECK'))
(o/'NEAR_DUPLICATE_TRIAGE.json').write_text(json.dumps(dict(sampled=len(vectors),issues=issues,
    pairs=pairs,scope='Aligned 20/50/80% dHash triage over recovered cohort and local frozen Test reference; cannot clear structural leakage.'),
    indent=2)+'\n',encoding='utf-8')
print(len(vectors),len(issues),len(pairs))
