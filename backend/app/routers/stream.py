"""WebSocket ingestion + live broadcast.

Two socket types:
  /ws/ingest/{camera_id}?key=<stream_key>   -- phone camera page pushes JPEG
                                                frames in (binary or base64).
  /ws/dashboard?token=<jwt>                 -- admin dashboard receives live
                                                frames + incident events out.

Each camera gets its OWN ObjectDetector/PoseEstimator pair (see
_CAMERA_PIPELINES below). Ultralytics' built-in tracker keeps its match
history inside the model instance and assumes frames from a single
continuous source when persist=True -- sharing one model across multiple
camera streams would silently corrupt track IDs by interleaving unrelated
frames into the same tracker state. Per-camera model instances keep each
feed's tracking (and therefore abandoned-object / fight reasoning) correct.
The nano weights are small enough that this is cheap for a handful of feeds,
which fits a college-project deployment; note in README.md how to move to a
shared GPU worker pool for larger multi-camera fleets.
"""
import asyncio
import base64
import json
import logging
import time
from datetime import datetime, timezone
from typing import Dict, List

import cv2
import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

from app.config import settings
from app.database import cameras_col, zones_col, incidents_col
from app.detection.detector import ObjectDetector, WeaponDetector
from app.detection.pose import PoseEstimator
from app.detection.activity_engine import activity_engine, Event
from app.alerts.notifier import send_alert_email
from app.security import decode_token
from app.utils.storage import save_snapshot, encode_jpeg

logger = logging.getLogger("smartvision.stream")
router = APIRouter()

_CAMERA_PIPELINES: Dict[str, "_Pipeline"] = {}
_ZONE_CACHE: Dict[str, dict] = {}  # camera_id -> {"zones": [...], "t": ts}
_ZONE_CACHE_TTL = 5.0


class _Pipeline:
    def __init__(self):
        self.detector = ObjectDetector()
        self.pose = PoseEstimator()
        self.weapon = None
        if settings.WEAPON_MODEL:
            try:
                self.weapon = WeaponDetector(settings.WEAPON_MODEL)
                logger.info("Weapon detector enabled with %s", settings.WEAPON_MODEL)
            except Exception as exc:  # noqa: BLE001
                logger.error("Weapon detector disabled; could not load %s: %s", settings.WEAPON_MODEL, exc)
        self.frame_count = 0


def _get_pipeline(camera_id: str) -> _Pipeline:
    if camera_id not in _CAMERA_PIPELINES:
        _CAMERA_PIPELINES[camera_id] = _Pipeline()
    return _CAMERA_PIPELINES[camera_id]


async def _get_zones(camera_id: str) -> List[dict]:
    cached = _ZONE_CACHE.get(camera_id)
    now = time.time()
    if cached and now - cached["t"] < _ZONE_CACHE_TTL:
        return cached["zones"]
    zones = await zones_col.find({"camera_id": camera_id}).to_list(50)
    for z in zones:
        z.pop("_id", None)
    _ZONE_CACHE[camera_id] = {"zones": zones, "t": now}
    return zones


class DashboardHub:
    def __init__(self):
        self.clients: List[WebSocket] = []
        self.lock = asyncio.Lock()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        async with self.lock:
            self.clients.append(ws)

    async def disconnect(self, ws: WebSocket):
        async with self.lock:
            if ws in self.clients:
                self.clients.remove(ws)

    async def broadcast(self, message: dict):
        dead = []
        payload = json.dumps(message)
        async with self.lock:
            targets = list(self.clients)
        for client in targets:
            try:
                await client.send_text(payload)
            except Exception:
                dead.append(client)
        if dead:
            async with self.lock:
                for d in dead:
                    if d in self.clients:
                        self.clients.remove(d)


dashboard_hub = DashboardHub()


