from pathlib import Path
from PIL import Image
import imagehash

folder = Path(r"D:\DACN_NCKH\pos08_investigation")

for prefix in ("POS08_", "POS62_"):
    print("\n", prefix)
    for f in sorted(folder.glob(prefix + "*.png")):
        if "contact" in f.name:
            continue
        h = imagehash.phash(Image.open(f))
        print(f"{f.name:20} {h}")
