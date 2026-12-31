from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django_ckeditor_5.fields import CKEditor5Field

from core.validators import AspectRatioValidator, MaxSizeValidator


class PollStatus(models.TextChoices):
    DRAFT = "draft", "پیش‌نویس"
    APPROVED = "approved", "منتشر شده"
    ARCHIVED = "archived", "بایگانی"


class PollQuerySet(models.QuerySet):
    def approved(self):
        return self.filter(status=PollStatus.APPROVED)

    def alive(self):
        return self.exclude(status=PollStatus.ARCHIVED)

    def archived(self):
        return self.filter(status=PollStatus.ARCHIVED)

    def visible(self):
        now = timezone.now()
        return self.filter(
            status=PollStatus.APPROVED,
            start_at__lte=now,
        ).filter(models.Q(end_at__isnull=True) | models.Q(end_at__gt=now))

    def eligible_for_hard_delete(self, days=30):
        cutoff = timezone.now() - timezone.timedelta(days=days)
        return self.archived().filter(archived_at__lte=cutoff)

    def draft(self):
        return self.update(status=PollStatus.DRAFT, push_sent_at=None, archived_at=None)

    def archive(self):
        pks = list(self.values_list("pk", flat=True))
        updated = self.update(
            status=PollStatus.ARCHIVED,
            push_sent_at=None,
            archived_at=timezone.now(),
        )
        if pks:
            from interactive.services import archive_interactions

            archive_interactions(Poll, pks)
        return updated


class Poll(models.Model):
    question = models.CharField(max_length=300, verbose_name="عنوان")
    slug = models.CharField(max_length=300, blank=True, verbose_name="اسلاگ")
    summary = models.CharField(max_length=300, null=True, blank=True, verbose_name="خلاصه")
    content = CKEditor5Field("متن", config_name="default", blank=True, default="")
    description = models.TextField(blank=True, verbose_name="توضیح کوتاه")
    image = models.ImageField(
        upload_to="polls/%Y/%m/%d",
        null=True,
        blank=True,
        verbose_name="تصویر اصلی",
        help_text="نسبت ابعاد تصویر حتماً باید 16:9 و افقی باشد (عرض بیشتر از ارتفاع؛ مثلاً 1600×900 پیکسل).",
        validators=[MaxSizeValidator(500), AspectRatioValidator(16, 9)],
    )
    image_alt = models.CharField(max_length=200, null=True, blank=True, verbose_name="توضیحات تصویر")
    allow_multiple = models.BooleanField(
        default=False,
        verbose_name="امکان انتخاب چند گزینه",
        help_text="اگر فعال باشد، کاربر می‌تواند بیش از یک گزینه انتخاب کند.",
    )
    max_choices = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="حداکثر تعداد گزینه قابل انتخاب",
        help_text="فقط وقتی چند گزینه فعال است استفاده می‌شود. خالی بگذارید تا محدودیتی نداشته باشد.",
    )
    status = models.CharField(
        max_length=10,
        choices=PollStatus.choices,
        default=PollStatus.DRAFT,
        db_index=True,
        verbose_name="وضعیت",
    )
    start_at = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="زمان شروع")
    end_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="زمان پایان")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_polls",
        verbose_name="سازنده",
    )
    created_at = models.DateTimeField(default=timezone.now, verbose_name="زمان ساخت")
    views = models.PositiveIntegerField(default=0, verbose_name="بازدید")
    meta_description = models.CharField(max_length=160, blank=True, null=True, verbose_name="خلاصه کوتاه برای مرورگر")
    send_push = models.BooleanField(
        default=True,
        verbose_name="ارسال اعلان",
        help_text="در صورت فعال بودن، هنگام انتشار نظرسنجی برای همه کاربران اعلان ارسال می‌شود.",
    )
    push_sent_at = models.DateTimeField(null=True, blank=True, editable=False, verbose_name="زمان ارسال اعلان")
    archived_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="تاریخ آرشیو")

    objects = PollQuerySet.as_manager()

    class Meta:
        ordering = ["-start_at", "-id"]
        verbose_name = "نظرسنجی"
        verbose_name_plural = "نظرسنجی‌ها"

    def __str__(self):
        return self.question

    def clean(self):
        super().clean()
        if self.start_at and self.end_at and self.end_at <= self.start_at:
            raise ValidationError({"end_at": "زمان پایان باید بعد از زمان شروع باشد."})
        if self.max_choices is not None and self.max_choices < 1:
            raise ValidationError({"max_choices": "حداکثر تعداد گزینه باید حداقل ۱ باشد."})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.question, allow_unicode=True)[:300]
        if not self.start_at:
            self.start_at = timezone.now()
        if self.status != PollStatus.APPROVED:
            self.push_sent_at = None
        if self.status == PollStatus.ARCHIVED:
            if not self.archived_at:
                self.archived_at = timezone.now()
        else:
            self.archived_at = None
        super().save(*args, **kwargs)
        if self.status == PollStatus.ARCHIVED:
            from interactive.services import archive_interactions

            archive_interactions(Poll, [self.pk])

    @property
    def is_active(self):
        now = timezone.now()
        return (
            self.status == PollStatus.APPROVED
            and self.start_at <= now
            and (self.end_at is None or self.end_at > now)
        )

    @property
    def is_ended(self):
        return self.status == PollStatus.APPROVED and self.end_at is not None and self.end_at <= timezone.now()

    def get_short_url(self):
        return f"/polls/{self.pk}/"

    def get_absolute_url(self):
        slug = self.slug or slugify(self.question, allow_unicode=True)[:300]
        return reverse("polls:detail", kwargs={"pk": self.pk, "slug": slug})

    @property
    def story_card(self):
        return "partials/_poll_story_card.html"


class PollOption(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="options", verbose_name="نظرسنجی")
    text = models.CharField(max_length=300, verbose_name="گزینه")
    order = models.PositiveIntegerField(default=0, verbose_name="ترتیب")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "گزینه نظرسنجی"
        verbose_name_plural = "گزینه‌های نظرسنجی"

    def __str__(self):
        return self.text


class PollVote(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="votes", verbose_name="نظرسنجی")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="poll_votes",
        verbose_name="کاربر",
    )
    option = models.ForeignKey(PollOption, on_delete=models.CASCADE, related_name="votes", verbose_name="گزینه")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="زمان رأی")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "user", "option"],
                name="unique_user_poll_option_vote",
            ),
        ]
        verbose_name = "رأی نظرسنجی"
        verbose_name_plural = "رأی‌های نظرسنجی"

    def __str__(self):
        return f"{self.user} - {self.option}"
