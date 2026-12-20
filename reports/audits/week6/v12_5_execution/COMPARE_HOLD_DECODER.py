import csv, json, re, shutil, subprocess
from pathlib import Path
o=Path('reports/audits/week6/v12_5_execution')
ff=shutil.which('ffmpeg')
results=[]
for id in (44,45,47,48,49):
    video=f'VN_NEG_{id}'
    command=[ff,'-nostdin','-v','warning','-xerror','-c:v','h264_cuvid','-i',f'datasets/negative_videos/{video}.mp4',
             '-map','0:v:0','-an','-fps_mode','passthrough','-f','null','-','-progress','pipe:1']
    try:
        r=subprocess.run(command,capture_output=True,timeout=180)
        stdout=r.stdout.decode(errors='replace')
        stderr=r.stderr.decode(errors='replace')
        frames=re.findall(r'^frame=(\d+)\s*$',stdout,re.M)
        summary=dict(video_id=video,decoder='h264_cuvid',exit_code=r.returncode,
            terminal_progress='progress=end' in stdout,frames=int(frames[-1]) if frames else None,
            first_diagnostic_lines=stderr.splitlines()[:5],tested_command=command[1:])
    except subprocess.TimeoutExpired:
        summary=dict(video_id=video,decoder='h264_cuvid',exit_code=None,terminal_progress=False,frames=None,
                     first_diagnostic_lines=['Timed out after 180 seconds'],tested_command=command[1:])
    results.append(summary)
    print(video,summary['exit_code'],summary['frames'],flush=True)
    (o/'raw/INDEPENDENT_DECODER_RESULTS.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
