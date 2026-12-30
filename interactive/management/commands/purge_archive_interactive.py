from django.core.management.base import BaseCommand

from interactive.models import Comment, Report


class Command(BaseCommand):
    help = "Hard-delete archived comments and reports older than 30 days."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=30)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        days = options["days"]
        dry_run = options["dry_run"]
        comments = Comment.objects.eligible_for_hard_delete(days=days)
        reports = Report.objects.eligible_for_hard_delete(days=days)
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"[Dry run] {comments.count()} comment(s) and {reports.count()} report(s) would be deleted."
                )
            )
            return
        c_count, _ = comments.delete()
        r_count, _ = reports.delete()
        self.stdout.write(
            self.style.SUCCESS(
                f"{c_count} comment/related rows and {r_count} report/related rows permanently deleted."
            )
        )
