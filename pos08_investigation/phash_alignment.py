import cv2
import numpy as np
import imagehash
from PIL import Image

P8 = r"D:\DACN_NCKH\datasets\negative_videos\VN_POS_08.mp4"
P62 = r"D:\DACN_NCKH\datasets\negative_videos\VN_POS_62.mp4"

CANVAS = (128, 224)  # width, height
INTERVAL = 0.5

def letterbox(frame):
    h, w = frame.shape[:2]
    cw, ch = CANVAS
    scale = min(cw / w, ch / h)
    nw, nh = int(w * scale), int(h * scale)

    resized = cv2.resize(frame, (nw, nh))
    canvas = np.zeros((ch, cw, 3), dtype=np.uint8)

    x = (cw - nw) // 2
    y = (ch - nh) // 2
    canvas[y:y+nh, x:x+nw] = resized

    return Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))

def load_hashes(path, rotations=(0,)):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open {path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    interval_frames = max(1, round(fps * INTERVAL))
    result = []

    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break

        if idx % interval_frames == 0:
            t = idx / fps
            variants = {}

            for angle in rotations:
                candidate = frame
                if angle == 90:
                    candidate = cv2.rotate(
                        frame, cv2.ROTATE_90_CLOCKWISE)
                elif angle == 270:
                    candidate = cv2.rotate(
                        frame, cv2.ROTATE_90_COUNTERCLOCKWISE)

                variants[angle] = imagehash.phash(letterbox(candidate))

            result.append((t, variants))

        idx += 1

    cap.release()
    return result

print("Loading POS08...")
a = load_hashes(P8)

print("Loading POS62...")
b = load_hashes(P62, rotations=(0, 90, 270))

print("\nPOS08 samples:", len(a))
print("POS62 samples:", len(b))
print("\nBEST MATCH PER POS08 TIMESTAMP")
print("POS08 | POS62 | DIST | ROTATION")

for ta, hashes_a in a:
    best = None

    for tb, hashes_b in b:
        for angle, hb in hashes_b.items():
            d = hashes_a[0] - hb
            item = (d, ta, tb, angle)

            if best is None or item[0] < best[0]:
                best = item

    d, ta, tb, angle = best
    print(f"{ta:6.2f} | {tb:6.2f} | {d:4d} | {angle:3d}")

