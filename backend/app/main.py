import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import ensure_indexes, users_col
from app.security import hash_password
from app.routers import auth, cameras, zones, incidents, stats, stream

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("smartvision")

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(cameras.router)
app.include_router(zones.router)
app.include_router(incidents.router)
app.include_router(stats.router)
app.include_router(stream.router)

app.mount("/snapshots", StaticFiles(directory=settings.SNAPSHOT_DIR), name="snapshots")


@app.on_event("startup")
async def on_startup():
    await ensure_indexes()

    existing = await users_col.find_one({"username": settings.ADMIN_USERNAME})
    if not existing:
        await users_col.insert_one(
            {
                "username": settings.ADMIN_USERNAME,
                "password_hash": hash_password(settings.ADMIN_PASSWORD),
            }
        )
        logger.info("Seeded default admin user '%s'", settings.ADMIN_USERNAME)

    # Warm up the detection models once at startup so the first live frame
    # from a phone doesn't stall on a cold model load.
    try:
        from app.detection.detector import ObjectDetector
        from app.detection.pose import PoseEstimator

        ObjectDetector()
        PoseEstimator()
        logger.info("YOLO26 detection + pose models loaded")
    except Exception as exc:  # noqa: BLE001
        logger.error("Model warm-up failed (will retry lazily per camera): %s", exc)


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME}
