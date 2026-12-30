from django.core.management.base import BaseCommand
from django.utils import timezone

from home.models import Ad

class Command(BaseCommand):
    help="delete expires ads"

    def handle(self, *args, **options):

        expired = Ad.objects.filter(expires_date__lte=timezone.now())
        count = expired.count()
        expired.delete()
        self.stdout.write(self.style.SUCCESS(f"{count} expired ad deleted."))