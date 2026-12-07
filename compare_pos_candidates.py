
from pathlib import Path
import cv2
import imagehash
from PIL import Image

ROOT = Path(r"D:\DACN_NCKH\datasets")

REFERENCES = [
    ROOT / "negative_videos" / "VN_POS_07.mp4",
    ROOT / "negative_videos" / "VN_POS_08.mp4",
]

CANDIDATE_DIRS = [
    ROOT / "test_videos" / "pos",
    ROOT / "test_videos" / "neg",
    ROOT / "negative_videos",
]


def sample_hashes(path: Path, count: int = 20):
    cap = cv2.VideoCapture(str(path))

    if not cap.isOpened():
        cap.release()
        return []

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total <= 0:
        cap.release()
        return []

    hashes = []

    for index in range(count):
        frame_no = round(index * (total - 1) / max(count - 1, 1))
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
        ok, frame = cap.read()

        if ok:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            hashes.append(
                (frame_no, imagehash.phash(Image.fromarray(rgb)))
            )

    cap.release()
    return hashes


reference_hashes = {}

for path in REFERENCES:
    if not path.exists():
        print(f"[MISSING REFERENCE] {path}")
        continue

    hashes = sample_hashes(path)
    reference_hashes[path.name] = hashes
    print(f"[REFERENCE] {path.name}: {len(hashes)} sampled frames")


candidates = []

for directory in CANDIDATE_DIRS:
    if directory.exists():
        candidates.extend(
            p for p in directory.rglob("*")
            if p.is_file()
            and p.suffix.lower() in {".avi", ".mp4", ".mov", ".mkv"}
            and p not in REFERENCES
        )

seen = set()
candidates = [
    p for p in candidates
    if not (str(p.resolve()).lower() in seen
            or seen.add(str(p.resolve()).lower()))
]

results = []

for candidate in candidates:
    candidate_hashes = sample_hashes(candidate)

    if not candidate_hashes:
        continue

    for ref_name, ref_hashes in reference_hashes.items():
        if not ref_hashes:
            continue

        distances = [
            h1 - h2
            for _, h1 in ref_hashes
            for _, h2 in candidate_hashes
        ]

        results.append((
            min(distances),
            sum(distances) / len(distances),
            candidate,
            ref_name,
        ))

results.sort(key=lambda item: (item[0], item[1]))

output = ROOT.parent / "pos_candidate_hash_results.csv"

with output.open("w", encoding="utf-8-sig") as f:
    f.write("min_distance,mean_distance,candidate,reference\n")
    for min_d, mean_d, candidate, ref in results:
        f.write(
            f'{min_d},{mean_d:.2f},"{candidate}","{ref}"\n'
        )

print("\nTOP 20 CANDIDATES")
for min_d, mean_d, candidate, ref in results[:20]:
    print(
        f"{ref} | min={min_d}, mean={mean_d:.2f} | {candidate}"
    )

print(f"\nCSV saved: {output}")
print("NOTE: pHash is screening evidence, not proof of source identity.")
