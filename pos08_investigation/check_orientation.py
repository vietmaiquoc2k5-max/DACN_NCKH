import cv2
import subprocess
import json

videos = {
    "POS08": r"D:\DACN_NCKH\datasets\negative_videos\VN_POS_08.mp4",
    "POS62": r"D:\DACN_NCKH\datasets\negative_videos\VN_POS_62.mp4"
}

for name, path in videos.items():
    cap = cv2.VideoCapture(path)
    ok, frame = cap.read()

    print(f"\n{name}")
    print("Opened:", cap.isOpened())
    print("First frame decoded:", ok)

    if ok:
        print("Frame dimensions:", frame.shape)
    print("FPS:", cap.get(cv2.CAP_PROP_FPS))
    print("Frame count:", cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print("OpenCV orientation:", cap.get(cv2.CAP_PROP_ORIENTATION_META))
    print("Auto rotation:", cap.get(cv2.CAP_PROP_ORIENTATION_AUTO))

    cap.release()
