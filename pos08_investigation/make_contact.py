from pathlib import Path
from PIL import Image, ImageDraw
import re
import math

folder = Path(r"D:\DACN_NCKH\pos08_investigation")

def natural_key(path):
    return [float(x) if re.fullmatch(r"\d+(?:\.\d+)?", x) else x.lower()
            for x in re.split(r"(\d+(?:\.\d+)?)", path.stem)]

for prefix, cols in [("POS62_", 3), ("POS08_", 4)]:
    files = sorted(folder.glob(prefix + "*.png"), key=natural_key)

    # Bỏ ảnh trùng thời điểm 5.00 và 5; 25.80 và 25.8
    unique = {}
    for path in files:
        time = float(path.stem[len(prefix):])
        unique.setdefault(time, path)

    files = [unique[t] for t in sorted(unique)]
    thumb_w, thumb_h = 320, 220
    rows = math.ceil(len(files) / cols)

    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + 30)), "white")
    draw = ImageDraw.Draw(sheet)

    for i, path in enumerate(files):
        with Image.open(path) as im:
            im.thumbnail((thumb_w - 8, thumb_h - 8))
            x = (i % cols) * thumb_w
            y = (i // cols) * (thumb_h + 30)
            sheet.paste(im, (x + (thumb_w-im.width)//2, y))
            draw.text((x + 5, y + thumb_h), path.stem, fill="black")

    output = folder / f"{prefix.rstrip('_')}_contact.png"
    sheet.save(output)
    print(output, "frames:", len(files))
