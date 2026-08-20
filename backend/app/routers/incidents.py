from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

from app.database import incidents_col
from app.security import get_current_user

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("")
async def list_incidents(
    camera_id: Optional[str] = None,
    event_type: Optional[str] = None,
    limit: int = 100,
    user=Depends(get_current_user),
):
    query = {}
    if camera_id:
        query["camera_id"] = camera_id
    if event_type:
        query["event_type"] = event_type
    cursor = incidents_col.find(query).sort("created_at", -1).limit(min(limit, 500))
    items = await cursor.to_list(500)
    for i in items:
        i.pop("_id", None)
    return items


@router.get("/{incident_id}")
async def get_incident(incident_id: str, user=Depends(get_current_user)):
    incident = await incidents_col.find_one({"incident_id": incident_id})
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident.pop("_id", None)
    return incident


@router.patch("/{incident_id}/review")
async def mark_reviewed(incident_id: str, user=Depends(get_current_user)):
    result = await incidents_col.update_one({"incident_id": incident_id}, {"$set": {"reviewed": True}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {"ok": True}
