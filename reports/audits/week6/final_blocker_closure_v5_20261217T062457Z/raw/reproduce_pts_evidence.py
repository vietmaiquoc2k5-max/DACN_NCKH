import csv, collections, hashlib, json, os, re, subprocess, sys, concurrent.futures
from pathlib import Path
from fractions import Fraction
import cv2,numpy as np
sys.path.insert(0,str(Path.cwd()))
from ground_truth_studio.m0_catalog import load_catalog
V4=Path('reports/audits/week6/week6_human_review_v4_20261216T173014Z')
OUT=Path(os.environ['TEMP'])/'firewatch-v5-provenance'
cv2.setNumThreads(1)
def csvrows(path):return list(csv.DictReader(path.open(encoding='utf-8-sig',newline='')))
def emit(name, rows):
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
def sha(b):return hashlib.sha256(b).hexdigest()
def pathsha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else pathsha_legacy(f)
def pathsha_legacy(f):
    d=hashlib.sha256()
    for b in iter(lambda:f.read(1024*1024),b''):d.update(b)
    return d.hexdigest()
def video(path):
    r=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',path],capture_output=True,timeout=30)
    return {'hash':pathsha(path),'meta':json.loads(r.stdout)['streams'][0],'error':r.stderr.decode().strip(),'exit':r.returncode}
