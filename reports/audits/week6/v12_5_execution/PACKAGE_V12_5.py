"""Finish V12.5 receipts and package compact, sanitized evidence."""
import csv
import difflib
import hashlib
import json
import re
import subprocess
import zipfile
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from AUDIT_NEGATIVES_SINGLEPASS import FRAME

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
WEEK=OUT.parent
RAW=OUT/'raw'
ZIP=ROOT/'week6_v12_5_execution_evidence.zip'
PREVIOUS=ROOT/'week6_v12_4_recovery_closure_evidence.zip'
BASE='6712714cc8b5078e17577a858578ac6be965ee32'
HOLD={'VN_NEG_44','VN_NEG_45','VN_NEG_47','VN_NEG_48','VN_NEG_49'}
ADDED=('ground_truth_studio/m0_pts_approval.py','src/scientific_gate_scope.py',
       'scripts/run_week6_event_validation.py','tests/test_week6_v125_execution.py')
TRACKED=('ground_truth_studio/app.py','ground_truth_studio/m0_page.py','ground_truth_studio/m0_reviews.py',
         'scripts/run_week6_ablation.py','scripts/validate_week6_gate.py','scripts/week6/provision_trust_root.py',
         'src/trust_verifier.py','tests/test_week6_ablation_execution_guard.py','tests/test_week6_trust_verifier.py')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    data=path.read_bytes()
    return data.decode('utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')


