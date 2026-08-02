from celery import Celery

from app.core.config import settings

celery_app = Celery("lms", broker=settings.redis_url, backend=settings.redis_url)


@celery_app.task(name="notifications.send")
def send_notification(notification_id: str) -> dict[str, str]:
    return {"notification_id": notification_id, "status": "queued"}
