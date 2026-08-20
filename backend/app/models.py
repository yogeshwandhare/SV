from datetime import datetime
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field
import uuid


def new_id() -> str:
    return uuid.uuid4().hex[:12]


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class CameraCreate(BaseModel):
    name: str
    location: Optional[str] = ""


class Camera(BaseModel):
    camera_id: str = Field(default_factory=new_id)
    name: str
    location: str = ""
    stream_key: str = Field(default_factory=lambda: uuid.uuid4().hex)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_online: bool = False
    last_seen: Optional[datetime] = None


class ZoneCreate(BaseModel):
    camera_id: str
    name: str
    points: List[Tuple[float, float]]  # normalized 0-1 polygon points


class Zone(ZoneCreate):
    zone_id: str = Field(default_factory=new_id)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Incident(BaseModel):
    incident_id: str = Field(default_factory=new_id)
    camera_id: str
    camera_name: str
    event_type: str  # fight | weapon | intrusion | abandoned_object
    confidence: float
    snapshot_path: Optional[str] = None
    details: dict = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed: bool = False
