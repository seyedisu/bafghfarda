from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Report


@receiver(post_delete, sender=Report)
def delete_report_interactions(sender, instance, **kwargs):
    from .services import delete_interactions

    delete_interactions(Report, [instance.pk])
