from django.contrib.sitemaps import Sitemap
from django.urls import reverse

class HomeSitemap(Sitemap):

    changefreq = "never"
    priority = 1

    def items(self):
        return ["home:home", "home:about"]

    def location(self, item):
        return reverse(item)