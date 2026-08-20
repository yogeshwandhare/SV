from fastapi import APIRouter, Depends, HTTPException

from app.database import zones_col
from app.models import Zone, ZoneCreate
from app.security import get_current_user

router = APIRouter(prefix="/api/zones", tags=["zones"])


@router.get("")
async def list_zones(camera_id: str | None = None, user=Depends(get_current_user)):
    query = {"camera_id": camera_id} if camera_id else {}
    zones = await zones_col.find(query).to_list(500)
    for z in zones:
        z.pop("_id", None)
    return zones


@router.post("", response_model=Zone)
async def create_zone(payload: ZoneCreate, user=Depends(get_current_user)):
    zone = Zone(**payload.model_dump())
    await zones_col.insert_one(zone.model_dump())
    return zone


@router.delete("/{zone_id}")
async def delete_zone(zone_id: str, user=Depends(get_current_user)):
    result = await zones_col.delete_one({"zone_id": zone_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Zone not found")
    return {"ok": True}
