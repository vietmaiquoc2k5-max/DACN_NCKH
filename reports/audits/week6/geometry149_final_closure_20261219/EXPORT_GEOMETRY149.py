"""Audit the private D-Fire snapshot and export confirmed Geometry149 labels only."""

import argparse
import csv
import hashlib
import json
import math
import sqlite3
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from pathlib import Path, PurePosixPath

import cv2
import numpy as np

from ground_truth_studio.config import confined
from ground_truth_studio.dfire_geometry import GEOMETRY
from ground_truth_studio.dfire_review import DECISIONS, ROUNDING, load_cases, parse_boxes
from ground_truth_studio.dfire_rounding import COORDINATES, bbox_statistics, serialize_review_boxes
from scripts.week6.controlled_remediation_v9 import label_counts


TEST = 'LOCKED_TEST_REQUIRES_POLICY'
FROZEN = Path('reports/audits/week6/geometry149_technical_execution')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def geometry_signature(boxes):
    return Counter((box['class_id'], *(box[k] for k in COORDINATES)) for box in boxes)


def source_paths(root, case):
    parts = PurePosixPath(case).parts
    if len(parts) < 3 or parts[1] != 'images':
        raise ValueError(f'Unexpected dataset path: {case}')
    label = PurePosixPath(parts[0], 'labels', *parts[2:]).with_suffix('.txt')
    return confined(root, case), confined(root, label.as_posix()), label.as_posix()


def reviewer_role(accounts, reviewer):
    # The account catalog is WAL-format. An immutable read avoids sidecar creation
    # and is valid here only while the file is unchanged and has no sidecars.
    sidecars = [accounts.with_name(accounts.name + suffix) for suffix in ('-wal', '-shm', '-journal')]
    before = sha(accounts.read_bytes())
    assert not any(path.exists() for path in sidecars)
    with closing(sqlite3.connect(accounts.as_uri() + '?mode=ro&immutable=1', uri=True)) as directory:
        account = directory.execute('SELECT role FROM users WHERE id=?', (reviewer,)).fetchone()
    assert sha(accounts.read_bytes()) == before and not any(path.exists() for path in sidecars)
    assert account and account[0] in {'annotator_01', 'annotator_02', 'adjudicator'}
    return account[0]


def read_reviews(snapshot, accounts, cases):
    with closing(sqlite3.connect(snapshot.as_uri() + '?mode=ro&immutable=1', uri=True)) as source:
        assert source.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
        rows = source.execute('SELECT case_id,reviewer,revision,decision,payload,created_at '
                              'FROM decisions ORDER BY case_id,reviewer,revision').fetchall()
    reviewer, = {row[1] for row in rows}
    role = reviewer_role(accounts, reviewer)
    history, ledger = defaultdict(list), []
    for case, _, revision, decision, raw, timestamp in rows:
        case_pin = cases[case]
        assert case_pin['bucket'] != TEST and decision in DECISIONS, case
        assert revision == len(history[case]) + 1, case
        stamp = datetime.fromisoformat(timestamp)
        assert stamp.tzinfo is not None and (not history[case] or stamp >= history[case][-1]['stamp']), case
        payload = json.loads(raw)
        assert payload['source_image_sha256'] == case_pin['raw_sha256'], case
        assert payload['source_label_sha256'] == case_pin['annotation_sha256'], case
        boxes = payload['boxes']
        assert isinstance(boxes, list) and len(boxes) <= 500, case
        for box in boxes:
            assert set(box) == {'class_id', *COORDINATES}, case
            assert type(box['class_id']) is int and box['class_id'] in (0, 1), case
            assert all(type(box[k]) in (int, float) and math.isfinite(box[k]) for k in COORDINATES), case
        if decision != 'DRAFT':
            assert payload['attested'] is True and payload['note'].strip(), case
        history[case].append({'revision': revision, 'decision': decision, 'payload': payload, 'stamp': stamp})
        ledger.append({'case': case, 'reviewer': 'bbox_reviewer_01', 'role': role, 'revision': revision,
                       'decision': decision, 'timestamp': timestamp, 'attested': payload['attested'],
                       'boxes': len(boxes), 'payload_sha256': sha(raw.encode('utf-8'))})
    return history, ledger, role


