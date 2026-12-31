from .models import Notification


def broadcast(title, body, url="/", created_at=None, target_device=""):
    """Store a notification for Android devices to fetch on their next poll.

    When target_device is given, only that device receives it; otherwise it is
    broadcast to every device.
    """
    url = (url or "/").strip() or "/"
    notification = Notification.objects.create(
        title=title[:120],
        body=body[:240],
        url=url[:500],
        target_device=(target_device or "").strip()[:64],
    )
    if created_at is not None:
        Notification.objects.filter(pk=notification.pk).update(created_at=created_at)
        notification.created_at = created_at
    return notification
