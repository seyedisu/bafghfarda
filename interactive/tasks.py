from celery import shared_task
from django.core.management import call_command


@shared_task
def purge_archive_interactive_task():
    call_command("purge_archive_interactive")
