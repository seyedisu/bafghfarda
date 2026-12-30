from django.contrib.syndication.views import Feed
from django.urls import reverse
from .models import Post

class LatestNewsFeed(Feed):
    title = "بافق‌فردا"
    link = "https://bafghefarda.ir"
    description = "آخرین و مهمترین اخبار شهرستان بافق"

    def items(self):
        return Post.objects.published().order_by("-publish_date")[:30]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        if item.image:
            return f"<img src='https://bafghefarda.ir{item.image.url}'/><br>{item.summary}"
        return item.summary

    def item_link(self, item):
        return item.get_absolute_url()

    def item_pubdate(self, item):
        return item.publish_date

    def item_extra_kwargs(self, item):
        return {
            "image": item.image.url if item.image else "",
            "short_link": reverse("news:short_link", kwargs={"pk": item.id})
        }
