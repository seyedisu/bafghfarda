import re
from functools import cached_property
from django.db import models
from django.utils.safestring import mark_safe
from django.urls import reverse

# Create your models here.

class OldNewsManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().using("old")

class OldPostmeta(models.Model):
    meta_id = models.AutoField(primary_key=True)
    post_id = models.IntegerField()
    meta_key = models.CharField(max_length=255, blank=True, null=True)
    meta_value = models.TextField(blank=True, null=True)  # This field type is a guess.

    objects = OldNewsManager()

    class Meta:
        managed = False
        db_table = 'bfq_postmeta'
        verbose_name = "تنظیمات پست قدیمی"
        verbose_name_plural = "تنظیمات پست های قدیمی"

    def __str__(self):
            return self.meta_value


class OldPost(models.Model):
    id = models.AutoField(db_column='ID', primary_key=True)  # Field name made lowercase.
    post_author = models.IntegerField()
    post_date = models.DateTimeField()
    post_date_gmt = models.DateTimeField()
    post_content = models.TextField()  # This field type is a guess.
    post_title = models.TextField()
    post_excerpt = models.TextField()
    post_status = models.CharField(max_length=20)
    comment_status = models.CharField(max_length=20)
    ping_status = models.CharField(max_length=20)
    post_password = models.CharField(max_length=255)
    post_name = models.CharField(max_length=200)
    to_ping = models.TextField()
    pinged = models.TextField()
    post_modified = models.DateTimeField()
    post_modified_gmt = models.DateTimeField()
    post_content_filtered = models.TextField()  # This field type is a guess.
    post_parent = models.IntegerField()
    guid = models.CharField(max_length=255)
    menu_order = models.IntegerField()
    post_type = models.CharField(max_length=20)
    post_mime_type = models.CharField(max_length=100)
    comment_count = models.IntegerField()

    objects = OldNewsManager()

    class Meta:
        managed = False
        db_table = 'bfq_posts'
        verbose_name = "پست قدیمی"
        verbose_name_plural = "پست های قدیمی"

    def __str__(self):
        return self.post_title

    @cached_property
    def rendered_content(self):
        if not self.post_content:
            return mark_safe('')

        cleaned = self.post_content

        cleaned = re.sub(r'<!--\s*/?wp:.*?-->', '', cleaned)

        # ۲. حذف whitespace ساختاری بین تگ‌ها (فاصله/newline بین > و <)
        #    این کار فاصله‌های بین بلاک‌ها رو پاک می‌کنه بدون اینکه به <br> تبدیل بشن
        cleaned = re.sub(r'>\s+<', '><', cleaned)

        # ۳. حذف فاصله خالی ابتدا/انتهای کل رشته
        cleaned = cleaned.strip()

        # ۴. حالا هر \n که باقی مونده، واقعاً داخل متنه (نه بین تگ‌ها) → تبدیل به <br>
        cleaned = cleaned.replace('\\n', '<br>')  # literal backslash-n
        cleaned = cleaned.replace('\n', '<br>')   # newline واقعی داخل متن

        # ۵. مدیریت کاراکترهای نامرئی مزاحم
        cleaned = cleaned.replace('\ufeff', '')
        cleaned = cleaned.replace('\u200b', '')
        cleaned = cleaned.replace('\xa0', ' ')
        # \u200c (نیم‌فاصله) دست‌نخورده می‌مونه، همونطور که توی خروجی خودت هم درست حفظ شده

        return mark_safe(cleaned)

    def get_absolute_url(self):
        return reverse("old-news:detail", kwargs={"pk": self.id})

    @property
    def story_card(self):
        return "partials/_old_story_card.html"

    