def doc(path):
    return json.loads(read(path))


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def emit(name, value):
    (OUT/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def table(name, records):
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        keys=list(dict.fromkeys(k for r in records for k in r))
        w=csv.DictWriter(f,fieldnames=keys)
        w.writeheader()
        w.writerows(records)


def run_status(name):
    exit_file=RAW/f'{name}.exit'
    if not exit_file.exists():
        return 'NOT_RUN_OR_PENDING', 'exit unavailable'
    code=int(read(exit_file).strip())
    lines=read(RAW/f'{name}.log').splitlines()
    result=next((line.strip(' =') for line in reversed(lines) if re.search(r'\b\d+ (passed|failed|skipped|errors?)\b',line)), '')
    skipped_only = bool(re.match(r'^\d+ skipped\b',result))
    if code:
        status = 'FAIL'
    elif skipped_only or not result:
        status = 'NOT_RUN'
    elif name == 'BROWSER' and not re.search(r'\b10 passed\b', result):
        status = 'PARTIAL'
    else:
        status = 'PASS'
    return status, f'{result}, exit {code}'.lstrip(', ')


def processing():
    ledger={r['video_id']:r for r in rows(WEEK/'v12_4_recovery_closure/HISTORICAL_EXPOSURE_RECOVERY.csv')}
    subset={k:r for k,r in ledger.items() if r['disposition']=='OUTSIDE_CURRENT_COHORT' or k in HOLD}
    outcomes={path.stem:doc(path) for path in (RAW/'negative_singlepass').glob('VN_NEG_*.json')}
    assert set(outcomes)==set(subset), (len(outcomes),len(subset))
    assert len(subset)==53
    alt=doc(RAW/'INDEPENDENT_DECODER_RESULTS.json') if (RAW/'INDEPENDENT_DECODER_RESULTS.json').is_file() else []
    independent={x['video_id']:x for x in alt}
    overlap_path=OUT/'NEAR_DUPLICATE_TRIAGE.json'
    duplicate_pairs=doc(overlap_path)['pairs'] if overlap_path.is_file() else []
    similar={}
    for pair in duplicate_pairs:
        similar.setdefault(pair['first'],[]).append(pair['second'])
        similar.setdefault(pair['second'],[]).append(pair['first'])
    technical_rows=[]
    provenance=[]
    queue=[]
    for key,r in sorted(subset.items()):
        v=outcomes[key]
        hw=independent.get(key,{})
        technical_rows.append(dict(video_id=key,technical_status=v['decode_status'],
            decoded_frame_count=v.get('decoded_frame_count'),packet_count=v.get('packet_count'),
            time_base=v.get('time_base'),first_pts=v.get('first_pts'),end_pts=v.get('end_pts'),
            codec=v.get('codec'),container=v.get('container'),fps=v.get('fps'),
            source_sha256=v.get('source_sha256'),source_after_sha256=v.get('source_after_sha256'),
            decoder_exit=v.get('decoder_exit'),packet_exit=v.get('packet_exit'),
            decoded_duration_seconds=v.get('decoded_duration_seconds'),technical_seconds=v.get('technical_seconds',0),
            reasons=' | '.join(v.get('reasons',[])),diagnostics=' | '.join(v.get('diagnostics',[])),
            independent_decoder=hw.get('decoder'),independent_exit=hw.get('exit_code'),
            independent_frames=hw.get('frames'),independent_end=hw.get('terminal_progress'),
            scientific_disposition='KEEP_TECHNICAL_HOLD' if key in HOLD else r['eligible_for_cohort_proposal']))
        provenance.append(dict(video_id=key,expected_sha256=r['current_cohort_sha256'] or r['history_sha256'],
            sha_match_on_source_being_processed=v.get('source_sha256')==v.get('expected_sha256') and bool(v.get('source_sha256')),
            original_frame_split=r['vn_frame_split_by_id'],m0_exact_sha_split=r['m0_audit_split_same_sha'],
            historical_rights=r['historical_rights_evidence'],self_capture='NOT_VERIFIED',
            physical_independence='NOT_VERIFIED',visual_triage_matches=' | '.join(similar.get(key,[])),
            has_locked_review=r['locked_review_exists'],historical_attested_sec=r['history_attested_s'],
            proposal_eligible=False))
        queue.append(dict(video_id=key,existing_review=r['locked_review_exists'],release='BLOCKED',
            owner_action='Resolve decode/source hash first' if key in HOLD else 'Resolve split provenance and rights before blind assignment',
            reviewer_action='Reuse eligible locked review after clearance' if r['locked_review_exists']=='True' else
                'Assign human review only after candidate clearance', accepted_seconds=0))
    table('NEGATIVE_SOURCE_TECHNICAL_RESULTS.csv', technical_rows)
    table('NEGATIVE_SOURCE_PROVENANCE.csv',provenance)
    table('NEGATIVE_REVIEW_QUEUE.csv',queue)
    outside={key:r for key,r in subset.items() if r['disposition']=='OUTSIDE_CURRENT_COHORT'}
    summary=dict(historical_candidate_seconds=19044.435984,outside_match_count=len(outside),
        present_outside_historical_seconds=float(sum(Decimal(r['history_candidate_s']) for r in outside.values())),
        processed_attempt_count=len(outcomes),outside_technical_passes=sum(outcomes[key]['decode_status']=='TECHNICAL_PASS' for key in outside),
        outside_technical_seconds=sum(outcomes[k].get('technical_seconds',0) for k in outside),
        current_cohort_inherited_technical_seconds=1197.36,proposable_seconds=0,accepted_seconds=0,target_seconds=18000,
        remaining_seconds=18000,far=None,action='Resolve existing cross-split references and provenance before acquisition.')
    emit('PROPOSED_NEGATIVE_COHORT.json',dict(status='HOLD_NO_MEMBERSHIP_CHANGE',admitted=[],
        screened_outside_ids=sorted(outside),source_hold_ids=sorted(HOLD),
        reason='Cross-split references and unverified physical independence/rights; candidate decode is separate.',
        eligible_proposal_seconds=0))
    emit('NEGATIVE_EXPOSURE_SHORTFALL.json',summary)
    return summary


def recheck_native_pts():
    ledger=rows(WEEK/'v11_2_blocker_closure/M0_PTS_APPROVAL_LEDGER.csv')
    pin_checks={r['case_id']:r for r in rows(OUT/'M0_PTS_REVALIDATION.csv')}
    by_video={}
    for row in ledger:
        by_video.setdefault(row['video_id'],[]).append(row)
    result=[]
    for video, mappings in sorted(by_video.items()):
        receipt=doc(RAW/'negative_singlepass'/f'{video}.json')
        ordinals={int(row['archived_frame']) for row in mappings}
        trace=ROOT/'.tools/v125-negative-singlepass'/video/'decode.stderr'
        pts_by_ordinal={}
        if trace.is_file():
            with trace.open(encoding='utf-8',errors='replace') as stream:
                for line in stream:
                    match=FRAME.search(line)
                    if match and (ordinal:=int(match[1])) in ordinals:
                        pts_by_ordinal[ordinal]=int(match[2])
        scale=Fraction(receipt['time_base']) if receipt.get('time_base') else None
        for row in mappings:
            pins=pin_checks[row['case_id']]
            pts=pts_by_ordinal.get(int(row['archived_frame']))
            native=pts*scale if pts is not None and scale else None
            proposed=Decimal(row['proposed_native_pts_s'])
            rounding=Fraction(Decimal(1).scaleb(proposed.as_tuple().exponent))/2
            compatible=native is not None and abs(native-Fraction(proposed))<=rounding
            proposal_ticks=Fraction(proposed)/scale if scale else None
            archived_ticks=Fraction(row['archived_pts_s'])/scale if scale else None
            tick_error=proposal_ticks-pts if proposal_ticks is not None and pts is not None else None
            archived_tick=round(archived_ticks) if archived_ticks is not None else None
            native_delta_matches=(archived_tick is not None and pts is not None
                                  and abs(archived_ticks-archived_tick)<Fraction(1,2)
                                  and archived_tick+int(row['delta_ticks'])==pts)
            native_tick_matches=tick_error is not None and abs(tick_error)<Fraction(1,2)
            exact_pins=all(pins[key]=='True' for key in ('source_matches','evidence_frame_matches','ordinal_matches'))
            independent=native_tick_matches and native_delta_matches and exact_pins and receipt['decode_status']=='TECHNICAL_PASS'
            result.append(dict(case_id=row['case_id'],video_id=video,archived_frame=row['archived_frame'],
                archived_pts_s=row['archived_pts_s'],proposed_native_pts_s=proposed,
                native_pts=pts,native_time_base=scale,native_exact_seconds=native,
                source_sha256=row['source_sha256'],evidence_frame_sha256=row['evidence_frame_sha256'],
                pins_match=exact_pins,within_ledger_display_precision=compatible,
                proposed_minus_native_ticks=tick_error,archived_tick_plus_delta_matches=native_delta_matches,
                verdict='MATCH' if independent else 'PENDING_TIMELINE_RECONCILIATION',
                signed_approval_status='PENDING'))
    assert len(result)==38
    table('M0_NATIVE_PTS_READBACK.csv',result)
    return sum(row['verdict']=='MATCH' for row in result)


def pack():
    assert git('rev-parse','HEAD').decode().strip()==BASE
    before=digest(PREVIOUS.read_bytes())
    assert before=='9499ee2e11737cd21c482f3362ecb805483ee06a961c5b25ef00f17e503c0508'
    commands=doc(RAW/'COMMANDS.json')
    for rec in commands['source']:
        assert digest(Path(rec['Path']).read_bytes()).upper()==rec['Hash']
    assert subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True).returncode==0
    summary=processing()
    native_pts_matches=recheck_native_pts()
    gate=doc(OUT/'SCIENTIFIC_GATE_RESULT.json')
    assert gate['phase_3_eligible'] is False
    preservation=doc(OUT/'REVIEW_PRESERVATION_RECEIPT.json')
    review_bytes_match=all(r['same_bytes'] and r['active_sidecar_count']==0
                          for r in preservation['records'])
    completed=[
        dict(task='48 negatives + 5 technical holds',status='PARTIAL',
             evidence=f"{summary['processed_attempt_count']} attempted; {summary['outside_technical_passes']}/48 technical pass; 0 proposable and accepted seconds"),
        dict(task='Human review',status='PARTIAL',evidence='Unsigned coordinator preview only; no draft overwritten or new submission'),
        dict(task='Review preservation',status='VERIFIED' if review_bytes_match else 'NOT_VERIFIED',
             evidence='Current Studio and M0 SQLite bytes checked against V12.4; see preservation receipt'),
        dict(task='PTS Studio import',status='IMPLEMENTED',evidence='Pinned signed receipt, exact case, replay guard and per-case audit; no production import'),
        dict(task='Archived PTS recheck',status='VERIFIED' if native_pts_matches==38 else 'PARTIAL',
             evidence=f'{native_pts_matches}/38 mappings matched fresh native PTS at the unambiguous native tick and archived delta; no signed approvals'),
        dict(task='Checkpoint lineage',status='PARTIAL',evidence='M0 and Strategy C pins/config/log evidence; no verified B2 or authoritative run/split/permit binding'),
        dict(task='D-Fire provenance',status='PARTIAL',evidence='752 rows bound to strict manifest across 257 groups; requires owner provenance/rights decision'),
        dict(task='Official event tooling',status='PARTIAL',evidence='Validation scorer, OP selection/lock and checked FAR-Delay plot for pinned complete detection traces; official detector trace capture and independent Test authorization pending'),
        dict(task='Scientific Gate',status='BLOCKED',evidence='phase_3_eligible=false, 0 seconds accepted'),
        dict(task='Official experiments',status='NOT_RUN',evidence='Gate and permit unavailable'),
    ]
    for stage in ('TARGETED','FULL','BROWSER','OPENVINO'):
        status,detail=run_status(stage)
        completed.append(dict(task=stage,status=status,evidence=detail))
    if (RAW/'BROWSER_RETRY.exit').exists():
        status,detail=run_status('BROWSER_RETRY')
        completed.append(dict(task='Browser retry (one node)',status=status,evidence=detail))
    table('COMPLETED_TASKS.csv',completed)
    table('ACCEPTANCE_MATRIX.csv',completed)
    d=git('diff',BASE,'--',*TRACKED)
    for path in ADDED:
        addition=''.join(difflib.unified_diff([], (ROOT/path).read_text(encoding='utf-8').splitlines(keepends=True),
                                              fromfile='/dev/null',tofile='b/'+path))
        d+=(f'diff --git a/{path} b/{path}\nnew file mode 100644\n'+addition).encode()
    (OUT/'SOURCE.diff').write_bytes(d)
    (OUT/'WEEK6_V12_5_EXECUTION_REPORT.md').write_text(f"""# FireWatch Week 6 V12.5

Nhánh `week6/technical-closure-20261208`, baseline `{BASE}`. Source và bằng chứng mới **LOCAL_UNCOMMITTED**.

| Hạng mục | Kết quả | Bằng chứng |
| --- | --- | --- |
""" + '\n'.join(f"| {r['task']} | {r['status']} | {r['evidence']} |" for r in completed)+f"""

Nguồn ngoài cohort có **{summary['present_outside_historical_seconds']:.6f} giây lịch sử** trên tệp đã xác định. Full-pass showinfo native kết hợp với packet metadata FFprobe ghi nhận **{summary['outside_technical_seconds']:.6f} giây đạt điều kiện kỹ thuật** ở {summary['outside_technical_passes']}/48 ca. Các lỗi/count/EOF/PTS và NVDEC đối chiếu được lưu riêng. Kiểm tra near-duplicate bằng fingerprint mẫu là triage; các tham chiếu Train/Test, quyền sử dụng, nguồn tự quay và độc lập vật lý cần được xử lý trước khi trình cohort. **0 giây** đề xuất và **0/18.000 giây** được nghiệm thu.

Không phát hành chữ ký hay permit. Kết quả event hiện chỉ được xác minh bằng fixture kỹ thuật. Tái sử dụng source, export đã khóa và không chấm lại backup V12.4. Giữ nguyên Rounding95, Geometry149, PA1, 653 nhóm cách ly, benchmark và bản ZIP V12.4.
""",encoding='utf-8')
    files={p.relative_to(OUT).as_posix():p.read_bytes() for p in OUT.rglob('*') if p.is_file() and p.name not in
           {'SHA256SUMS.txt','PUBLICATION_MANIFEST.json'}}
    files['PUBLICATION_MANIFEST.json']=(json.dumps(dict(head=BASE,status='LOCAL_UNCOMMITTED',
        candidate_source=[dict(path=path,sha256=digest((ROOT/path).read_bytes())) for path in (*TRACKED,*ADDED)],
        evidence_paths=[(OUT.relative_to(ROOT)/name).as_posix() for name in
                        sorted([*files,'PUBLICATION_MANIFEST.json','SHA256SUMS.txt'])],
        preserved_v12_4_sha256=before),indent=2)+'\n').encode()
    files['SHA256SUMS.txt']=''.join(f'{digest(data)}  {name}\n' for name,data in sorted(files.items())).encode()
    for name,data in files.items():
        assert Path(name).suffix.lower() not in {'.sqlite','.sqlite3','.db','.mp4','.avi','.pem','.pt','.engine','.zip'}
        enc='utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'
        assert not re.search(r'-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{32,}|github_pat_[A-Za-z0-9_]{30,}',
                             data.decode(enc,errors='replace')),name
    with zipfile.ZipFile(ZIP,'x',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()): z.writestr(name,data)
    with zipfile.ZipFile(ZIP) as z:
        assert z.testzip() is None and set(z.namelist())==set(files)
        assert all(digest(z.read(n))==digest(data) for n,data in files.items())
    for name in ('PUBLICATION_MANIFEST.json','SHA256SUMS.txt'):
        (OUT/name).write_bytes(files[name])
    assert digest(PREVIOUS.read_bytes())==before
    print(json.dumps(dict(zip=str(ZIP),sha256=digest(ZIP.read_bytes()),entries=len(files),
                          bytes=ZIP.stat().st_size,crc='PASS',summary=summary),indent=2))


if __name__=='__main__':
    pack()

