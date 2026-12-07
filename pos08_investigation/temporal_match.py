import cv2
import numpy as np
from pathlib import Path

p8 = r"D:\DACN_NCKH\datasets\negative_videos\VN_POS_08.mp4"
p62 = r"D:\DACN_NCKH\datasets\negative_videos\VN_POS_62.mp4"

def load_samples(path):
    cap = cv2.VideoCapture(path)
    samples = {}
    duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS)

    for sec in np.arange(0, duration, 0.5):
        cap.set(cv2.CAP_PROP_POS_MSEC, sec * 1000)
        ok, frame = cap.read()
        if not ok:
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (160, 90))
        samples[round(sec, 2)] = gray

    cap.release()
    return samples

a = load_samples(p8)
b = load_samples(p62)

print("POS08 samples:", len(a))
print("POS62 samples:", len(b))
print("TOP MATCHES")

results = []

for ta, fa in a.items():
    for tb, fb in b.items():
        for angle in (0, 90, 180, 270):
            rotated = cv2.rotate(
                fb,
                {
                    0: cv2.ROTATE_180,
                    90: cv2.ROTATE_90_CLOCKWISE,
                    180: cv2.ROTATE_180,
                    270: cv2.ROTATE_90_COUNTERCLOCKWISE
                }[angle]
            ) if angle else fb

            rotated = cv2.resize(rotated, (160, 90))
            diff = np.mean(cv2.absdiff(fa, rotated))
            results.append((diff, ta, tb, angle))

for diff, ta, tb, angle in sorted(results)[:30]:
    print(f"diff={diff:.3f} POS08={ta:.2f}s POS62={tb:.2f}s rotation={angle}")

