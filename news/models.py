from django.db import models
from django.conf import settings
from django.utils import timezone
from django_ckeditor_5.fields import CKEditor5Field
from django.utils.text import slugify
from django.urls import reverse
from core.validators import MaxSizeValidator, AspectRatioValidator

# Create your models here.

class Category(models.Model):
    name = models.CharField(max_length=15, unique=True, verbose_name = "عنوان")
    slug = models.SlugField(max_length=20, blank=True, unique=True, verbose_name="اسلاگ")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)
   
    def get_absolute_url(self):
        return reverse("category:detail", kwargs={"slug": self.slug})

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "دسته بندی"
        verbose_name_plural = "دسته بندی ها"

class Tag(models.Model):
    name = models.CharField(max_length=15, unique=True, verbose_name = "عنوان")
    slug = models.SlugField(max_length=20, blank=True, unique=True, verbose_name="اسلاگ")
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)
       
    def get_absolute_url(self):
        return reverse("tag:detail", kwargs={"slug": self.slug})

    def __str__(self):
        return self.name
        
    class Meta:
        verbose_name = "برچسب"
        verbose_name_plural = "برچسب ها"
        
    

class PostStatus(models.TextChoices):
    DRAFT = 'draft', 'پیش‌نویس'
    PUBLISHED = 'published', 'انتشار'
    ARCHIVED = 'archived', 'بایگانی'

class PostQuerySet(models.QuerySet):
    def published(self):
        return self.filter(
            status=PostStatus.PUBLISHED,
            publish_date__lte=timezone.now(),
        )

    def alive(self):
        return self.exclude(status=PostStatus.ARCHIVED)

    def archived(self):
        return self.filter(status=PostStatus.ARCHIVED)

    def drafted(self):
            return self.filter(status=PostStatus.DRAFT)

    def eligible_for_hard_delete(self, days=30):
        cutoff = timezone.now() - timezone.timedelta(days=days)
        return self.archived().filter(archived_at__lte=cutoff)

    def publish(self, publish_time=None):
        if publish_time is None:
            publish_time = timezone.now()
        return self.update(
            status=PostStatus.PUBLISHED,
            publish_date=publish_time,
            archived_at=None,
            updated_date=timezone.now(),
        )

    def draft(self):
        return self.update(
            status=PostStatus.DRAFT,
            publish_date=None,
            archived_at=None,
            updated_date=timezone.now(),
            push_sent_at=None,
        )

    def archive(self):
        pks = list(self.values_list("pk", flat=True))
        updated = self.update(
            status=PostStatus.ARCHIVED,
            publish_date=None,
            archived_at=timezone.now(),
            updated_date=timezone.now(),
            push_sent_at=None,
        )
        if pks:
            from interactive.services import archive_interactions

            archive_interactions(Post, pks)
        return updated
        


class Post(models.Model):
    title = models.CharField(max_length=200, verbose_name = "عنوان")
    slug = models.CharField(max_length=300, blank=True, verbose_name = "اسلاگ")
    summary = models.CharField(max_length=300, null=True, blank=True, verbose_name="خلاصه")
    content = CKEditor5Field("محتوا", config_name="default",)

    image = models.ImageField(
        upload_to="news/%Y/%m/%d",
        null=True,
        blank=True,
        verbose_name="تصویر اصلی",
        help_text="نسبت ابعاد تصویر حتماً باید 16:9 و افقی باشد (عرض بیشتر از ارتفاع؛ مثلاً 1600×900 پیکسل).",
        validators=[MaxSizeValidator(500), AspectRatioValidator(16, 9)],
    )
    image_alt = models.CharField(max_length=200, null=True, blank=True, verbose_name = "توضیحات تصویر")

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="posts",
        verbose_name = "نویسنده"
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name="posts",
        verbose_name = "دسته بندی"
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts", verbose_name = "برچسب")

    status = models.CharField(max_length=10, choices=PostStatus.choices, default=PostStatus.DRAFT, verbose_name = "وضعیت")
    publish_date = models.DateTimeField(default=timezone.now, db_index=True, blank=True, null=True, verbose_name = "تاریخ انتشار")

    views = models.PositiveIntegerField(default=0, verbose_name = "بازدید")

    meta_description = models.CharField(max_length=160, blank=True, null=True, verbose_name = "خلاصه کوتاه برای مرورگر")

    created_date = models.DateTimeField(default=timezone.now, editable=True, verbose_name = "تاریخ ایجاد")
    updated_date = models.DateTimeField(default=timezone.now, editable=True, verbose_name = "تاریخ آخرین تغیرات")
    archived_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name = "تاریخ آرشیو")
    send_push = models.BooleanField(
        default=True,
        verbose_name="ارسال اعلان",
        help_text="اگر تیک داشته باشد، هنگام انتشار خبر برای کاربران اپ اندروید اعلان ارسال می‌شود.",
    )
    push_sent_at = models.DateTimeField(null=True, blank=True, editable=False, db_index=True, verbose_name="زمان ارسال اعلان")

    objects = PostQuerySet.as_manager()


    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)

        if not getattr(self, "_manual_timestamps", False):
            if not self.pk:
                self.created_date = timezone.now()
            self.updated_date = timezone.now()

        match self.status:
            case PostStatus.PUBLISHED:
                if not self.publish_date:
                    self.publish_date = timezone.now()
                self.archived_at = None
            case PostStatus.DRAFT:
                self.publish_date = None
                self.archived_at = None
            case PostStatus.ARCHIVED:
                if not self.archived_at:
                    self.archived_at = timezone.now()
                self.publish_date = None

        if self.status != PostStatus.PUBLISHED:
            self.push_sent_at = None

        super().save(*args, **kwargs)
        if self.status == PostStatus.ARCHIVED:
            from interactive.services import archive_interactions

            archive_interactions(Post, [self.pk])

    def get_absolute_url(self):
        return reverse("news:detail", kwargs={"pk": self.pk, "slug": self.slug})

    def archive(self):
        self.archived_at = timezone.now()
        self.status = PostStatus.ARCHIVED
        self.save(update_fields=["archived_at", "status"])

    @property
    def story_card(self):
        return "partials/_new_story_card.html"

    class Meta:
        permissions = [
            ("view_all_posts", "Can view all posts."),
            ("change_all_posts", "Can change all posts"),
            ("delete_posts", "Can permanently delete posts"),
        ]
        indexes = [
            models.Index(fields=["status", "publish_date"]),
            models.Index(fields=["category", "status"]),
        ]
        verbose_name = "پست"
        verbose_name_plural = "پست ها"


class PostImage(models.Model):
    """تصاویر گالری یک خبر (اختیاری)."""

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="gallery_images",
        verbose_name="خبر",
    )
    image = models.ImageField(
        upload_to="news/gallery/%Y/%m/%d",
        verbose_name="تصویر",
        help_text="حداکثر حجم ۵۰۰ کیلوبایت. هر ابعادی مجاز است.",
        validators=[MaxSizeValidator(500)],
    )
    caption = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="توضیح تصویر",
    )
    order = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتیب",
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "تصویر گالری"
        verbose_name_plural = "تصاویر گالری"

    def __str__(self):
        return f"{self.post.title} - {self.id}"
