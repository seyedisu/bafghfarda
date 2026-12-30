import logging

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from .models import Notification, ScheduledNotification, ScheduledNotificationStatus
from .push import broadcast

logger = logging.getLogger(__name__)


@shared_task
def broadcast_task(title, body, url="/"):
    notification = broadcast(title, body, url)
    return notification.id


@shared_task
def notify_new_posts_task():
    from news.models import Post, PostStatus

    now = timezone.now()
    sent = 0
    qs = Post.objects.filter(
        status=PostStatus.PUBLISHED,
        send_push=True,
        publish_date__lte=now,
        push_sent_at__isnull=True,
    )
    for post in qs.iterator():
        with transaction.atomic():
            claimed = Post.objects.filter(
                pk=post.pk,
                push_sent_at__isnull=True,
                status=PostStatus.PUBLISHED,
                send_push=True,
            ).update(push_sent_at=now)
        if not claimed:
            continue
        try:
            broadcast(
                "خبر جدید",
                post.title[:200],
                post.get_absolute_url(),
                created_at=post.publish_date,
            )
            sent += 1
        except Exception:
            logger.exception("Broadcast for post %s failed", post.pk)
            Post.objects.filter(pk=post.pk).update(push_sent_at=None)
    return sent


@shared_task
def notify_new_polls_task():
    from polls.models import Poll, PollStatus

    now = timezone.now()
    sent = 0
    qs = Poll.objects.filter(
        status=PollStatus.APPROVED,
        send_push=True,
        start_at__lte=now,
        push_sent_at__isnull=True,
    )
    for poll in qs.iterator():
        with transaction.atomic():
            claimed = Poll.objects.filter(
                pk=poll.pk,
                push_sent_at__isnull=True,
                status=PollStatus.APPROVED,
                send_push=True,
            ).update(push_sent_at=now)
        if not claimed:
            continue
        try:
            broadcast(
                "نظرسنجی جدید",
                poll.question[:200],
                poll.get_absolute_url(),
                created_at=poll.start_at,
            )
            sent += 1
        except Exception:
            logger.exception("Broadcast for poll %s failed", poll.pk)
            Poll.objects.filter(pk=poll.pk).update(push_sent_at=None)
    return sent


@shared_task
def send_scheduled_notifications_task():
    now = timezone.now()
    due = ScheduledNotification.objects.filter(
        status=ScheduledNotificationStatus.PENDING,
        scheduled_at__lte=now,
    )
    sent = 0
    for notification in due.iterator():
        with transaction.atomic():
            claimed = ScheduledNotification.objects.filter(
                pk=notification.pk,
                status=ScheduledNotificationStatus.PENDING,
            ).update(status=ScheduledNotificationStatus.SENDING)
        if not claimed:
            continue
        try:
            result = broadcast(notification.title, notification.body, notification.url or "/")
            Notification.objects.filter(pk=result.pk).update(created_at=now)
            notification.status = ScheduledNotificationStatus.SENT
            notification.sent_at = timezone.now()
            notification.result = f"اعلان شماره {result.pk} ثبت شد."
            sent += 1
        except Exception as exc:
            logger.exception("Scheduled notification %s failed", notification.pk)
            notification.status = ScheduledNotificationStatus.FAILED
            notification.result = str(exc)[:1000]
        notification.save(update_fields=["status", "sent_at", "result"])
    return sent
