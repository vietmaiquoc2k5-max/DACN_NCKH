"""Probe five pinned negative videos; write technical records only."""
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'raw'
ROOT = OUT.parents[4]
sys.path.insert(0, str(ROOT))
from src.video_audit_v2 import audit_video


def main():
    source = ROOT / 'reports/audits/week6/scientific_technical_closure/NEGATIVE_GT_BLOCKERS.csv'
    with source.open(encoding='utf-8-sig', newline='') as stream:
        targets = {row['video_id']: row for row in csv.DictReader(stream)}
    ffmpeg, ffprobe = (shutil.which(tool) for tool in ('ffmpeg', 'ffprobe'))
    if not ffmpeg or not ffprobe:
        raise RuntimeError('FFmpeg and ffprobe must be available')
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    output = OUT / 'EOF'
    output.mkdir(exist_ok=False)
    compact = []
    keys = ('video_id', 'source_path', 'source_sha256', 'source_sha256_after_decode', 'sha256_verified',
            'decode_status', 'reason_code', 'ffprobe_nb_read_packets', 'ffprobe_nb_read_frames',
            'opencv_actual_decoded_frames', 'duration_seconds', 'duration_exact_rational',
            'stream_start_pts', 'time_base', 'tool_versions', 'artifact_sha256')
    for suffix in (44, 45, 47, 48, 49):
        video = f'VN_NEG_{suffix:02}'
        prev = targets[video]
        source_entry = dict(video_id=video, relative_path=f'datasets/negative_videos/{video}.mp4',
                            sha256=prev['source_sha256'])
        try:
            record = audit_video(source_entry, ROOT, output / video, ffmpeg, ffprobe, timeout=300)
        except (OSError, ValueError, RuntimeError) as error:
            compact.append(dict(video_id=video, decode_status='NOT_VERIFIED', reason_code=type(error).__name__))
            continue
        summary = {k: record.get(k) for k in keys}
        summary['prior_decode_status'] = prev['decode_status']
        summary['tools'] = {
            tool: dict(exit_code=data['exit_code'], stderr_nonempty=bool(data['stderr'].strip()),
                       first_diagnostic_lines=data['stderr'].splitlines()[:5])
            for tool, data in record['tools'].items()
        }
        compact.append(summary)
        print(video, record['decode_status'], record['reason_code'], flush=True)
    assert len(compact) == 5
    (OUT / 'NEGATIVE_EOF_RESULTS.json').write_text(
        json.dumps(dict(head=head, rows=compact, admissible_seconds_added=0), indent=2) + '\n',
        encoding='utf-8')
    return int(any(row['decode_status'] == 'NOT_VERIFIED' for row in compact))


if __name__ == '__main__':
    sys.exit(main())

