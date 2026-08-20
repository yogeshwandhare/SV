"""Email alerting via SMTP (works with a free Gmail App Password, or any
other SMTP provider). Sending is fire-and-forget from an async context so it
never blocks the detection loop; failures are logged, not raised, so a bad
SMTP config can't take down ingestion.
"""
import logging
from email.message import EmailMessage

import aiosmtplib

from app.config import settings

logger = logging.getLogger("smartvision.alerts")


async def send_alert_email(subject: str, body: str, image_bytes: bytes | None = None, filename: str = "snapshot.jpg"):
    if not settings.SMTP_ENABLED:
        logger.info("SMTP disabled - skipping email alert: %s", subject)
        return
    if not settings.SMTP_USER or not settings.ALERT_EMAIL_TO:
        logger.warning("SMTP_ENABLED but SMTP_USER/ALERT_EMAIL_TO not set - skipping alert")
        return

    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = settings.ALERT_EMAIL_TO
    msg["Subject"] = subject
    msg.set_content(body)

    if image_bytes:
        msg.add_attachment(image_bytes, maintype="image", subtype="jpeg", filename=filename)

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            start_tls=True,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
        )
        logger.info("Alert email sent: %s", subject)
    except Exception as exc:  # noqa: BLE001 - never let alerting crash ingestion
        logger.error("Failed to send alert email: %s", exc)
