"""Fresh technical examination of the pinned recovery set; source bytes read-only."""
import csv
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from src.video_audit_v2 import audit_video, resume_record

LEDGER = OUT.parent / 'v12_4_recovery_closure/HISTORICAL_EXPOSURE_RECOVERY.csv'
VIDEO = ROOT / 'datasets/negative_videos'
RAW = ROOT / '.tools/v125-negative-eof'
HOLD = {'VN_NEG_44','VN_NEG_45','VN_NEG_47','VN_NEG_48','VN_NEG_49'}
FIELDS = ('video_id','source_sha256','file_size_bytes','sha256_verified','decode_status','reason_code',
          'duration_seconds','duration_exact_rational','time_base','stream_start_pts','ffprobe_nb_read_packets',
          'ffprobe_nb_read_frames','opencv_actual_decoded_frames')


def execute(row):
    name = row['video_id']
    entry = {'video_id': name, 'relative_path': f'datasets/negative_videos/{name}.mp4',
             'sha256': row['current_cohort_sha256'] or row['history_sha256']}
    dest = RAW / name
    if (dest / 'record.sha256').is_file():
        record = resume_record(dest, entry, ROOT)
    else:
        record = audit_video(entry, ROOT, dest, shutil.which('ffmpeg'), shutil.which('ffprobe'), timeout=420)
    summary = {key: record.get(key) for key in FIELDS}
    summary.update({key+'_exit': val['exit_code'] for key, val in record['tools'].items()})
    summary['diagnostics'] = ' | '.join(dict.fromkeys(
        line.split('] ',1)[-1] for t in record['tools'].values() for line in t['stderr'].splitlines()[:4]))[:600]
    if (dest / 'counts.stdout').is_file():
        try:
            info = json.loads((dest / 'counts.stdout').read_bytes())
            stream = info.get('streams', [{}])[0]
            summary.update(container=info.get('format',{}).get('format_name'), codec=stream.get('codec_name'),
                           width=stream.get('width'), height=stream.get('height'), fps=stream.get('avg_frame_rate'))
        except (ValueError, IndexError):
            pass
    print(name, summary['decode_status'], summary['reason_code'], flush=True)
    return summary


def main():
    with LEDGER.open(encoding='utf-8-sig', newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['disposition'] == 'OUTSIDE_CURRENT_COHORT' or r['video_id'] in HOLD]
    assert len(rows) == 53
    RAW.mkdir(parents=True, exist_ok=True)
    rows.sort(key=lambda row: (VIDEO / (row['video_id'] + '.mp4')).stat().st_size, reverse=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {r['video_id']: pool.submit(execute, r) for r in rows}
        for name, future in futures.items():
            try:
                item = future.result()
            except (OSError, ValueError, RuntimeError) as error:
                item = dict(video_id=name, decode_status='NOT_VERIFIED', reason_code=type(error).__name__)
            (OUT / 'raw/negative_results').mkdir(exist_ok=True)
            (OUT / 'raw/negative_results' / (name+'.json')).write_text(json.dumps(item,indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()

