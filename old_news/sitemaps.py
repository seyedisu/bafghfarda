from django.contrib.sitemaps import Sitemap
from .models import OldPost

class OldPostSitemap(Sitemap):
    changefreq = "never"
    priority = 0.7

    def items(self):
        return OldPost.objects.all()