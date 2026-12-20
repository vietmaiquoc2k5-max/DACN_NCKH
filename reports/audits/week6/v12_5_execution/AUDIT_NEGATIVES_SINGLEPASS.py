"""Single-decode technical audit: FFprobe packet inventory and FFmpeg native frame PTS."""
import csv
import hashlib
import json
import re
import shutil
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from fractions import Fraction
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
LEDGER=OUT.parent/'v12_4_recovery_closure/HISTORICAL_EXPOSURE_RECOVERY.csv'
RAW=ROOT/'.tools/v125-negative-singlepass'
RESULTS=OUT/'raw/negative_singlepass'
HOLD={'VN_NEG_44','VN_NEG_45','VN_NEG_47','VN_NEG_48','VN_NEG_49'}
FRAME=re.compile(r'n:\s*(\d+)\s+pts:\s*(-?\d+)\s+pts_time:\S+\s+duration:\s*(\d+)')
BASE=re.compile(r'config in time_base:\s*(\d+/\d+)')


def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda:stream.read(1024*1024),b''):
            digest.update(data)
    return digest.hexdigest()


def call(command, out, err, timeout):
    with out.open('wb') as stdout, err.open('wb') as stderr:
        try:
            return subprocess.run(command,stdout=stdout,stderr=stderr,timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            return None


def audit(row):
    key=row['video_id']
    source=ROOT/'datasets/negative_videos'/f'{key}.mp4'
    directory=RAW/key
    directory.mkdir(exist_ok=False)
    expected=row['current_cohort_sha256'] or row['history_sha256']
    before=sha(source)
    result=dict(video_id=key,source_sha256=before,expected_sha256=expected,
                bytes=source.stat().st_size,policy='FFPROBE_PACKET_AND_FFMPEG_NATIVE_SHOWINFO_V1')
    if before!=expected:
        return {**result,'decode_status':'SOURCE_MISMATCH','technical_seconds':0}
    packet_file, p_err=directory/'packets.json',directory/'probe.stderr'
    progress, decode_log=directory/'progress.log',directory/'decode.stderr'
    packet_cmd=[shutil.which('ffprobe'),'-v','warning','-select_streams','v:0','-show_packets',
       '-show_entries','stream=codec_name,width,height,nb_frames,time_base,start_pts,duration_ts,avg_frame_rate:format=format_name:packet=pts,duration,flags',
       '-of','json',str(source)]
    decoder_cmd=[shutil.which('ffmpeg'),'-nostdin','-nostats','-hide_banner','-loglevel','level+info','-xerror',
       '-copyts','-threads','2','-i',str(source),'-map','0:v:0','-filter_threads','1',
       '-vf','showinfo=checksum=0','-fps_mode','passthrough','-an','-f','null','-','-progress','pipe:1']
    packet_rc=call(packet_cmd,packet_file,p_err,120)
    decode_rc=call(decoder_cmd,progress,decode_log,480)
    reasons=[]
    if packet_rc!=0: reasons.append('PACKET_PROBE_TIMEOUT_OR_FAILURE')
    if decode_rc!=0: reasons.append('FULL_DECODE_TIMEOUT_OR_FAILURE')
    if 'progress=end' not in progress.read_text(errors='replace'): reasons.append('TERMINAL_PROGRESS_ABSENT')
    warnings=[]
    count=0
    first=None
    last=None
    decoded=Counter()
    bases=set()
    contiguous=True
    with decode_log.open(encoding='utf-8',errors='replace') as f:
        for line in f:
            if ('[warning]' in line or '[error]' in line or '[fatal]' in line) and len(warnings)<15:
                warnings.append(line.strip().split('] ',1)[-1])
            if m:=BASE.search(line):
                bases.add(m[1])
            if m:=FRAME.search(line):
                index, pts, span=map(int,m.groups())
                contiguous &= index==count and span>0 and (last is None or last==pts)
                if first is None: first=pts
                last=pts+span
                count+=1
                decoded[pts]+=1
    warnings.extend(p_err.read_text(errors='replace').splitlines()[:8])
    if warnings: reasons.append('DECODER_OR_PROBE_DIAGNOSTICS')
    if not count or not contiguous: reasons.append('NONCONTIGUOUS_NATIVE_FRAME_PTS')
    try:
        metadata=json.loads(packet_file.read_bytes())
        stream,=metadata['streams']
        packets=metadata['packets']
        pts_counter=Counter(int(pkt['pts']) for pkt in packets)
        if pts_counter!=decoded or any('C' in pkt.get('flags','') for pkt in packets):
            reasons.append('PACKET_FRAME_PTS_OR_CORRUPTION_MISMATCH')
        if stream.get('nb_frames') not in (None,'N/A') and int(stream['nb_frames'])!=count:
            reasons.append('HEADER_FRAME_COUNT_MISMATCH')
        scale=Fraction(stream['time_base'])
        if bases!={stream['time_base']} or int(stream['start_pts'])!=first or int(stream['duration_ts'])!=last-first:
            reasons.append('STREAM_DURATION_OR_TIMEBASE_MISMATCH')
        result.update(container=metadata['format']['format_name'],codec=stream['codec_name'],fps=stream['avg_frame_rate'],
                      time_base=stream['time_base'],first_pts=first,end_pts=last,packet_count=len(packets),
                      decoded_frame_count=count,decoded_duration_seconds=float((last-first)*scale))
    except (ValueError, KeyError, TypeError, ZeroDivisionError):
        reasons.append('INCOMPLETE_PACKET_OR_TIMELINE_EVIDENCE')
    after=sha(source)
    if before!=after:reasons.append('SOURCE_CHANGED')
    result.update(source_after_sha256=after,packet_exit=packet_rc,decoder_exit=decode_rc,
                  diagnostics=warnings[:6],reasons=reasons,
                  artifact_sha256={p.name:sha(p) for p in (packet_file,p_err,progress,decode_log)},
                  decode_status='NEEDS_REVIEW' if reasons else 'TECHNICAL_PASS',
                  technical_seconds=result.get('decoded_duration_seconds',0) if not reasons else 0)
    return result


def main():
    with LEDGER.open(encoding='utf-8-sig',newline='') as f:
        rows=[r for r in csv.DictReader(f) if r['disposition']=='OUTSIDE_CURRENT_COHORT' or r['video_id'] in HOLD]
    assert len(rows)==53
    RAW.mkdir(parents=True,exist_ok=True)
    RESULTS.mkdir(parents=True,exist_ok=True)
    rows.sort(key=lambda r:(ROOT/'datasets/negative_videos'/f"{r['video_id']}.mp4").stat().st_size)
    workers=4
    with ThreadPoolExecutor(max_workers=workers) as executor:
        work={executor.submit(audit,r):r['video_id'] for r in rows}
        for future in as_completed(work):
            key=work[future]
            try:
                record=future.result()
            except (OSError, RuntimeError, ValueError) as error:
                record=dict(video_id=key,decode_status='NOT_VERIFIED',technical_seconds=0,reasons=[type(error).__name__])
            (RESULTS/(key+'.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
            print(key,record['decode_status'],','.join(record.get('reasons',[])),flush=True)


if __name__=='__main__':
    main()

