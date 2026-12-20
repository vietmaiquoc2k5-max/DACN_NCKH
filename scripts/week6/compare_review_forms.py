"""Report disagreements between independent Week 6 review forms."""

import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path


def index(path):
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            key = row["review_id"]
            if not key or key in result:
                raise ValueError(f"Missing or duplicate review ID: {key!r}")
            result[key] = row
    return result


def reviewed_payload(row):
    label = row["observed_label"].strip().upper()
    if not label or not row["reviewer_id"].strip():
        return None
    if label not in {"FIRE", "SMOKE", "NORMAL", "UNCERTAIN"}:
        raise ValueError("Unsupported observed label")
    stamp = datetime.fromisoformat(row["reviewed_at_iso8601"].replace("Z", "+00:00"))
    if stamp.utcoffset() is None:
        raise ValueError("Review time requires a timezone offset")
    if (row["reviewed_independently"].strip().casefold() != "yes"
            or row["source_identity_confirmed"].strip().casefold() != "yes"
            or not row["evidence_ref"].strip() or not row["reason"].strip()):
        return None
    start, end = (float(row[key]) if row[key].strip() else None for key in ("start_sec", "end_sec"))
    if (start is None) != (end is None) or (start is not None and
                                            not (0 <= start <= end and math.isfinite(end))):
        raise ValueError("Invalid review interval")
    if label in {"FIRE", "SMOKE"} and start is None:
        return None
    frame = int(row["frame_index"]) if row["frame_index"].strip() else None
    bbox = json.loads(row["bbox_xyxy"]) if row["bbox_xyxy"].strip() else None
    if frame is not None and frame < 0:
        raise ValueError("Invalid frame index")
    if bbox is not None and (frame is None or not isinstance(bbox, list) or len(bbox) != 4
                             or any(type(x) not in (int, float) or not math.isfinite(x) for x in bbox)
                             or not (0 <= bbox[0] < bbox[2] and 0 <= bbox[1] < bbox[3])):
        raise ValueError("Bbox requires a frame and finite pixel xyxy coordinates")
    return {"observed_label": label, "start_sec": start, "end_sec": end, "frame_index": frame, "bbox_xyxy": bbox}


def compare(template, first, second):
    template, first, second = map(index, (template, first, second))
    if first.keys() - template.keys() or second.keys() - template.keys():
        raise ValueError("Review includes unknown IDs")
    reviewer_ids = [{r["reviewer_id"].strip().casefold() for r in rows.values() if r["reviewer_id"].strip()}
                    for rows in (first, second)]
    if reviewer_ids[0] & reviewer_ids[1]:
        raise ValueError("Review packets share a reviewer ID")
    records = []
    for key, original in template.items():
        entries = (first.get(key), second.get(key))
        record = {"review_id": key, "sha256": original["sha256"], "outcome": "INCOMPLETE"}
        records.append(record)
        try:
            for row in filter(None, entries):
                if any(row.get(field) != original.get(field) for field in ("source", "sha256", "reference_pts_s")):
                    raise ValueError("Review changed pinned source metadata")
            left, right = (reviewed_payload(row) if row else None for row in entries)
        except (ValueError, KeyError) as error:
            record.update(outcome="NEEDS_CORRECTION", reason=str(error))
            continue
        if left is None or right is None:
            continue
        record["different_fields"] = [name for name in left if left[name] != right[name]]
        disputed = (record["different_fields"] or left["observed_label"] == "UNCERTAIN")
        if key.startswith("VN_NEG") and not all(row["viewed_full_source"].strip().casefold() == "yes"
                                                for row in entries):
            record.update(outcome="INCOMPLETE", reason="Both reviewers must attest full viewing")
            continue
        record.update(outcome="NEEDS_ADJUDICATION" if disputed else "MATCHING_ENTRIES",
                      review_a=left, review_b=right,
                      evidence_refs=[row["evidence_ref"] for row in entries])
    return {"scope": "COORDINATOR_TRIAGE_ONLY", "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("template", "review-a", "review-b", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    result = compare(args.template, args.review_a, args.review_b)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
