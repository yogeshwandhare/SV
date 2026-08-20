from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

client = AsyncIOMotorClient(settings.MONGO_URI)
db = client[settings.MONGO_DB]

users_col = db["users"]
cameras_col = db["cameras"]
zones_col = db["zones"]
incidents_col = db["incidents"]


async def ensure_indexes():
    await users_col.create_index("username", unique=True)
    await cameras_col.create_index("camera_id", unique=True)
    await cameras_col.create_index("stream_key", unique=True)
    await zones_col.create_index("camera_id")
    await incidents_col.create_index([("camera_id", 1), ("created_at", -1)])
    await incidents_col.create_index("event_type")
