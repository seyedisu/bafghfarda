from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("news", "0007_backfill_push_sent_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="post",
            name="send_push",
            field=models.BooleanField(
                default=True,
                help_text="اگر تیک داشته باشد، هنگام انتشار خبر برای کاربران اپ اندروید اعلان ارسال می‌شود.",
                verbose_name="ارسال اعلان",
            ),
        ),
    ]
