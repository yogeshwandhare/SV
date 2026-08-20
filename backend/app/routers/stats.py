from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends

from app.database import incidents_col, cameras_col
from app.security import get_current_user

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
async def get_stats(user=Depends(get_current_user)):
    total_cameras = await cameras_col.count_documents({})
    online_cameras = await cameras_col.count_documents({"is_online": True})

    since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
    incidents_today = await incidents_col.count_documents({"created_at": {"$gte": since_24h}})

    pipeline_by_type = [{"$group": {"_id": "$event_type", "count": {"$sum": 1}}}]
    by_type = await incidents_col.aggregate(pipeline_by_type).to_list(20)
    by_type_map = {row["_id"]: row["count"] for row in by_type}

    since_7d = datetime.now(timezone.utc) - timedelta(days=7)
    timeline_pipeline = [
        {"$match": {"created_at": {"$gte": since_7d}}},
        {
            "$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "count": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
    ]
    timeline = await incidents_col.aggregate(timeline_pipeline).to_list(30)

    return {
        "total_cameras": total_cameras,
        "online_cameras": online_cameras,
        "incidents_today": incidents_today,
        "incidents_by_type": by_type_map,
        "timeline_7d": [{"date": row["_id"], "count": row["count"]} for row in timeline],
    }