def _decode_frame(raw: bytes) -> np.ndarray | None:
    arr = np.frombuffer(raw, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return frame


async def _run_detection(pipeline: _Pipeline, frame: np.ndarray):
    loop = asyncio.get_event_loop()
    detections = await loop.run_in_executor(None, pipeline.detector.detect, frame)
    persons = await loop.run_in_executor(None, pipeline.pose.estimate, frame)
    if pipeline.weapon:
        detections.extend(await loop.run_in_executor(None, pipeline.weapon.detect, frame))
    return detections, persons


async def _handle_events(camera: dict, frame: np.ndarray, events: List[Event]):
    for ev in events:
        snapshot_rel_path = save_snapshot(camera["camera_id"], ev.event_type, frame)
        incident_doc = {
            "incident_id": f"{camera['camera_id']}_{int(time.time()*1000)}",
            "camera_id": camera["camera_id"],
            "camera_name": camera["name"],
            "event_type": ev.event_type,
            "confidence": ev.confidence,
            "snapshot_path": snapshot_rel_path,
            "details": ev.details,
            "created_at": datetime.now(timezone.utc),
            "reviewed": False,
        }
        await incidents_col.insert_one(dict(incident_doc))
        incident_doc.pop("_id", None)
        incident_doc["created_at"] = incident_doc["created_at"].isoformat()

        await dashboard_hub.broadcast({"type": "incident", "incident": incident_doc})

        subject = f"[SmartVision] {ev.event_type.replace('_', ' ').title()} detected on {camera['name']}"
        body = (
            f"Camera: {camera['name']} ({camera.get('location','')})\n"
            f"Event: {ev.event_type}\n"
            f"Confidence: {ev.confidence:.2f}\n"
            f"Details: {ev.details}\n"
            f"Time: {incident_doc['created_at']}\n"
        )
        jpeg_bytes = encode_jpeg(frame)
        asyncio.create_task(send_alert_email(subject, body, jpeg_bytes))


@router.websocket("/ws/ingest/{camera_id}")
async def ws_ingest(websocket: WebSocket, camera_id: str, key: str = Query(...)):
    camera = await cameras_col.find_one({"camera_id": camera_id})
    if not camera or camera.get("stream_key") != key:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    await cameras_col.update_one(
        {"camera_id": camera_id},
        {"$set": {"is_online": True, "last_seen": datetime.now(timezone.utc)}},
    )
    await dashboard_hub.broadcast({"type": "camera_status", "camera_id": camera_id, "is_online": True})

    pipeline = _get_pipeline(camera_id)

    try:
        while True:
            message = await websocket.receive()
            if "bytes" in message and message["bytes"] is not None:
                raw = message["bytes"]
            elif "text" in message and message["text"] is not None:
                # data URL / base64 payload from the browser canvas
                text = message["text"]
                if "," in text:
                    text = text.split(",", 1)[1]
                raw = base64.b64decode(text)
            else:
                continue

            frame = _decode_frame(raw)
            if frame is None:
                continue

            pipeline.frame_count += 1
            await cameras_col.update_one(
                {"camera_id": camera_id}, {"$set": {"last_seen": datetime.now(timezone.utc)}}
            )

            if pipeline.frame_count % settings.FRAME_SKIP != 0:
                await dashboard_hub.broadcast(
                    {
                        "type": "frame",
                        "camera_id": camera_id,
                        "image": base64.b64encode(encode_jpeg(frame)).decode(),
                        "detections": [],
                    }
                )
                await websocket.send_text("processed")
                continue

            detections, persons = await _run_detection(pipeline, frame)
            zones = await _get_zones(camera_id)
            h, w = frame.shape[:2]
            events = activity_engine.process(camera_id, w, h, detections, persons, zones)

            await dashboard_hub.broadcast(
                {
                    "type": "frame",
                    "camera_id": camera_id,
                    "image": base64.b64encode(encode_jpeg(frame)).decode(),
                    "detections": [d.to_dict() for d in detections],
                }
            )

            if events:
                await _handle_events(camera, frame, events)

            await websocket.send_text("processed")

    except WebSocketDisconnect:
        pass
    except Exception as exc:  # noqa: BLE001
        logger.exception("Ingest socket error for camera %s: %s", camera_id, exc)
    finally:
        await cameras_col.update_one(
            {"camera_id": camera_id},
            {"$set": {"is_online": False, "last_seen": datetime.now(timezone.utc)}},
        )
        await dashboard_hub.broadcast({"type": "camera_status", "camera_id": camera_id, "is_online": False})


@router.websocket("/ws/dashboard")
async def ws_dashboard(websocket: WebSocket, token: str = Query(...)):
    username = decode_token(token)
    if not username:
        await websocket.close(code=4401)
        return

    await dashboard_hub.connect(websocket)
    try:
        while True:
            # dashboard is a listen-only client; just keep the socket alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await dashboard_hub.disconnect(websocket)
