"""Pose estimation wrapper around Ultralytics YOLO26-pose.

Returns per-person COCO-17 keypoints with a persistent track_id. Consumed by
activity_engine.FightDetector, which looks at wrist/elbow velocity between
frames as a lightweight, CPU-friendly proxy for aggressive motion -- see
README.md for how to swap this for a trained 3D-CNN action-recognition model
(Carreira & Zisserman / Kinetics-style) for higher accuracy.
"""
from typing import List, Optional
import numpy as np
from ultralytics import YOLO

from app.config import settings

# COCO-17 keypoint indices we care about for the fight heuristic
L_ELBOW, R_ELBOW, L_WRIST, R_WRIST = 7, 8, 9, 10


class Person:
    __slots__ = ("track_id", "xyxy", "keypoints", "conf", "cx", "cy")

    def __init__(self, track_id: Optional[int], xyxy, keypoints, conf: float):
        self.track_id = track_id
        self.xyxy = xyxy
        self.keypoints = keypoints  # list[(x, y, conf)] len 17
        self.conf = conf
        self.cx = (xyxy[0] + xyxy[2]) / 2.0
        self.cy = (xyxy[1] + xyxy[3]) / 2.0


class PoseEstimator:
    def __init__(self, weights: Optional[str] = None):
        self.model = YOLO(weights or settings.POSE_MODEL)

    def estimate(self, frame: np.ndarray) -> List[Person]:
        results = self.model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            imgsz=settings.INFERENCE_SIZE,
            verbose=False,
        )
        people: List[Person] = []
        if not results:
            return people
        r = results[0]
        if r.keypoints is None or r.boxes is None or len(r.boxes) == 0:
            return people
        kp_xy = r.keypoints.xy.cpu().numpy()  # (N, 17, 2)
        kp_conf = r.keypoints.conf.cpu().numpy() if r.keypoints.conf is not None else None
        for i, box in enumerate(r.boxes):
            xyxy = tuple(float(v) for v in box.xyxy[0].tolist())
            conf = float(box.conf[0])
            track_id = int(box.id[0]) if box.id is not None else None
            kpts = kp_xy[i]
            confs = kp_conf[i] if kp_conf is not None else np.ones(len(kpts))
            keypoints = [(float(x), float(y), float(c)) for (x, y), c in zip(kpts, confs)]
            people.append(Person(track_id, xyxy, keypoints, conf))
        return people
