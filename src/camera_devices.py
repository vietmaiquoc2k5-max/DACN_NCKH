"""List Windows video inputs without opening any capture streams."""

from dataclasses import dataclass
from hashlib import sha256
import os
from typing import Optional, Tuple

import cv2


@dataclass(frozen=True)
class CameraDevice:
    key: str
    name: str
    index: int


def discover_devices() -> Optional[Tuple[CameraDevice, ...]]:
    if os.name != "nt":
        return None
    try:
        from cv2_enumerate_cameras import enumerate_cameras
        # Use the same index namespace as open_opencv_capture, never CAP_ANY.
        backend = cv2.CAP_MSMF if int(cv2.__version__.split(".")[0]) >= 5 else cv2.CAP_DSHOW
        devices = []
        for info in enumerate_cameras(backend):
            identity = info.path or f"{info.name}:{info.index}"
            key = "device:" + sha256(identity.encode("utf-8")).hexdigest()
            devices.append(CameraDevice(key, info.name or "Webcam", info.index))
        return tuple(devices)
    except (ImportError, OSError, RuntimeError, ValueError, cv2.error):
        return None


def resolve_device(key: str) -> str:
    """Recheck the chosen device when saving, since unplugging can reorder indices."""
    for device in discover_devices() or ():
        if device.key == key:
            return str(device.index)
    raise ValueError("Không còn tìm thấy camera đã chọn. Hãy cắm lại hoặc chọn thiết bị khác.")
