from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException

from app.database import cameras_col
from app.models import Camera, CameraCreate
from app.security import get_current_user

router = APIRouter(prefix="/api/cameras", tags=["cameras"])


@router.get("")
async def list_cameras(user=Depends(get_current_user)):
    cams = await cameras_col.find().to_list(200)
    for c in cams:
        c.pop("_id", None)
    return cams


@router.post("", response_model=Camera)
async def create_camera(payload: CameraCreate, user=Depends(get_current_user)):
    cam = Camera(name=payload.name, location=payload.location or "")
    await cameras_col.insert_one(cam.model_dump())
    return cam


@router.delete("/{camera_id}")
async def delete_camera(camera_id: str, user=Depends(get_current_user)):
    result = await cameras_col.delete_one({"camera_id": camera_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"ok": True}
