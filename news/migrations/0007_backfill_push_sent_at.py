from django.db import migrations
from django.utils import timezone


def backfill(apps, schema_editor):
    Post = apps.get_model("news", "Post")
    now = timezone.now()
    Post.objects.filter(
        push_sent_at__isnull=True,
        status="published",
        publish_date__lte=now,
    ).update(push_sent_at=now)


class Migration(migrations.Migration):

    dependencies = [
        ("news", "0006_post_push_sent_at"),
    ]

    operations = [
        migrations.RunPython(backfill, migrations.RunPython.noop),
    ]
