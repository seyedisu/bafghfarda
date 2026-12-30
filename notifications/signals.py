import logging

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from news.models import Post, PostStatus

from .tasks import notify_new_posts_task

logger = logging.getLogger(__name__)


def _dispatch():
    try:
        notify_new_posts_task.delay()
    except Exception:
        logger.exception("Could not queue new-post notification")


@receiver(post_save, sender=Post)
def post_saved(sender, instance, **kwargs):
    if (
        instance.status == PostStatus.PUBLISHED
        and instance.send_push
        and instance.publish_date
        and instance.publish_date <= timezone.now()
        and instance.push_sent_at is None
    ):
        transaction.on_commit(_dispatch)
