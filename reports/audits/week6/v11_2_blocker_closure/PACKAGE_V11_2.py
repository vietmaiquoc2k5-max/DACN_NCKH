"""Assemble the V11.2 blocker evidence, with fixed copies of referenced prior receipts."""
import csv
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
WEEK6 = OUT.parent
V111 = WEEK6 / 'v11_1_scientific_closure_20261219'
RAW = OUT / 'raw'
TARGET = ROOT / 'week6_v11_2_blocker_closure_evidence.zip'


def git(*argv):
    return subprocess.check_output(['git', *argv], cwd=ROOT)


def sha(content):
    return hashlib.sha256(content).hexdigest()


def value(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def textfile(path):
    raw = path.read_bytes()
    return raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')


def code(name):
    return int(textfile(RAW / (name + '.exit')).strip())


def write(name, contents):
    (OUT / name).write_text(contents, encoding='utf-8')


def collect():
    manifest_v111 = value(V111 / 'EVIDENCE_MANIFEST.json')
    existing = (
        'HUMAN_REVIEW_EXACT_ACTIONS.csv', 'ERROR_CATALOG_REVIEW_QUEUE.csv', 'SCIENTIFIC_GATE_STATUS.json',
        'published/AVI_CANONICAL_APPROVAL_PACKAGE.md', 'published/POS_08_AMENDMENT_BRIEF.md',
        'published/M0_PTS_LEDGER_V1_PROPOSAL.json', 'published/EXPOSURE_CLOSURE_PLAN.csv',
        'published/POSITIVE_GT_BLOCKERS.csv', 'published/NEGATIVE_GT_BLOCKERS.csv',
        'published/POSITIVE_PTS_READBACK.json', 'published/REPLAY_LINEAGE_RECEIPT.json',
        'published/fp32_BENCHMARK.json', 'published/BENCH_fp32.log', 'published/BENCH_fp32.exit',
        'raw/cpu/cpu_BENCHMARK.json', 'raw/CPU_BENCHMARK.log', 'raw/CPU.exit',
    )
    source = {}
    for relative in existing:
        artifact = V111 / relative
        data = artifact.read_bytes()
        pin = manifest_v111['files'][relative]
        assert pin['sha256'] == sha(data)
        published = 'reused_v11_1/' + ('CPU_REFERENCE_' if '/cpu/' in relative else '') + artifact.name
        assert published not in source
        source[published] = (data, pin['provenance'])
    return source


def summary():
    full_code = code('FULL')
    full_log = textfile(RAW / 'FULL.log')
    full_result = next((line.strip(' =') for line in reversed(full_log.splitlines())
                        if re.search(r'\b\d+ (passed|failed|skipped|errors?)', line)), 'Xem log gốc')
    head = git('rev-parse', 'HEAD').decode().strip()
    assert head == value(RAW / 'FULL.command.json')['head']
    assert not git('status', '--porcelain', '--untracked-files=no')
    gate = value(V111 / 'SCIENTIFIC_GATE_STATUS.json')
    dfire = value(OUT / 'DFIRE_MATERIALIZATION_RECEIPT.json') if code('DFIRE_MATERIALIZE') in (0, 2) else None
    if dfire:
        assert dfire['manifest_sha256'] == value(OUT / 'OWNER_DECISION_RECEIPT.json')['preview_sha256']
        counts = dfire['loader'].get('splits', {})
        loader_lines = ', '.join(f"{split} {v['loader_images']}/{v['expected_images']} ảnh, "
                                 f"{v['loader_bbox']}/{v['expected_bbox']} bbox" for split, v in counts.items())
        if not loader_lines:
            loader_lines = 'Xem lỗi loader trong receipt'
        dataset_detail = f"Đã materialize {sum(dfire['images'].values()):,} ảnh, {sum(dfire['bbox'].values()):,} bbox tại `{dfire['path']}`. {loader_lines}."
        dataset_status = 'PASS' if dfire['loader']['pass_counts'] else 'PARTIAL'
    else:
        dataset_detail = 'Materialization chưa thành công, xem raw/DFIRE_MATERIALIZE.log.'
        dataset_status = 'BLOCKED'
    eof_path = RAW / 'NEGATIVE_EOF_RESULTS.json'
    eof = value(eof_path)['rows'] if eof_path.exists() else []
    cpu_code = code('CPU')
    probe = value(RAW / 'CPU_PREFLIGHT.json') if (RAW / 'CPU_PREFLIGHT.json').exists() else {}
    if cpu_code == 0:
        cpu = value(RAW / 'cpu/cpu_BENCHMARK.json')
        cpu_source = 'V11.2'
        success = all(row['slowest_stream_fps'] >= 5 for row in cpu['rows'])
        cpu_state = 'PASS' if success else 'FAIL'
        cpu_summary = ' / '.join(f"{row['slowest_stream_fps']:.3f}" for row in cpu['rows'])
        cpu_detail = f'V11.2 mới: {cpu_summary} FPS/luồng chậm nhất, exit 0.'
    else:
        cpu = value(V111 / 'raw/cpu/cpu_BENCHMARK.json')
        cpu_source = 'V11.1 under high background load'
        cpu_state = 'BLOCKED'
        cpu_summary = ' / '.join(f"{row['slowest_stream_fps']:.3f}" for row in cpu['rows'])
        cpu_detail = f"Không có nghiệm thu CPU mới. Preflight exit {cpu_code}, mẫu {probe.get('samples', [])}. Mốc cũ dưới tải cao: {cpu_summary} FPS."
    gpu = value(V111 / 'published/fp32_BENCHMARK.json')
    data = []
    for backend, snap, sample_source in [('OpenVINO CPU FP32',cpu,cpu_source),('TensorRT GPU FP32',gpu,'Geometry149 publication')]:
        for row in snap['rows']:
            data.append(dict(backend=backend,evidence=sample_source,source_commit=snap['source_commit'],
                             checkout_head=snap['checkout_head'],**row))
    with (OUT / 'CPU_GPU_FPS.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    eof_lines = []
    for record in eof:
        details = record.get('tools', {})
        exits = [details.get(tool, {}).get('exit_code') for tool in ('counts','timeline','ffmpeg')]
        first = next((t for d in details.values() for t in d.get('first_diagnostic_lines', [])), 'Xem receipt')
        first = re.sub(r'\[.*? @ (?:0x)?[0-9a-fA-F]+\] ', '', first)
        eof_lines.append(f"| {record['video_id']} | {record['decode_status']} | {exits} | {first.replace('|','/')} |")
    eof_table = '\n'.join(eof_lines) or '| N/A | NOT VERIFIED | — | Xem log |'
    write('WEEK6_V11_2_REPORT.md',f"""# FireWatch V11.2 — Chốt các blocker Tuần 6

Branch `week6/technical-closure-20261208`, HEAD `{head}`. Không có publication commit V11.2. Chủ dự án đã phê duyệt materialize nội bộ bản strict và loader preflight. Canonical, chữ ký/permit và publication V11.2 vẫn chờ phê duyệt riêng.

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| D-Fire Clean V1 | {dataset_status} | {dataset_detail} Giữ PA1, 244 quyết định và quarantine. |
| Full regression trên HEAD | {'PASS' if full_code==0 else 'FAIL'} | {full_result}, exit {full_code}. Source sạch khi bắt đầu và kết thúc. |
| Browser acceptance | PASS đã có | 10/10 V11.1 trên cùng HEAD. Full suite dùng cấu hình riêng và các ca browser opt-in hiện để skip. |
| Video GT | BLOCKED | Chưa nhận canonical/independence/consensus mới. Gate 0/5 sự kiện dương và 0/13 video âm. |
| Negative exposure | BLOCKED | 0 / 18.000 giây đã nghiệm thu. Thiếu 18.000 giây. |
| Error Catalog | BLOCKED | 38 mapping đã lập ledger, chưa được phê duyệt. Giữ 22 submissions, 19 Test chỉ audit. 0/50 lỗi FP/FN đã nghiệm thu. |
| CPU OpenVINO | {cpu_state} | {cpu_detail} |
| GPU TensorRT FP32 | PASS đã có | 28,795 / 21,130 / 15,693 FPS ở luồng chậm nhất trong ba lượt AVI. Giữ nguyên bằng chứng. |
| Scientific Gate | BLOCKED | `phase_3_eligible=false`, kế thừa receipt V11.1. Lượt này chưa có input khoa học hợp lệ mới để chạy lại. |
| Operating Point, ablation và FAR–Recall–F1–Delay | NOT_RUN | Chờ Gate, trust và permit hợp lệ. FAR tại 0 giờ chưa xác định. |

## EOF đã kiểm tra

| Video | Verdict | Exit counts / timeline / decode | Chẩn đoán đầu tiên |
| --- | --- | --- | --- |
{eof_table}

Các lỗi decode và cảnh báo chưa phân loại giữ nguồn ngoài exposure. Raw stderr, progress, hash timeline và exit code kèm theo. Không thay nguồn/cohort hoặc làm mất bản review đã lưu.

## Hành động còn thiếu

- Duyệt canonical AVI POS_07/08/17/18 và triển khai đúng amendment POS_08. Xem `STUDIO_ACTIONS.md` cho lệnh, role, URL và thao tác cụ thể.
- Thu hồ sơ reviewer independence, chữ ký thật và adjudication. Duyệt nguồn held-out và hồ sơ quyền sử dụng rồi thu đủ 5 giờ. Xem `EXPOSURE_INTAKE_DECISIONS.md`.
- Người phê duyệt độc lập xử lý `M0_PTS_APPROVAL_LEDGER.csv`. Chỉ công nhận FP/FN khi có quyết định hợp lệ. Hoàn tất run/checkpoint lineage và production permit theo `ACCEPTANCE_INPUTS.md`.
- Nếu preflight CPU còn cao, thoát FC Online từ ứng dụng và để tải nền ổn định. Bản cài đặt `D:/32837/fczf.exe` và launcher có chữ ký Electronic Arts Korea LLC hợp lệ. Quan hệ tiến trình được ghi nhận, đường dẫn image của tiến trình đang chạy không đọc được qua CIM. Không suy ra đường dẫn chạy từ chữ ký đĩa.
- Duyệt manifest tệp bàn giao trước commit. Dataset nội bộ và tất cả raw media, DB, key, checkpoint, timeline lớn và cache nằm ngoài publication.
""")


def inventory():
    main = dict()
    for path in sorted(p for p in OUT.iterdir() if p.is_file() and p.name not in ('EVIDENCE_MANIFEST.json','PUBLICATION_SCOPE.txt')):
        main[path.name] = (path.read_bytes(), 'UNCOMMITTED_V11_2')
    for path in RAW.rglob('*'):
        if not path.is_file():
            continue
        rel = path.relative_to(OUT).as_posix()
        if '/EOF/' in rel and not (path.name.endswith('.stderr') or
                                   path.name in ('ffmpeg.stdout','counts.stdout','record.sha256')):
            continue
        if path.suffix not in {'.log','.json','.exit','.txt','.stdout','.stderr','.sha256'}:
            continue
        main[rel] = (path.read_bytes(), 'UNCOMMITTED_V11_2')
    files = '\n'.join(str(OUT.relative_to(ROOT).as_posix() + '/' + p) for p in sorted(main))
    text = ('Explicit candidate file scope for an owner-approved V11.2 evidence-only commit.\n'
            'Retain current tracked code and live data. Review manifest and artifact scope before staging.\n\n'
            + files + '\n' + OUT.relative_to(ROOT).as_posix() + '/PUBLICATION_SCOPE.txt\n'
            + OUT.relative_to(ROOT).as_posix() + '/EVIDENCE_MANIFEST.json\n')
    write('PUBLICATION_SCOPE.txt',text)
    main['PUBLICATION_SCOPE.txt'] = (text.encode(), 'UNCOMMITTED_V11_2')
    return main


def package():
    summary()
    files = {**inventory(), **collect()}
    for name, (data, origin) in files.items():
        assert Path(name).suffix.lower() not in {'.db','.sqlite3','.zip','.mp4','.avi','.engine','.pt','.bundle'}
        encoding = 'utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
        text = data.decode(encoding, errors='replace')
        assert not re.search(r'-----BEGIN [A-Z ]*PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{30,}|ghp_[A-Za-z0-9]{32,}|Authorization:\s*Bearer\s+\S+', text, re.I), name
    manifest = dict(publication='UNCOMMITTED',week=6,head=git('rev-parse','HEAD').decode().strip(),files={
        name:dict(sha256=sha(data),bytes=len(data),provenance=origin) for name,(data,origin) in files.items()})
    serialized = json.dumps(manifest, indent=2) + '\n'
    write('EVIDENCE_MANIFEST.json', serialized)
    with zipfile.ZipFile(TARGET, 'x', zipfile.ZIP_DEFLATED) as z:
        for name,(data,_) in sorted(files.items()):
            z.writestr(name,data)
        z.writestr('EVIDENCE_MANIFEST.json',serialized)
    with zipfile.ZipFile(TARGET) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == {*files,'EVIDENCE_MANIFEST.json'}
        for name, pin in manifest['files'].items():
            assert sha(z.read(name)) == pin['sha256']
    print(json.dumps(dict(zip=str(TARGET), crc='PASS', sha256=sha(TARGET.read_bytes()),
                          entries=len(files)+1, bytes=TARGET.stat().st_size), indent=2))


if __name__ == '__main__':
    package()