def main(repo, backup_dir, evidence):
    snapshot = backup_dir / 'dfire_bbox_review.sqlite3'
    receipt = json.loads((backup_dir / 'BACKUP_RECEIPT.json').read_bytes())
    assert sha(snapshot.read_bytes()) == receipt['snapshot_sha256']
    snapshot_live = Path(receipt['source_path'])
    accounts = snapshot_live.with_name('ground_truth_studio.sqlite3')
    cases = load_cases(repo)
    assert Counter(row['bucket'] for row in cases.values()) == {GEOMETRY: 149, ROUNDING: 95, TEST: 27}
    history, ledger, role = read_reviews(snapshot, accounts, cases)
    assert len(ledger) == receipt['decision_rows']
    prior = json.loads((repo / FROZEN / 'PRESERVATION_RECEIPT.json').read_bytes())
    rounding_before = {row['image']: row for row in prior['round_trip_evidence']}
    proposals = defaultdict(list)
    for row in read_csv(repo / FROZEN / 'GEOMETRY149_PROPOSALS.csv'):
        case = row['image'].removeprefix('datasets/dfire/')
        assert cases[case]['bucket'] == GEOMETRY and row['review_action'] == 'HUMAN_VALIDATE_PROPOSAL', case
        proposals[case].append(row)
    assert len(proposals) == 149

    dataset = repo / 'datasets/dfire'
    pins, round_receipts, results, export = {}, [], [], {}
    test_rows = []
    for case, row in sorted(cases.items()):
        image, label, output_name = source_paths(dataset, case)
        key = row['bucket']
        source_image, source_label = image.read_bytes(), label.read_bytes()
        assert sha(source_image) == row['raw_sha256'] and sha(source_label) == row['annotation_sha256'], case
        pins[image] = row['raw_sha256']
        pins[label] = row['annotation_sha256']
        original = parse_boxes(source_label, coordinate=str)
        if key == TEST:
            assert case not in history
            test_rows.append({'case': case, 'image_sha256': row['raw_sha256'], 'label_sha256': row['annotation_sha256'],
                              'original_boxes': len(original), 'decision': 'LOCKED_TEST_REQUIRES_POLICY'})
            continue
        current = history[case][-1]
        verdict, payload = current['decision'], current['payload']
        if key == ROUNDING:
            old = rounding_before[case]
            assert verdict == 'CONFIRM' and current['revision'] == old['revision'], case
            if old['serialization'] == 'PINNED_EXACT_BATCH_LABEL':
                encoded = payload['rounding_batch']['proposal_label'].encode('ascii')
                assert geometry_signature(parse_boxes(encoded)) == geometry_signature(payload['boxes']), case
                label_counts(encoded)
            else:
                encoded = serialize_review_boxes(payload['boxes'])
            assert sha(encoded) == old['encoded_sha256'] and len(payload['boxes']) == old['boxes'], case
            round_receipts.append({'case': case, 'revision': current['revision'], 'boxes': len(payload['boxes']),
                                   'human_batch': 'rounding_batch' in payload, 'encoded_sha256': sha(encoded)})
            continue

        assert key == GEOMETRY and row['split'] == 'train', case
        pixels = cv2.imdecode(np.frombuffer(source_image, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        assert pixels is not None, case
        height, width = pixels.shape[:2]
        source_stats = bbox_statistics(original, width, height)
        reviewed = bbox_statistics(payload['boxes'], width, height)
        expected = parse_boxes(source_label)
        seen = set()
        for proposal in proposals[case]:
            position = int(proposal['bbox_index']) - 1
            assert 0 <= position < len(expected) and position not in seen, case
            assert (width, height) == (int(proposal['width']), int(proposal['height'])), case
            assert expected[position]['class_id'] == int(proposal['class_id']), case
            coordinates = json.loads(proposal['proposal_xywh'])
            assert len(coordinates) == len(COORDINATES), case
            expected[position] = {**dict(zip(COORDINATES, coordinates)), 'class_id': expected[position]['class_id']}
            seen.add(position)
        assert len(seen) == source_stats['violations'], case
        same_proposal = geometry_signature(expected) == geometry_signature(payload['boxes'])
        result = {'case': case, 'reviewer': 'bbox_reviewer_01', 'role': role, 'decision': verdict,
                  'revision': current['revision'], 'attested': payload['attested'], 'origin_boxes': source_stats['total'],
                  'origin_overrun_boxes': source_stats['violations'], 'reviewed_boxes': reviewed['total'],
                  'reviewed_overrun_boxes': reviewed['violations'], 'smoke_boxes': reviewed['smoke'],
                  'fire_boxes': reviewed['fire'], 'origin_smoke_boxes': source_stats['smoke'],
                  'origin_fire_boxes': source_stats['fire'], 'matches_pinned_clipping': same_proposal,
                  'image_sha256': row['raw_sha256'], 'original_label_sha256': row['annotation_sha256'],
                  'export_path': '', 'export_sha256': ''}
        if verdict == 'CONFIRM':
            data = serialize_review_boxes(payload['boxes'])
            assert parse_boxes(data) == payload['boxes'] and not reviewed['violations'], case
            assert output_name not in export, case
            export[output_name] = data
            result['export_path'] = f'derived_yolo_labels/{output_name}'
            result['export_sha256'] = sha(data)
        results.append(result)

    label_root = evidence / 'derived_yolo_labels'
    assert not label_root.exists()
    with tempfile.TemporaryDirectory(prefix='labels-staging-', dir=evidence) as staging:
        completed = Path(staging) / 'derived_yolo_labels'
        for output_name, data in export.items():
            path = completed / output_name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(data)
            assert sha(path.read_bytes()) == sha(data)
        for path, old_hash in pins.items():
            assert sha(path.read_bytes()) == old_hash, path
        assert sha(snapshot_live.read_bytes()) == receipt['source_sha256_after']
        if export:
            completed.rename(label_root)
    assert all(sha((evidence / row['export_path']).read_bytes()) == row['export_sha256']
               for row in results if row['export_path'])
    write_csv(evidence / 'GEOMETRY149_REVIEW_LEDGER.csv', results)
    write_csv(evidence / 'ROUNDING95_PRESERVATION.csv', round_receipts)
    write_csv(evidence / 'TEST27_LOCK_RECEIPT.csv', test_rows)
    write_csv(evidence / 'REVISION_HASH_LEDGER.csv', ledger)
    dump(evidence / 'SQLITE_BACKUP_RECEIPT.json', receipt)
    summary = {'geometry149_heads': dict(Counter(row['decision'] for row in results)),
               'geometry149_source_boxes': sum(row['origin_boxes'] for row in results),
               'geometry149_source_out_of_bounds_boxes': sum(row['origin_overrun_boxes'] for row in results),
               'geometry149_reviewed_boxes': sum(row['reviewed_boxes'] for row in results),
               'geometry149_reviewed_fire': sum(row['fire_boxes'] for row in results),
               'geometry149_reviewed_smoke': sum(row['smoke_boxes'] for row in results),
               'geometry149_reviewed_out_of_bounds_boxes': sum(row['reviewed_overrun_boxes'] for row in results),
               'geometry149_confirmed_matching_pinned_clipping': sum(row['matches_pinned_clipping'] and row['decision'] == 'CONFIRM' for row in results),
               'geometry149_confirmed_differing_from_pinned_clipping': sum(not row['matches_pinned_clipping'] and row['decision'] == 'CONFIRM' for row in results),
               'geometry149_confirmed_with_class_histogram_changed': sum(row['decision'] == 'CONFIRM' and
                   (row['fire_boxes'], row['smoke_boxes']) != (row['origin_fire_boxes'], row['origin_smoke_boxes']) for row in results),
               'geometry149_revision_count': sum(len(history[row['case']]) for row in results),
               'reviewer_count': 1, 'reviewer_alias': 'bbox_reviewer_01', 'reviewer_role': role,
               'exported_training_label_files': len(export), 'exported_test_labels': 0,
               'rounding_baseline_exact_label_hashes_and_revisions': len(round_receipts),
               'rounding_retained_revision_count': sum(len(history[row['case']]) for row in round_receipts),
               'rounding_retained_batch_heads': sum(row['human_batch'] for row in round_receipts),
               'test_sources_matching_before_and_after': len(test_rows), 'test_revision_rows': 0,
               'original_source_files_matching_before_and_after': len(pins), 'live_store_sha256_unchanged': True,
               'input_full_dataset_materialized': False}
    dump(evidence / 'DATASET_EXPORT_RECEIPT.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--backup-dir', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    args = parser.parse_args()
    main(args.repo.resolve(), args.backup_dir.resolve(), args.evidence.resolve())
