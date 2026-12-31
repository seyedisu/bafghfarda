from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from core.validators import MaxSizeValidator


class ReportStatus(models.TextChoices):
    PENDING = "pending", "در انتظار بررسی"
    APPROVED = "approved", "تایید شده"
    REJECTED = "rejected", "رد شده"
    ARCHIVED = "archived", "بایگانی"


class FollowUpStatus(models.TextChoices):
    NONE = "none", "بدون پیگیری"
    NEEDED = "needed", "نیازمند پیگیری"
    IN_PROGRESS = "in_progress", "در حال پیگیری"
    DONE = "done", "پیگیری شده"


class SiteSettings(models.Model):
    follow_up_enabled = models.BooleanField(
        default=True,
        verbose_name="فعال بودن قابلیت پیگیری گزارش",
        help_text="اگر خاموش باشد، گزینه نیازمند پیگیری در فرم ارسال گزارش نمایش داده نمی‌شود.",
    )

    class Meta:
        verbose_name = "تنظیمات سایت"
        verbose_name_plural = "تنظیمات سایت"

    def __str__(self):
        return "تنظیمات سایت"

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj


class ReportQuerySet(models.QuerySet):
    def alive(self):
        return self.exclude(status=ReportStatus.ARCHIVED)

    def archived(self):
        return self.filter(status=ReportStatus.ARCHIVED)

    def eligible_for_hard_delete(self, days=30):
        cutoff = timezone.now() - timezone.timedelta(days=days)
        return self.archived().filter(archived_at__lte=cutoff)

    def archive(self):
        pks = list(self.values_list("pk", flat=True))
        updated = self.update(
            status=ReportStatus.ARCHIVED,
            archived_at=timezone.now(),
        )
        if pks:
            from .services import archive_interactions

            archive_interactions(Report, pks)
        return updated

    def restore(self):
        return self.update(
            status=ReportStatus.PENDING,
            archived_at=None,
        )


