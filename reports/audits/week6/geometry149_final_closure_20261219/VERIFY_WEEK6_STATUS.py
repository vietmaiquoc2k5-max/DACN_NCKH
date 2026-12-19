"""Read aggregate review progress and verify existing Week 6 evidence pins."""

import csv
import hashlib
import json
import sqlite3
import subprocess
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
DEST = Path(__file__).resolve().parent
PRIVATE = Path('D:/week4_private_human_review')
GATE = 'reports/audits/week6/v10_parallel_blocker_closure_20261219/SCIENTIFIC_GATE_STATUS.json'
SCIENCE = 'reports/audits/week6/scientific_technical_closure'
BENCH = 'reports/audits/week6/v10_4_codex_handoff_20261219'
V106 = 'e1382272d68e8f4a9099d23f500b02a81aa17fb2'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def committed(path, rev='HEAD'):
    return git('cat-file', 'blob', f'{rev}:{path}')


def write(name, value):
    (DEST / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


def stable_read(path, read):
    sidecars = [path.with_name(path.name + suffix) for suffix in ('-wal', '-shm', '-journal')]
    before = digest(path.read_bytes())
    assert not any(sidecar.exists() for sidecar in sidecars)
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        assert db.execute('PRAGMA quick_check').fetchall() == [('ok',)]
        summary = read(db)
        assert db.total_changes == 0
    assert not any(sidecar.exists() for sidecar in sidecars) and digest(path.read_bytes()) == before
    return {'database': path.name, 'file_sha256': before, 'file_unchanged': True, 'mode': 'ro/immutable with stable hash and no sidecars', **summary}


def video_progress(db):
    rows = db.execute("""SELECT COALESCE(json_extract(v.data,'$.kind'),'unknown'),s.slot,s.status,count(*)
                       FROM review_heads h JOIN review_sessions s ON s.id=h.review_id
                       LEFT JOIN videos v ON v.id=h.video_id GROUP BY 1,2,3 ORDER BY 1,2,3""").fetchall()
    return {'review_heads': [{'kind': kind, 'slot': slot, 'status': status, 'count': count}
                             for kind, slot, status, count in rows],
            'adjudication_rows': db.execute('SELECT count(*) FROM adjudications').fetchone()[0]}


def m0_progress(db):
    all_rows, unique_cases = db.execute('SELECT count(*),count(DISTINCT case_id) FROM revisions').fetchone()
    heads = db.execute("""SELECT r.case_id,r.status,r.payload,r.payload_sha256 FROM revisions r
                          WHERE r.revision=(SELECT max(h.revision) FROM revisions h
                                            WHERE h.case_id=r.case_id AND h.reviewer=r.reviewer)""").fetchall()
    decisions, states, cases = Counter(), Counter(), set()
    for case, status, payload, recorded in heads:
        assert digest(payload.encode()) == recorded
        record = json.loads(payload)
        assert record['status'] == status and record['case_id'] == case
        states[status] += 1
        if status == 'SUBMITTED':
            cases.add(case)
            decisions[record['semantic_decision']] += 1
    return {'revision_rows': all_rows, 'cases_seen': unique_cases, 'latest_review_head_counts': dict(states),
            'unique_cases_with_submitted_heads': len(cases), 'submitted_head_decisions': dict(decisions),
            'all_latest_head_payload_hashes_match': True,
            'scope': 'Private reviewer progress, separate from catalog acceptance'}


def replay_impact(expected_sha):
    path = ('reports/audits/week6/direct_remediation_v9_1_20261218T125000Z/'
            'STRICT_REPLAY_SELECTION.candidate.json')
    selection = committed(path)
    assert digest(selection) == expected_sha
    pins = {row['path'].removeprefix('datasets/dfire/'): row for row in json.loads(selection)['selected']}
    assert len(pins) == 463
    with (DEST / 'GEOMETRY149_REVIEW_LEDGER.csv').open(encoding='utf-8', newline='') as stream:
        overlap = []
        for row in csv.DictReader(stream):
            case = row['case']
            if case not in pins or not row['export_path']:
                continue
            assert pins[case]['label_sha256'] == row['original_label_sha256'], case
            assert pins[case]['raw_sha256'] == row['image_sha256'], case
            overlap.append({'case': case, 'prior_label_sha256': row['original_label_sha256'],
                            'new_label_sha256': row['export_sha256']})
    return {'selection_pin': expected_sha, 'selected_dfire_train': len(pins),
            'geometry_labels_in_selection': len(overlap), 'cases': overlap,
            'scope': 'Impact check only. Replay membership and earlier loader receipts unchanged.'}


def main():
    source = git('rev-parse', 'HEAD').decode().strip()
    assert committed(f'{BENCH}/raw/FULL_FINAL.exit').decode().strip() == '0'
    assert '1317 passed, 15 skipped, 1 warning, 83 subtests passed' in committed(f'{BENCH}/raw/FULL_FINAL.log').decode('utf-16')
    prior = json.loads(committed(f'{SCIENCE}/REPLAY_LINEAGE_RECEIPT.json'))
    checks = {}
    for name, row in prior['checkpoints'].items():
        path = ROOT / row['artifact_path']
        actual = digest(path.read_bytes()) if path.is_file() else None
        checks[name] = {'path': row['artifact_path'], 'expected': row['expected_sha256'], 'current': actual,
                        'pin_status': 'PASS' if actual == row['expected_sha256'] else 'FAIL' if actual else 'BLOCKED',
                        'approved_training_split_and_run_binding': row['approved_training_split_and_run_binding']}
    gate = json.loads(committed(GATE))
    assert gate['gate_status'] == 'BLOCKED' and gate['phase_3_eligible'] is False
    pinned_receipt = gate['published_gate_receipt']
    data = committed(pinned_receipt['path'], pinned_receipt['commit'])
    forms = [data, data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')]
    assert pinned_receipt['sha256'] in {digest(form) for form in forms}
    v106 = json.loads(committed('reports/audits/week6/v10_6_browser_blocker_closure_20261219/REGRESSION_STATUS.json', V106))
    evidence = {'source_head_before_publication': source, 'checked_utc': datetime.now(timezone.utc).isoformat(),
                'video_review_progress': stable_read(PRIVATE / 'ground_truth_studio.sqlite3', video_progress),
                'm0_review_progress': stable_read(PRIVATE / 'm0_error_reviews.sqlite3', m0_progress),
                'checkpoint_pins': checks, 'geometry_replay_impact': replay_impact(prior['selection_sha256']),
                'v10_6_checkout_commit': V106,
                'v10_6_browser_acceptance': {key: entry['summary'] for key, entry in v106['runs'].items()}}
    write('READ_ONLY_REVIEW_STATUS.json', evidence)
    write('SCIENTIFIC_GATE_STATUS.json', {**gate, 'checked_source_head': source, 'gate_status_artifact': GATE,
          'gate_status_blob_sha256': digest(committed(GATE)), 'verified_underlying_gate_receipt_sha256': pinned_receipt['sha256'],
          'verification_scope': 'Committed Gate receipt and stable local aggregate review state. No new accepted video inputs.',
          'validator_rerun': 'NOT_RUN_NO_NEW_ACCEPTED_INPUT', 'geometry149_label_export_scope': 'DFIRE_TRAIN_ONLY',
          'test27_policy': 'PA1_OWNER_APPROVED_TEST_IMMUTABLE', 'official_experiments_status': 'NOT_RUN'})
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__':
    main()
