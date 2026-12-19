"""Materialize the explicitly approved strict preview outside all original data."""
import argparse
import csv
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from ground_truth_studio.dfire_rounding import serialize_review_boxes
from scripts.week6.controlled_remediation_v9 import confined_file, digest, label_counts, publish_no_replace

BASE = ROOT / 'reports/audits/week6'
PREVIEW = BASE / 'v11_1_scientific_closure_20261219/DFIRE_CLEAN_V1_MANIFEST_PREVIEW.csv'
SNAPSHOT = ROOT / '.tools/geometry149_final_private_20261219/dfire_bbox_review.sqlite3'
GEOMETRY = BASE / 'geometry149_final_closure_20261219'
ORIGINAL = ROOT / 'datasets/dfire'
DESTINATION = ROOT / '.tools/datasets/dfire_clean_v1'


def csv_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def corrections(rows):
    receipt = json.loads((GEOMETRY / 'SQLITE_BACKUP_RECEIPT.json').read_bytes())
    assert digest(SNAPSHOT) == receipt['snapshot_sha256']
    assert not any(Path(str(SNAPSHOT) + ext).exists() for ext in ('-wal', '-shm', '-journal'))
    with closing(sqlite3.connect(SNAPSHOT.as_uri() + '?immutable=1&mode=ro', uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        source = {}
        for case, rev, decision, payload in db.execute(
            'SELECT case_id, revision, decision, payload FROM decisions ORDER BY revision'
        ):
            source[case] = (rev, decision, json.loads(payload))
        assert db.total_changes == 0
    assert digest(SNAPSHOT) == receipt['snapshot_sha256']
    manifests = json.loads((BASE / 'geometry149_technical_execution/PRESERVATION_RECEIPT.json').read_bytes())
    pinned_format = {r['image']: r['serialization'] for r in manifests['round_trip_evidence']}
    exports = {r['case']: r['export_path'] for r in csv_rows(GEOMETRY / 'GEOMETRY149_REVIEW_LEDGER.csv')}
    prepared = {}
    for row in rows:
        group, case = row['review_group'], row['image']
        if group not in ('ROUNDING95', 'GEOMETRY149'):
            continue
        revision, decision, payload = source[case]
        assert row['original_split'] != 'test' and decision == row['decision'] == 'CONFIRM'
        assert revision == int(row['revision']) and payload['attested'] is True
        assert payload['source_image_sha256'] == row['image_sha256']
        assert payload['source_label_sha256'] == row['original_label_sha256']
        if group == 'GEOMETRY149':
            data = confined_file(GEOMETRY, exports[case]).read_bytes()
            assert data == serialize_review_boxes(payload['boxes'])
        elif pinned_format[case] == 'PINNED_EXACT_BATCH_LABEL':
            data = payload['rounding_batch']['proposal_label'].encode('ascii')
        else:
            data = serialize_review_boxes(payload['boxes'])
        assert sha(data) == row['proposed_label_sha256']
        assert label_counts(data) == Counter(str(box['class_id']) for box in payload['boxes'])
        prepared[case] = data
    assert len(prepared) == 244
    return prepared


def loader_preflight(staging, split_counts, expected_boxes):
    import ultralytics
    from ultralytics.cfg import get_cfg
    from ultralytics.data.build import build_yolo_dataset

    result = {}
    cfg = get_cfg(overrides={'imgsz': 640, 'cache': False, 'workers': 0, 'rect': False,
                             'task': 'detect', 'fraction': 1.0})
    for split, count in split_counts.items():
        dataset = build_yolo_dataset(cfg, str(staging / 'images' / split), 16,
                                     {'names': {0: 'smoke', 1: 'fire'}, 'nc': 2}, mode='val')
        actual = Counter()
        for label in dataset.labels:
            actual.update(int(c) for c in label['cls'].reshape(-1))
        batch = next(iter(map(dataset.__getitem__, (0,))))
        result[split] = dict(expected_images=count, loader_images=len(dataset), expected_bbox=expected_boxes[split],
                             loader_bbox=sum(actual.values()), loader_smoke=actual[0], loader_fire=actual[1],
                             first_image_shape=list(batch['img'].shape))
        print(split, result[split], flush=True)
    return dict(version=ultralytics.__version__, splits=result,
                pass_counts=all(r['expected_images'] == r['loader_images'] and r['expected_bbox'] == r['loader_bbox']
                                for r in result.values()))


def materialize(approved_sha):
    assert digest(PREVIEW) == approved_sha
    if DESTINATION.exists() or DESTINATION.is_symlink():
        raise FileExistsError(DESTINATION)
    rows = csv_rows(PREVIEW)
    expected = {'train': 9037, 'val': 1793, 'test': 2153}
    expected_boxes = {'train': 14063, 'val': 2909, 'test': 2617}
    assert Counter(row['original_split'] for row in rows) == expected
    assert len({row['image'].casefold() for row in rows}) == len(rows)
    assert len({row['label'].casefold() for row in rows}) == len(rows)
    pins = {kind: defaultdict(set) for kind in ('image_sha256', 'pixel_sha256')}
    for row in rows:
        for kind in pins:
            pins[kind][row[kind]].add(row['original_split'])
    assert all(len(splits) == 1 for groups in pins.values() for splits in groups.values())
    prepared = corrections(rows)
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    assert DESTINATION.parent.resolve() == DESTINATION.parent
    required = sum(confined_file(ORIGINAL, row['image']).stat().st_size +
                   confined_file(ORIGINAL, row['label']).stat().st_size for row in rows)
    if shutil.disk_usage(DESTINATION.parent).free < required + max(required // 10, 50_000_000):
        raise OSError('Insufficient free capacity for an independent copy')
    with tempfile.TemporaryDirectory(prefix='dfire-clean-v1-', dir=DESTINATION.parent) as temp:
        staging = Path(temp) / 'dataset'
        for kind in ('images', 'labels'):
            for split in expected:
                (staging / kind / split).mkdir(parents=True)
        written = {}
        boxes = Counter()
        for serial, row in enumerate(rows, start=1):
            split = row['original_split']
            rel_img, rel_label = Path(row['image']), Path(row['label'])
            assert rel_img.parts[:2] == (split, 'images') and rel_label.parts[:2] == (split, 'labels')
            assert len(rel_img.parts) == len(rel_label.parts) == 3 and rel_img.stem == rel_label.stem
            image = confined_file(ORIGINAL, row['image']).read_bytes()
            original_label = confined_file(ORIGINAL, row['label']).read_bytes()
            assert sha(image) == row['image_sha256'] and sha(original_label) == row['original_label_sha256']
            label = prepared.get(row['image'], original_label)
            assert split != 'test' or label == original_label
            if split != 'test':
                label_counts(label)
            boxes[split] += sum(bool(line.strip()) for line in label.splitlines())
            for rel, kind, data, pin in ((rel_img, 'images', image, row['image_sha256']),
                                         (rel_label, 'labels', label, row['proposed_label_sha256'])):
                assert sha(data) == pin
                dst = staging / kind / split / rel.name
                with dst.open('xb') as stream:
                    stream.write(data)
                written[dst] = pin
            if serial % 1000 == 0:
                print(f'Copied {serial}/{len(rows)} rows', flush=True)
        assert boxes == expected_boxes and len(written) == 2 * len(rows)
        assert digest(PREVIEW) == approved_sha
        shutil.copyfile(PREVIEW, staging / 'split_manifest.csv')
        (staging / 'data.yaml').write_text(
            'train: images/train\nval: images/val\ntest: images/test\nnames:\n  0: smoke\n  1: fire\n',
            encoding='utf-8')
        try:
            loader = loader_preflight(staging, expected, expected_boxes)
        except (ImportError, OSError, RuntimeError, ValueError, AssertionError) as error:
            loader = dict(pass_counts=False, error_type=type(error).__name__, error=str(error))
        for child in staging.rglob('*.cache'):
            child.unlink()  # Loader cache inside the disposable staging copy.
        assert all(digest(path) == pin for path, pin in written.items())
        assert digest(staging / 'split_manifest.csv') == approved_sha
        receipt = dict(branch=subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip(),
                       head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                       path=str(DESTINATION), approval='OWNER_APPROVED_INTERNAL_STRICT_PREVIEW_ONLY',
                       manifest_sha256=approved_sha, images=dict(expected), bbox=dict(boxes),
                       test_policy='PA1_IDENTICAL_TEST_IMAGE_AND_LABEL_BYTES', files_verified=len(written),
                       source_and_near_duplicate_holds='PRESERVED_STRICT_MEMBERSHIP', loader=loader,
                       scientific_gate_authorization=False, training_executed=False)
        serialized = json.dumps(receipt, indent=2) + '\n'
        (staging / 'BUILD_RECEIPT.json').write_text(serialized, encoding='utf-8')
        publish_no_replace(staging, DESTINATION)
        (OUT / 'DFIRE_MATERIALIZATION_RECEIPT.json').write_text(serialized, encoding='utf-8')
        print(serialized, flush=True)
        return 0 if loader['pass_counts'] else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approved-manifest-sha256', required=True)
    sys.exit(materialize(parser.parse_args().approved_manifest_sha256))

