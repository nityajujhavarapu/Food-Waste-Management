from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Notification, User


def add_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    category: str,
    dedup_key: str | None = None,
) -> Notification | None:
    if dedup_key:
        existing = db.scalar(
            select(Notification.id).where(
                Notification.user_id == user_id,
                Notification.dedup_key == dedup_key,
            )
        )
        if existing is not None:
            return None
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        dedup_key=dedup_key,
    )
    db.add(notification)
    return notification
