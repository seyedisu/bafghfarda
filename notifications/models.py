from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Device(models.Model):
    device_id = models.CharField(max_length=64, unique=True, verbose_name="شناسه دستگاه")
    platform = models.CharField(max_length=20, default="android", verbose_name="پلتفرم")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name="آخرین اتصال")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="زمان ثبت")

    class Meta:
        verbose_name = "دستگاه (اپ اندروید)"
        verbose_name_plural = "دستگاه‌های اپ اندروید"

    def __str__(self):
        return f"{self.platform}: {self.device_id[:16]}..."


class Notification(models.Model):
    title = models.CharField(max_length=120, verbose_name="عنوان")
    body = models.TextField(verbose_name="متن")
    url = models.CharField(max_length=500, blank=True, default="/", verbose_name="لینک")
    target_device = models.CharField(max_length=64, blank=True, default="", db_index=True, verbose_name="دستگاه مقصد")
    created_at = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="زمان ساخت")

    class Meta:
        verbose_name = "اعلان ارسال‌شده"
        verbose_name_plural = "اعلان‌های ارسال‌شده"
        ordering = ["-id"]

    def __str__(self):
        return self.title


class ScheduledNotificationStatus(models.TextChoices):
    PENDING = "pending", "در انتظار ارسال"
    SENDING = "sending", "در حال ارسال"
    SENT = "sent", "ارسال شده"
    FAILED = "failed", "خطا در ارسال"
    CANCELED = "canceled", "لغو شده"


class ScheduledNotification(models.Model):
    title = models.CharField(max_length=120, verbose_name="عنوان اعلان")
    body = models.TextField(
        verbose_name="متن اعلان",
        help_text="متن کوتاه اعلان (حداکثر ۲۴۰ کاراکتر).",
    )
    url = models.CharField(
        max_length=500,
        blank=True,
        default="/",
        verbose_name="لینک صفحه مقصد",
        help_text="لینک نسبی صفحه‌ای که با کلیک روی اعلان باز می‌شود؛ مثلاً / یا /news/123/",
    )
    scheduled_at = models.DateTimeField(verbose_name="زمان ارسال")
    status = models.CharField(
        max_length=10,
        choices=ScheduledNotificationStatus.choices,
        default=ScheduledNotificationStatus.PENDING,
        verbose_name="وضعیت",
    )
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان ارسال واقعی")
    result = models.TextField(blank=True, default="", verbose_name="نتیجه ارسال")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="زمان ساخت")

    class Meta:
        verbose_name = "اعلان زمان‌بندی‌شده"
        verbose_name_plural = "اعلان‌های زمان‌بندی‌شده"
        ordering = ["-scheduled_at"]

    def clean(self):
        if self.body and len(self.body) > 240:
            raise ValidationError({"body": "متن اعلان نباید بیشتر از ۲۴۰ کاراکتر باشد."})

    def __str__(self):
        return self.title
