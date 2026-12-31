from django.core.management.base import BaseCommand

from polls.models import Poll


class Command(BaseCommand):
    help = "Hard-delete polls that were archived more than 30 days ago."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=30)
        parser.add_argument("--dry-run", action="store_true", help="Only show what would be deleted, without deleting.")

    def handle(self, *args, **options):
        days = options["days"]
        dry_run = options["dry_run"]

        qs = Poll.objects.eligible_for_hard_delete(days=days)
        count = qs.count()

        if dry_run:
            self.stdout.write(self.style.WARNING(f"[Dry run] {count} poll would be permanently deleted."))
            return

        deleted_count, _ = qs.delete()
        self.stdout.write(self.style.SUCCESS(f"{deleted_count} poll permanently deleted (older than {days} days)."))