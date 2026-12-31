from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from news.sitemaps import PostSitemap, TagSitemap, CategorySitemap
from home.sitemaps import HomeSitemap
from old_news.sitemaps import OldPostSitemap
from polls.models import Poll, PollStatus
from interactive.models import Report, ReportStatus


class PollSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Poll.objects.filter(status=PollStatus.APPROVED).order_by("-start_at")

    def lastmod(self, obj):
        return obj.start_at


class ReportSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return Report.objects.filter(status=ReportStatus.APPROVED).order_by("-approved_at")

    def lastmod(self, obj):
        return obj.approved_at or obj.created_at


class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return ["archive:list", "interactive:list", "polls:list", "category:list", "tag:list"]

    def location(self, item):
        return reverse(item)


sitemaps = {
    "home": HomeSitemap,
    "posts": PostSitemap,
    "old_posts": OldPostSitemap,
    "category": CategorySitemap,
    "tag": TagSitemap,
    "polls": PollSitemap,
    "reports": ReportSitemap,
    "static": StaticSitemap,
}
