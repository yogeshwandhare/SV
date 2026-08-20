"""Rule engine that turns raw detections + poses into suspicious-activity
events: fight, weapon, intrusion, abandoned_object.

Each camera gets its own CameraState so tracking history (pose velocity,
stationary-object dwell time, per-event cooldowns) never leaks across feeds.
This is intentionally a transparent, tunable rule layer on top of YOLO26
rather than a black box -- every threshold lives in app/config.py so it can
be tuned per deployment without touching this file.
"""
import math
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from shapely.geometry import Point, Polygon

from app.config import settings
from app.detection.detector import Detection
from app.detection.pose import Person, L_ELBOW, R_ELBOW, L_WRIST, R_WRIST


@dataclass
class Event:
    event_type: str
    confidence: float
    bbox: Optional[Tuple[float, float, float, float]]
    details: dict = field(default_factory=dict)


@dataclass
class _ObjectTrack:
    cls_name: str
    last_pos: Tuple[float, float]
    last_move_t: float
    first_seen_t: float
    alerted: bool = False
    last_update_t: float = 0.0


@dataclass
class _PoseHistoryEntry:
    t: float
    keypoints: list


class CameraState:
    def __init__(self):
        self.pose_history: Dict[int, deque] = {}
        self.object_tracks: Dict[int, _ObjectTrack] = {}
        self.last_alert: Dict[str, float] = {}
        self.fight_streak: int = 0

    def cooldown_ok(self, event_type: str, key: str = "") -> bool:
        now = time.time()
        alert_key = f"{event_type}:{key}"
        last = self.last_alert.get(alert_key, 0)
        if now - last >= settings.ALERT_COOLDOWN_SECONDS:
            self.last_alert[alert_key] = now
            return True
        return False


