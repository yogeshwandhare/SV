import os
import time
import cv2
import numpy as np

from app.config import settings


def save_snapshot(camera_id: str, event_type: str, frame: np.ndarray) -> str:
    """Persist a JPEG snapshot to disk and return its relative path
    (served statically at /snapshots/<...> by main.py)."""
    cam_dir = os.path.join(settings.SNAPSHOT_DIR, camera_id)
    os.makedirs(cam_dir, exist_ok=True)
    fname = f"{event_type}_{int(time.time() * 1000)}.jpg"
    fpath = os.path.join(cam_dir, fname)
    cv2.imwrite(fpath, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    return f"{camera_id}/{fname}"


def encode_jpeg(frame: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
    return buf.tobytes() if ok else b""
