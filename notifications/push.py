from .models import Notification


def broadcast(title, body, url="/", created_at=None):
    """Store a notification for all Android devices to fetch on their next poll."""
    url = (url or "/").strip() or "/"
    notification = Notification.objects.create(title=title[:120], body=body[:240], url=url[:500])
    if created_at is not None:
        Notification.objects.filter(pk=notification.pk).update(created_at=created_at)
        notification.created_at = created_at
    return notification