class Report(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports",
        verbose_name="خبرنگار",
    )
    title = models.CharField(max_length=200, verbose_name="عنوان")
    slug = models.CharField(max_length=300, blank=True, verbose_name="اسلاگ")
    body = models.TextField(verbose_name="متن گزارش")
    image = models.ImageField(
        upload_to="reports/%Y/%m/%d",
        blank=True,
        verbose_name="تصویر",
        validators=[MaxSizeValidator(3000)],
        help_text="ارسال تصویر اختیاری است. حداکثر حجم تصویر ۳ مگابایت است.",
    )
    status = models.CharField(
        max_length=10,
        choices=ReportStatus.choices,
        default=ReportStatus.PENDING,
        db_index=True,
        verbose_name="وضعیت",
    )
    views = models.PositiveIntegerField(default=0, verbose_name="بازدید")
    created_at = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="زمان ارسال")
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان تایید")
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_reports",
        verbose_name="بررسی‌کننده",
    )
    archived_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="تاریخ آرشیو")
    follow_up_requested = models.BooleanField(default=False, verbose_name="نیازمند پیگیری")
    follow_up_status = models.CharField(
        max_length=20,
        choices=FollowUpStatus.choices,
        default=FollowUpStatus.NONE,
        db_index=True,
        verbose_name="وضعیت پیگیری",
    )
    follow_up_note = models.TextField(blank=True, verbose_name="نتیجه پیگیری")
    rejection_reason = models.TextField(blank=True, verbose_name="دلیل رد")
    follow_up_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="followed_up_reports",
        verbose_name="پیگیری‌کننده",
    )
    follow_up_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان پیگیری")
    is_anonymous = models.BooleanField(default=False, verbose_name="ارسال ناشناس")
    author_device_id = models.CharField(max_length=64, blank=True, default="", verbose_name="شناسه دستگاه ثبت‌کننده")
    publish_as_post = models.BooleanField(
        default=False,
        verbose_name="انتشار به‌عنوان خبر در صفحه اصلی",
        help_text="با فعال بودن این گزینه، گزارش تاییدشده به‌عنوان خبر در صفحه اصلی منتشر می‌شود.",
    )
    published_post = models.OneToOneField(
        "news.Post",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_report",
        verbose_name="خبر منتشرشده",
    )

    objects = ReportQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "گزارش خبرنگار"
        verbose_name_plural = "گزارش‌های خبرنگاران"
        permissions = [
            ("approve_reports", "Can review and approve citizen reports"),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug or self.slug == "":
            self.slug = slugify(self.title, allow_unicode=True)[:300]
        if self.status == ReportStatus.ARCHIVED:
            if not self.archived_at:
                self.archived_at = timezone.now()
        else:
            self.archived_at = None
        if self.follow_up_requested and self.follow_up_status == FollowUpStatus.NONE:
            self.follow_up_status = FollowUpStatus.NEEDED
        if not self.follow_up_requested:
            self.follow_up_status = FollowUpStatus.NONE
        super().save(*args, **kwargs)
        if self.status == ReportStatus.ARCHIVED:
            from .services import archive_interactions

            archive_interactions(Report, [self.pk])

    def get_short_url(self):
        return f"/interactive/report/{self.pk}/"

    def get_absolute_url(self):
        slug = self.slug or slugify(self.title, allow_unicode=True)[:300]
        return reverse("interactive:report_detail", kwargs={"pk": self.pk, "slug": slug})

    @property
    def real_author_name(self):
        name = f"{self.author.first_name or ''} {self.author.last_name or ''}".strip()
        return name or self.author.get_username()

    @property
    def author_name(self):
        if self.is_anonymous:
            return "ناشناس"
        return self.real_author_name

    @property
    def story_card(self):
        return "partials/_report_story_card.html"

    @property
    def is_approved(self):
        return self.status == ReportStatus.APPROVED

    @property
    def created_at_jalali(self):
        from jalali_date_new.utils import datetime2jalali

        value = timezone.localtime(self.created_at) if timezone.is_aware(self.created_at) else self.created_at
        text = datetime2jalali(value).strftime("%Y/%m/%d %H:%M")
        return text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


class CommentQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(archived_at__isnull=True, is_active=True)

    def archived(self):
        return self.filter(archived_at__isnull=False)

    def eligible_for_hard_delete(self, days=30):
        cutoff = timezone.now() - timezone.timedelta(days=days)
        return self.archived().filter(archived_at__lte=cutoff)

    def archive(self):
        return self.update(is_active=False, archived_at=timezone.now())

    def restore(self):
        return self.update(is_active=True, archived_at=None)


class Comment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="کاربر",
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    target = GenericForeignKey("content_type", "object_id")
    body = models.TextField(max_length=1000, verbose_name="متن نظر")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    archived_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="تاریخ آرشیو")
    created_at = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="زمان ثبت")

    objects = CommentQuerySet.as_manager()

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["content_type", "object_id"])]
        permissions = [
            ("moderate_comments", "Can view, archive and restore comments"),
        ]
        verbose_name = "نظر"
        verbose_name_plural = "نظرات"

    def __str__(self):
        return f"{self.user} - {self.body[:30]}"

    @property
    def author_name(self):
        name = f"{self.user.first_name or ''} {self.user.last_name or ''}".strip()
        return name or self.user.get_username()

    @property
    def created_at_jalali(self):
        from jalali_date_new.utils import datetime2jalali

        value = timezone.localtime(self.created_at) if timezone.is_aware(self.created_at) else self.created_at
        text = datetime2jalali(value).strftime("%Y/%m/%d %H:%M")
        return text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

    @property
    def archived_at_jalali(self):
        if not self.archived_at:
            return ""
        return _format_jalali(self.archived_at)


def _format_jalali(value):
    from jalali_date_new.utils import datetime2jalali

    local_value = timezone.localtime(value) if timezone.is_aware(value) else value
    text = datetime2jalali(local_value).strftime("%Y/%m/%d")
    return text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


class Reaction(models.Model):
    class Value(models.IntegerChoices):
        LIKE = 1, "پسندیدم"
        DISLIKE = -1, "نپسندیدم"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reactions",
        verbose_name="کاربر",
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    target = GenericForeignKey("content_type", "object_id")
    value = models.SmallIntegerField(choices=Value.choices, verbose_name="بازخورد")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    archived_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="تاریخ آرشیو")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="زمان ثبت")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "content_type", "object_id"],
                name="unique_user_reaction",
            )
        ]
        indexes = [models.Index(fields=["content_type", "object_id"])]
        verbose_name = "بازخورد"
        verbose_name_plural = "بازخوردها"

    def __str__(self):
        return f"{self.user} - {self.value}"
