from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "SmartVision"
    ENV: str = "development"

    MONGO_URI: str = "mongodb://mongo:27017"
    MONGO_DB: str = "smartvision"

    JWT_SECRET: str = "change-this-secret-in-.env"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 720

    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "changeme123"

    CORS_ORIGINS: List[str] = ["*"]

    # Ultralytics YOLO26 (latest Ultralytics release, Jan 2026) -- nano scale
    # for CPU-friendly real-time inference. Swap for yolo26s/m + a GPU if
    # available for higher accuracy.
    DETECTION_MODEL: str = "yolo26n.pt"
    POSE_MODEL: str = "yolo26n-pose.pt"
    DETECTION_CONF: float = 0.45
    INFERENCE_SIZE: int = 512
    WEAPON_CLASSES: List[str] = ["knife"]
    # Optional weapon-trained YOLO weights. The stock COCO detector does not
    # recognise firearms; mount a validated gun model at this path to enable it.
    WEAPON_MODEL: str = ""
    WEAPON_CONF: float = 0.45
    GUN_CLASSES: List[str] = ["gun", "handgun", "pistol", "rifle", "firearm"]
    ABANDONED_OBJECT_CLASSES: List[str] = ["backpack", "suitcase", "handbag"]

    FRAME_SKIP: int = 1
    ABANDONED_THRESHOLD_SECONDS: int = 25
    ABANDONED_PROXIMITY_PX_RATIO: float = 0.15
    FIGHT_VELOCITY_THRESHOLD: float = 55.0
    FIGHT_PROXIMITY_PX_RATIO: float = 0.22
    FIGHT_SUSTAIN_FRAMES: int = 3
    ALERT_COOLDOWN_SECONDS: int = 45

    SNAPSHOT_DIR: str = "/app/storage/snapshots"

    SMTP_ENABLED: bool = False
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    ALERT_EMAIL_TO: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
