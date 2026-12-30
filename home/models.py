from django.db import models
from news.models import Post
from django.utils import timezone
from core.validators import MaxSizeValidator

# Create your models here.

class SpecialPost(models.Model):
    post = models.OneToOneField(
        Post,
        on_delete=models.CASCADE,
        related_name="specialed",
        verbose_name = "پست"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name = "زمان ساخت")

    class Meta:
        verbose_name = "پست‌های ویژه"
        verbose_name_plural = "پست ویژه"

class FeaturedPost(models.Model):
    post = models.OneToOneField(
        Post,
        on_delete=models.CASCADE,
        related_name="featured",
        verbose_name = "پست"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name = "زمان ساخت")

    class Meta:
        verbose_name = "پست منتخب"
        verbose_name_plural = "پست های منتخب"

class AdLocations(models.TextChoices):
    TOP = "top", "بالای صفحه اصلی"
    DOWN = "down", "پایین صفحه اصلی"
    ARTICLE = "article", "داخل صفحه خبر"
    INTERACTIVE = "interactive", "صفحه تعاملی"

def default_expiry():
    return timezone.now() + timezone.timedelta(days=7)
class Ad(models.Model):
    title = models.CharField(max_length=100, verbose_name="عنوان")
    desktop_image = models.ImageField(
        upload_to="ads/%Y/%m/%d",
        verbose_name="بنر دسکتاپ",
        help_text="بنر باید به صورت نواری و کشیده باشد (عرض زیاد و ارتفاع کم؛ مثلاً ۱۲۰۰×۱۵۰ پیکسل).",
        validators=[MaxSizeValidator(300)],
    )
    mobile_image = models.ImageField(
        upload_to="ads/%Y/%m/%d",
        verbose_name="بنر موبایل",
        help_text="بنر باید به صورت نواری و کشیده باشد (عرض زیاد و ارتفاع کم؛ مثلاً ۱۲۰۰×۱۵۰ پیکسل).",
        validators=[MaxSizeValidator(300)],
    )
    link = models.CharField(max_length=500, blank=True, null=True, verbose_name="لینک")
    publish_date = models.DateTimeField(default=timezone.now, verbose_name="زمان انتشار")
    expires_date = models.DateTimeField(default=default_expiry, verbose_name="تاریخ انقضا")
    location = models.CharField(max_length=20, choices=AdLocations, default=AdLocations.TOP, verbose_name="مکان")

    class Meta:
        verbose_name = "تبلیغ"
        verbose_name_plural = "تبلیغات"

    def __str__(self):
        return self.title

    @classmethod
    def active_for(cls, location):
        now = timezone.now()
        return (
            cls.objects.filter(
                location=location,
                publish_date__lte=now,
                expires_date__gt=now,
            )
            .order_by("id")
            .first()
        )

    @property
    def status_label(self):
        now = timezone.now()
        if self.publish_date > now:
            return "scheduled"
        if self.expires_date <= now:
            return "expired"
        return "active"
