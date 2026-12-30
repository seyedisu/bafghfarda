import logging

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import Poll, PollStatus
from notifications.tasks import notify_new_polls_task

logger = logging.getLogger(__name__)


def _dispatch():
    try:
        notify_new_polls_task()
    except Exception:
        logger.exception("Could not send new-poll notification")


@receiver(post_delete, sender=Poll)
def delete_poll_interactions(sender, instance, **kwargs):
    from interactive.services import delete_interactions

    delete_interactions(Poll, [instance.pk])


@receiver(post_save, sender=Poll)
def poll_saved(sender, instance, **kwargs):
    if (
        instance.status == PollStatus.APPROVED
        and instance.send_push
        and instance.start_at
        and instance.start_at <= timezone.now()
        and instance.push_sent_at is None
    ):
        transaction.on_commit(_dispatch)
