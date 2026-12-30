from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class PhoneOTP(models.Model):
    phone = models.CharField(max_length=11, db_index=True, verbose_name="شماره تلفن")
    code = models.CharField(max_length=6, verbose_name="کد تایید")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="زمان ساخت")
    expires_at = models.DateTimeField(verbose_name="زمان انقضا")
    used = models.BooleanField(default=False, verbose_name="استفاده شده")
    attempts = models.PositiveSmallIntegerField(default=0, verbose_name="تعداد تلاش")

    class Meta:
        verbose_name = "کد تایید تلفن"
        verbose_name_plural = "کدهای تایید تلفن"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.phone} - {'used' if self.used else 'active'}"

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @classmethod
    def create_for_phone(cls, phone, code, ttl_seconds=600):
        now = timezone.now()
        return cls.objects.create(
            phone=phone,
            code=code,
            expires_at=now + timedelta(seconds=ttl_seconds),
        )


class UserBan(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ban_record",
        verbose_name="کاربر",
    )
    is_banned = models.BooleanField(default=True, verbose_name="مسدود باشد")
    reason = models.TextField(blank=True, verbose_name="دلیل مسدودی")
    archive_comments = models.BooleanField(
        default=False,
        verbose_name="آرشیو نظرها",
        help_text="اگر فعال باشد، نظرهای کاربر هنگام مسدودی آرشیو می‌شوند.",
    )
    archive_reports = models.BooleanField(
        default=False,
        verbose_name="آرشیو گزارش‌ها",
        help_text="اگر فعال باشد، گزارش‌های کاربر هنگام مسدودی آرشیو می‌شوند.",
    )
    comments_archived = models.BooleanField(default=False, verbose_name="نظرها آرشیو شدند")
    reports_archived = models.BooleanField(default=False, verbose_name="گزارش‌ها آرشیو شدند")
    banned_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان مسدودی")

    class Meta:
        verbose_name = "مسدودی کاربر"
        verbose_name_plural = "مسدودی کاربران"

    def __str__(self):
        return f"{self.user} - {'مسدود' if self.is_banned else 'آزاد'}"

    def apply(self):
        from interactive.models import Comment, Report, ReportStatus

        if self.is_banned:
            if not self.banned_at:
                self.banned_at = timezone.now()
            if self.archive_comments:
                Comment.objects.filter(
                    user=self.user, archived_at__isnull=True
                ).update(is_active=False, archived_at=timezone.now())
                self.comments_archived = True
            if self.archive_reports:
                report_pks = list(
                    Report.objects.filter(author=self.user)
                    .exclude(status=ReportStatus.ARCHIVED)
                    .values_list("pk", flat=True)
                )
                Report.objects.filter(pk__in=report_pks).update(
                    status=ReportStatus.ARCHIVED, archived_at=timezone.now()
                )
                if report_pks:
                    from interactive.services import archive_interactions

                    archive_interactions(Report, report_pks)
                self.reports_archived = True
        else:
            if self.comments_archived:
                Comment.objects.filter(
                    user=self.user, archived_at__isnull=False
                ).update(is_active=True, archived_at=None)
                self.comments_archived = False
            if self.reports_archived:
                Report.objects.filter(
                    author=self.user, status=ReportStatus.ARCHIVED
                ).update(status=ReportStatus.PENDING, archived_at=None)
                self.reports_archived = False

    def save(self, *args, **kwargs):
        self.apply()
        super().save(*args, **kwargs)


def is_user_banned(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return UserBan.objects.filter(user=user, is_banned=True).exists()
