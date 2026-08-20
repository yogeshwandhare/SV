"""Object detection wrapper around Ultralytics YOLO26.

Uses YOLO's built-in ByteTrack integration (model.track) rather than a plain
model.predict call, so every box carries a persistent track_id across frames.
That track_id is what the activity engine uses to reason over time -- e.g.
"has this bag been sitting still with nobody near it for 25 seconds?" is not
answerable from a single frame, only from a tracked history.
"""
from typing import List, Optional
import numpy as np
from ultralytics import YOLO

from app.config import settings


class Detection:
    __slots__ = ("track_id", "cls_name", "conf", "xyxy", "cx", "cy")

    def __init__(self, track_id: Optional[int], cls_name: str, conf: float, xyxy):
        self.track_id = track_id
        self.cls_name = cls_name
        self.conf = conf
        self.xyxy = xyxy  # (x1, y1, x2, y2) in pixel coords
        self.cx = (xyxy[0] + xyxy[2]) / 2.0
        self.cy = (xyxy[1] + xyxy[3]) / 2.0

    def to_dict(self):
        return {
            "track_id": self.track_id,
            "class": self.cls_name,
            "confidence": round(float(self.conf), 3),
            "bbox": [round(float(v), 1) for v in self.xyxy],
        }


class ObjectDetector:
    def __init__(self, weights: Optional[str] = None, conf: Optional[float] = None):
        self.model = YOLO(weights or settings.DETECTION_MODEL)
        self.conf = conf if conf is not None else settings.DETECTION_CONF

    def detect(self, frame: np.ndarray) -> List[Detection]:
        results = self.model.track(
            frame,
            conf=self.conf,
            persist=True,
            tracker="bytetrack.yaml",
            imgsz=settings.INFERENCE_SIZE,
            verbose=False,
        )
        out: List[Detection] = []
        if not results:
            return out
        r = results[0]
        if r.boxes is None or len(r.boxes) == 0:
            return out
        names = r.names
        for box in r.boxes:
            cls_id = int(box.cls[0])
            cls_name = names.get(cls_id, str(cls_id))
            conf = float(box.conf[0])
            xyxy = tuple(float(v) for v in box.xyxy[0].tolist())
            track_id = int(box.id[0]) if box.id is not None else None
            out.append(Detection(track_id, cls_name, conf, xyxy))
        return out


class WeaponDetector:
    """Optional detector backed by weapon-specific YOLO weights.

    General COCO weights do not contain a gun class, so this stays disabled
    until WEAPON_MODEL points to a model trained to recognise firearms.
    """

    def __init__(self, weights: str):
        self.model = YOLO(weights)
        # YOLO-World accepts custom text classes. For a conventional
        # weapon-trained model this method is absent, and its native labels
        # are used instead.
        if hasattr(self.model, "set_classes"):
            self.model.set_classes(settings.GUN_CLASSES)

    def detect(self, frame: np.ndarray) -> List[Detection]:
        results = self.model.predict(
            frame,
            conf=settings.WEAPON_CONF,
            imgsz=settings.INFERENCE_SIZE,
            verbose=False,
        )
        out: List[Detection] = []
        if not results:
            return out
        r = results[0]
        if r.boxes is None or len(r.boxes) == 0:
            return out
        names = r.names
        for box in r.boxes:
            cls_id = int(box.cls[0])
            cls_name = str(names.get(cls_id, cls_id)).lower()
            if cls_name not in settings.GUN_CLASSES:
                continue
            xyxy = tuple(float(v) for v in box.xyxy[0].tolist())
            out.append(Detection(None, cls_name, float(box.conf[0]), xyxy))
        return out
