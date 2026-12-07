import cv2
import numpy as np

videos = {
    "POS08": r"D:\DACN_NCKH\datasets\negative_videos\VN_POS_08.mp4",
    "POS62": r"D:\DACN_NCKH\datasets\negative_videos\VN_POS_62.mp4"
}

for name, path in videos.items():
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    previous = None
    print("\n", name, "FPS:", fps)

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (160, 90))

        if previous is not None:
            diff = np.mean(cv2.absdiff(gray, previous))
            print(f"{cap.get(cv2.CAP_PROP_POS_MSEC)/1000:.2f}s diff={diff:.3f}")

        previous = gray

    cap.release()