def context(r):
    row=cases[r['case_id']]
    p=row['source_video_path']; vid=vids[p];v=vid['meta'];h,w=int(v['height']),int(v['width'])
    old,new=int(r['archive_pts_ticks']),int(r['proposed_native_pts_ticks'])
    idx=int(row['frame_index']);a=vid['hash']==row['source_video_sha256']
    still=Path(row['evidence_frame_path']);img_ok=still.is_file() and pathsha(still)==row['evidence_frame_sha256']
    result={'case_id':r['case_id'],'video':row['video_id'],'split':row['split_at_archive'],'source_path':p,'source_sha256':vid['hash'],'source_match':a,'archived_frame_path':row['evidence_frame_path'],'archived_frame_sha256':row['evidence_frame_sha256'],'exhibit_match':img_ok,'ordinal':idx,'archive_seconds':r['archive_pts_seconds'],'archive_tick':old,'candidate_tick':new,'candidate_seconds':str(float(Fraction(new)*Fraction(v['time_base']))),'time_base':v['time_base'],'stream_start_pts':v.get('start_pts'),'stream_start_time':v.get('start_time'),'average_fps':v.get('avg_frame_rate'),'nominal_fps':v.get('r_frame_rate'),'stream_duration':v.get('duration'),'stream_frame_count':v.get('nb_frames'),'codec':v.get('codec_name'),'pixel_format':v.get('pix_fmt'),'width':w,'height':h,'ffprobe_stream_exit':vid['exit'],'ffprobe_stream_stderr':vid['error']}
    if not a or not img_ok:return result|{'classification':'SOURCE_MISMATCH' if not a else 'INVALID_EVIDENCE'}
    ss=max(0,float(Fraction(old)*Fraction(v['time_base']))-3);result['seek_seconds']=ss
    s=f'select=eq(pts\\,{old})+eq(pts\\,{new}),showinfo'
    arg=['ffmpeg','-nostdin','-hide_banner','-loglevel','info','-threads','1','-copyts','-ss',str(ss),'-i',p,'-map','0:v:0','-an','-vf',s,'-fps_mode','passthrough','-frames:v','2','-pix_fmt','yuv420p','-c:v','rawvideo','-threads','1','-f','rawvideo','pipe:1']
    proc=subprocess.run(arg,capture_output=True,timeout=30)
    stderr=proc.stderr.decode(errors='replace')
    tick=[int(n) for n in re.findall(r'\bn:\s*\d+\s+pts:\s*(-?\d+)',stderr)]
    result['ffmpeg_ticks']=tick
    result['ffmpeg_argv']=arg
    result['ffmpeg_exit']=proc.returncode
    result['ffmpeg_diagnostics']=[x.strip() for x in stderr.splitlines() if re.search(r'error|warning|invalid|failure|corrupt',x,re.I)]
    result['ffmpeg_showinfo']=[x.strip() for x in stderr.splitlines() if 'showinfo' in x and ('pts:' in x or 'time_base' in x)]
    probe_arg=['ffprobe','-v','error','-read_intervals',str(ss)+'%+'+str(12.0),'-select_streams','v:0','-show_frames','-show_packets','-show_entries','frame=pts,best_effort_timestamp,pkt_dts,duration,pict_type:packet=pts,dts,duration','-of','json',p]
    pp=subprocess.run(probe_arg,capture_output=True,timeout=30)
    info=json.loads(pp.stdout or b'{}')
    result['ffprobe_argv']=probe_arg
    result['ffprobe_frame_packet_receipt']=[item for key,items in info.items() for item in items if isinstance(item,dict) and int(item.get('pts',-1)) in tick]
    result['ffprobe_interval_exit']=pp.returncode
    result['ffprobe_interval_stderr']=pp.stderr.decode().strip()
    stride=3*w*h//2; n=w*h
    result['decoded_interleaved_bytes']=len(proc.stdout)
    def cvread(i,raw):
        cap=cv2.VideoCapture(p,cv2.CAP_FFMPEG)
        if raw:cap.set(cv2.CAP_PROP_CONVERT_RGB,0)
        ok=cap.set(cv2.CAP_PROP_POS_FRAMES,i); returned,frame=cap.read(); pos=cap.get(cv2.CAP_PROP_POS_FRAMES);cap.release()
        if not ok or not returned or int(pos)!=i+1:return None
        return frame
    result['cross_backend_luma']={}
    result['opencv_jpeg_reproduction']={}
    for j,i in enumerate((idx-1,idx)):
        g=cvread(i,True)
        b=cvread(i,False)
        q=proc.stdout[j*stride:j*stride+n]
        result['cross_backend_luma'][str(i)]={'exact':g is not None and g.shape==(h,w) and len(q)==n and q==g.tobytes(),'ffmpeg_sha':sha(q),'opencv_sha':sha(g.tobytes()) if g is not None else None}
        ok,jpg=cv2.imencode('.jpg',b) if b is not None else (False,None)
        result['opencv_jpeg_reproduction'][str(i)]=sha(jpg.tobytes()) if ok else None
    exact=(not proc.returncode and not result['ffmpeg_diagnostics'] and v['pix_fmt']=='yuv420p' and tick==[old,new] and len(proc.stdout)==stride*2 and all(it['exact'] for it in result['cross_backend_luma'].values()) and result['cross_backend_luma'][str(idx)]['opencv_sha']!=result['cross_backend_luma'][str(idx-1)]['opencv_sha'] and result['opencv_jpeg_reproduction'][str(idx)]==row['evidence_frame_sha256'] and result['opencv_jpeg_reproduction'][str(idx-1)]!=row['evidence_frame_sha256'])
    result['exact_luma_and_jpeg_chain']=exact
    result['independent_full_jpeg_exact_v4']=r['exact_independent_jpeg_pts_binding']=='True'
    result['classification']='TECHNICALLY_RECONCILED' if exact or result['independent_full_jpeg_exact_v4'] else 'NEEDS_INDEPENDENT_RECONCILIATION'
    return result
cases=load_catalog(Path.cwd())
holds=csvrows(V4/'PTS_HOLD_RESOLUTION.csv')
assert len(cases)==60 and len(holds)==38 and holds[0]['case_id']=='ERR_044'
with concurrent.futures.ThreadPoolExecutor(3) as ex:
 keys=sorted({r['source_video_path'] for r in cases.values()});vids=dict(zip(keys,ex.map(video,keys)))
 print('live source matching',sum(vids[k]['hash']==next(r['source_video_sha256'] for r in cases.values() if r['source_video_path']==k) for k in keys),len(keys),flush=True)
 results=list(ex.map(context,holds))
(OUT/'11_PTS_RECONCILIATION_RECEIPTS.json').write_text(json.dumps({'method':'Exact SHA-bound OpenCV archived JPEG reproduction plus distinct adjacent native FFmpeg decoded Y-plane signatures. FFmpeg selects both absolute PTS ticks; no visual threshold or frame-rate calculation used. Operational holds remain unchanged.','receipts':results},indent=2),encoding='utf-8')
print('summary',collections.Counter((r['classification'],r.get('exact_luma_and_jpeg_chain')) for r in results),flush=True)
print('ERR_044',results[0],flush=True)
