from pathlib import Path
from PIL import Image
import imagehash

folder = Path(r"D:\DACN_NCKH\pos08_investigation")

def get_frames(prefix):
    result = {}
    for f in folder.glob(prefix + "*.png"):
        if "contact" in f.name:
            continue
        t = float(f.stem[len(prefix):])
        result.setdefault(t, f)
    return sorted(result.items())

pos08 = get_frames("POS08_")
pos62 = get_frames("POS62_")

results = []

for t8, f8 in pos08:
    with Image.open(f8) as im:
        base = im.convert("RGB")

        for angle in (0, 90, 180, 270):
            rotated = base.rotate(angle, expand=True)
            h8 = imagehash.phash(rotated)

            for t62, f62 in pos62:
                with Image.open(f62) as im62:
                    h62 = imagehash.phash(im62.convert("RGB"))

                distance = h8 - h62
                results.append((distance, t8, t62, angle))

results.sort()

print("TOP 20 MATCHES")
for d, t8, t62, angle in results[:20]:
    print(f"distance={d:2} | POS08={t8:5.2f}s | POS62={t62:5.2f}s | rotate={angle}")
