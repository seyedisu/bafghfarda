import io
import shutil
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from news.models import Post, PostStatus

from .models import Ad, AdLocations

User = get_user_model()
MEDIA_ROOT = "/tmp/bafghfarda-home-test-media"


def make_ad_image(name="ad.jpg"):
    buffer = io.BytesIO()
    Image.new("RGB", (160, 90), color=(200, 100, 50)).save(buffer, format="JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class AdTests(TestCase):
    databases = {"default", "old"}

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def _create_ad(self, title, location, publish_date=None, expires_date=None, link=""):
        now = timezone.now()
        return Ad.objects.create(
            title=title,
            desktop_image=make_ad_image(),
            mobile_image=make_ad_image(),
            location=location,
            link=link,
            publish_date=publish_date or now - timezone.timedelta(hours=1),
            expires_date=expires_date or now + timezone.timedelta(days=2),
        )

    def test_active_ads_show_on_home_article_and_interactive(self):
        user = User.objects.create_user(
            username="09121234567",
            password="StrongPass123",
            first_name="علی",
            last_name="رضایی",
        )
        post = Post.objects.create(
            title="خبر آزمایشی تبلیغات",
            content="<p>متن خبر</p>",
            status=PostStatus.PUBLISHED,
            publish_date=timezone.now(),
        )
        top_ad = self._create_ad("تبلیغ بالای خانه", AdLocations.TOP, link="https://example.com")
        article_ad = self._create_ad("تبلیغ داخل خبر", AdLocations.ARTICLE)
        interactive_ad = self._create_ad("تبلیغ تعاملی", AdLocations.INTERACTIVE)

        with patch("home.views.CombinedPostList", return_value=[]):
            home = self.client.get(reverse("home:home"))
        self.assertContains(home, top_ad.title)
        self.assertContains(home, "https://example.com")

        detail = self.client.get(post.get_absolute_url())
        self.assertContains(detail, article_ad.title)

        interactive = self.client.get(reverse("interactive:list"))
        self.assertContains(interactive, interactive_ad.title)

    def test_expired_or_scheduled_ad_is_hidden(self):
        now = timezone.now()
        expired = self._create_ad(
            "تبلیغ منقضی", AdLocations.TOP, expires_date=now - timezone.timedelta(hours=1)
        )
        scheduled = self._create_ad(
            "تبلیغ زمان‌بندی‌شده", AdLocations.TOP, publish_date=now + timezone.timedelta(days=1)
        )
        with patch("home.views.CombinedPostList", return_value=[]):
            response = self.client.get(reverse("home:home"))
        self.assertNotContains(response, expired.title)
        self.assertNotContains(response, scheduled.title)

    def test_random_active_ad_for_location(self):
        now = timezone.now()
        ad1 = self._create_ad("تبلیغ فعال ۱", AdLocations.TOP)
        ad2 = self._create_ad("تبلیغ فعال ۲", AdLocations.TOP)
        expired = self._create_ad(
            "تبلیغ منقضی", AdLocations.TOP, expires_date=now - timezone.timedelta(hours=1)
        )
        scheduled = self._create_ad(
            "تبلیغ زمان‌بندی‌شده",
            AdLocations.TOP,
            publish_date=now + timezone.timedelta(days=1),
        )
        for ad in (ad1, ad2):
            with patch("home.models.random.choice", side_effect=lambda seq, pk=ad.pk: pk):
                self.assertEqual(Ad.active_for(AdLocations.TOP), ad)
        seen = set()
        for _ in range(40):
            chosen = Ad.active_for(AdLocations.TOP)
            self.assertIsNotNone(chosen)
            self.assertIn(chosen.pk, {ad1.pk, ad2.pk})
            seen.add(chosen.pk)
        self.assertEqual(seen, {ad1.pk, ad2.pk})
        Ad.objects.filter(pk__in=[ad1.pk, ad2.pk]).delete()
        self.assertIsNone(Ad.active_for(AdLocations.TOP))
        self.assertTrue(Ad.objects.filter(pk__in=[expired.pk, scheduled.pk]).exists())

    def test_purge_command_only_deletes_expired_ads(self):
        now = timezone.now()
        expired = self._create_ad(
            "تبلیغ منقضی", AdLocations.TOP, expires_date=now - timezone.timedelta(hours=1)
        )
        expiring_soon = self._create_ad(
            "تبلیغ فعال", AdLocations.TOP, expires_date=now + timezone.timedelta(days=2)
        )
        call_command("purge_expires_ad")
        self.assertFalse(Ad.objects.filter(pk=expired.pk).exists())
        self.assertTrue(Ad.objects.filter(pk=expiring_soon.pk).exists())