def _dist(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class ActivityEngine:
    def __init__(self):
        self._states: Dict[str, CameraState] = {}

    def _state(self, camera_id: str) -> CameraState:
        if camera_id not in self._states:
            self._states[camera_id] = CameraState()
        return self._states[camera_id]

    # ---------------------------------------------------------------
    def process(
        self,
        camera_id: str,
        frame_w: int,
        frame_h: int,
        detections: List[Detection],
        persons: List[Person],
        zones: List[dict],
    ) -> List[Event]:
        state = self._state(camera_id)
        now = time.time()
        events: List[Event] = []

        events += self._check_weapons(state, detections)
        events += self._check_intrusion(state, detections, zones, frame_w, frame_h)
        events += self._check_abandoned_objects(state, detections, now, frame_w)
        events += self._check_fight(state, persons, now, frame_w)

        return events

    # ---------------------------------------------------------------
    def _check_weapons(self, state: CameraState, detections: List[Detection]) -> List[Event]:
        events = []
        for det in detections:
            if det.cls_name in {*settings.WEAPON_CLASSES, *settings.GUN_CLASSES}:
                if state.cooldown_ok("weapon", det.cls_name):
                    events.append(
                        Event(
                            event_type="weapon",
                            confidence=det.conf,
                            bbox=det.xyxy,
                            details={"object": det.cls_name},
                        )
                    )
        return events

    # ---------------------------------------------------------------
    def _check_intrusion(
        self,
        state: CameraState,
        detections: List[Detection],
        zones: List[dict],
        frame_w: int,
        frame_h: int,
    ) -> List[Event]:
        events = []
        if not zones:
            return events
        polygons = []
        for z in zones:
            pts = [(p[0] * frame_w, p[1] * frame_h) for p in z["points"]]
            if len(pts) >= 3:
                polygons.append((z, Polygon(pts)))

        people = [d for d in detections if d.cls_name == "person"]
        for det in people:
            point = Point(det.cx, det.cy)
            for zone, poly in polygons:
                if poly.contains(point):
                    if state.cooldown_ok("intrusion", zone["zone_id"]):
                        events.append(
                            Event(
                                event_type="intrusion",
                                confidence=det.conf,
                                bbox=det.xyxy,
                                details={"zone": zone["name"], "zone_id": zone["zone_id"]},
                            )
                        )
        return events

    # ---------------------------------------------------------------
    def _check_abandoned_objects(
        self, state: CameraState, detections: List[Detection], now: float, frame_w: int
    ) -> List[Event]:
        events = []
        proximity = frame_w * settings.ABANDONED_PROXIMITY_PX_RATIO
        people = [d for d in detections if d.cls_name == "person"]
        objects = [d for d in detections if d.cls_name in settings.ABANDONED_OBJECT_CLASSES]

        seen_track_ids = set()
        for obj in objects:
            if obj.track_id is None:
                continue
            seen_track_ids.add(obj.track_id)
            pos = (obj.cx, obj.cy)
            track = state.object_tracks.get(obj.track_id)
            if track is None:
                track = _ObjectTrack(
                    cls_name=obj.cls_name, last_pos=pos, last_move_t=now, first_seen_t=now
                )
                state.object_tracks[obj.track_id] = track
            else:
                if _dist(track.last_pos, pos) > 8:  # object still moving -> reset dwell clock
                    track.last_pos = pos
                    track.last_move_t = now
                    track.alerted = False
            track.last_update_t = now

            has_owner_nearby = any(_dist((p.cx, p.cy), pos) < proximity for p in people)
            if has_owner_nearby:
                track.alerted = False
                continue

            stationary_for = now - track.last_move_t
            if stationary_for > settings.ABANDONED_THRESHOLD_SECONDS and not track.alerted:
                track.alerted = True
                events.append(
                    Event(
                        event_type="abandoned_object",
                        confidence=obj.conf,
                        bbox=obj.xyxy,
                        details={
                            "object": obj.cls_name,
                            "stationary_seconds": round(stationary_for, 1),
                        },
                    )
                )

        # prune tracks not seen for a while so memory doesn't grow unbounded
        stale = [
            tid
            for tid, t in state.object_tracks.items()
            if tid not in seen_track_ids and now - t.last_update_t > 120
        ]
        for tid in stale:
            del state.object_tracks[tid]

        return events

    # ---------------------------------------------------------------
    def _check_fight(self, state: CameraState, persons: List[Person], now: float, frame_w: int) -> List[Event]:
        events: List[Event] = []
        if len(persons) < 2:
            state.fight_streak = 0
            return events

        # update per-person keypoint history
        velocities: Dict[int, float] = {}
        for p in persons:
            if p.track_id is None:
                continue
            hist = state.pose_history.setdefault(p.track_id, deque(maxlen=6))
            hist.append(_PoseHistoryEntry(t=now, keypoints=p.keypoints))
            if len(hist) >= 2:
                velocities[p.track_id] = _limb_velocity(hist[-2], hist[-1])

        proximity = frame_w * settings.FIGHT_PROXIMITY_PX_RATIO
        fast_people = [p for p in persons if velocities.get(p.track_id, 0) > settings.FIGHT_VELOCITY_THRESHOLD]

        pair_found = False
        for i in range(len(fast_people)):
            for j in range(i + 1, len(fast_people)):
                a, b = fast_people[i], fast_people[j]
                if _dist((a.cx, a.cy), (b.cx, b.cy)) < proximity:
                    pair_found = True

        if pair_found:
            state.fight_streak += 1
        else:
            state.fight_streak = max(0, state.fight_streak - 1)

        if state.fight_streak >= settings.FIGHT_SUSTAIN_FRAMES:
            if state.cooldown_ok("fight"):
                avg_vel = sum(velocities.values()) / max(len(velocities), 1)
                confidence = min(0.95, avg_vel / (settings.FIGHT_VELOCITY_THRESHOLD * 2))
                xs = [p.xyxy[0] for p in persons] + [p.xyxy[2] for p in persons]
                ys = [p.xyxy[1] for p in persons] + [p.xyxy[3] for p in persons]
                events.append(
                    Event(
                        event_type="fight",
                        confidence=round(confidence, 3),
                        bbox=(min(xs), min(ys), max(xs), max(ys)),
                        details={"people_involved": len(fast_people)},
                    )
                )
            state.fight_streak = 0

        return events


def _limb_velocity(prev: "_PoseHistoryEntry", cur: "_PoseHistoryEntry") -> float:
    dt = max(cur.t - prev.t, 1e-3)
    total = 0.0
    count = 0
    for idx in (L_ELBOW, R_ELBOW, L_WRIST, R_WRIST):
        if idx >= len(prev.keypoints) or idx >= len(cur.keypoints):
            continue
        px, py, pc = prev.keypoints[idx]
        cx, cy, cc = cur.keypoints[idx]
        if pc < 0.3 or cc < 0.3:
            continue
        total += math.hypot(cx - px, cy - py) / dt
        count += 1
    return total / count if count else 0.0


activity_engine = ActivityEngine()
