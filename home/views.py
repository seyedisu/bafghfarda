import heapq

from django.shortcuts import render
from django.core.paginator import Paginator
from django.db.models import Count
from django.utils import timezone

from news.models import Post, Tag
from old_news.models import OldPost
from .models import SpecialPost, FeaturedPost, Ad, AdLocations

# Create your views here.

"""
this is used in template:
featured_post -> id, image_url, title
popular_posts -> a list of most viewd post



"""

PAGE_SIZE = 24

class CombinedPostList:
    def __init__(self):
        self.new_qs = Post.objects.published().order_by("-publish_date")
        self.old_qs = OldPost.objects.all().order_by("-post_date")

        self._total_new = None
        self._total_old = None

    @property
    def total_new(self):
        if self._total_new is None:
            self._total_new = self.new_qs.count()
        return self._total_new

    @property
    def total_old(self):
        if self._total_old is None:
            self._total_old = self.old_qs.count()
        return self._total_old

    def __len__(self):
        return self.total_new + self.total_old

    def __getitem__(self, index):
        start, stop, _ = index.indices(len(self))
        items = []

        if start < self.total_new:
            new_slice = self.new_qs[start:min(stop, self.total_new)]
            items += [p for p in new_slice]
        if stop > self.total_new:
            old_start = max(start, self.total_new) - self.total_new
            old_stop = stop - self.total_new
            old_slice = self.old_qs[old_start:old_stop]
            items += [p for p in old_slice]
        return items

class HomeFeed:
    """Paginated home feed: active polls and posts merged by date (newest first)."""

    def __init__(self, polls, combined):
        self.polls = list(polls)
        self.combined = combined
        self._total = len(self.polls) + len(combined)
        self._cache = []
        self._iter = None

    def __len__(self):
        return self._total

    def _date_key(self, item):
        value = getattr(item, "start_at", None)
        if value is None:
            value = getattr(item, "publish_date", None)
        if value is None:
            value = getattr(item, "post_date", None)
        if value is None:
            value = timezone.now()
        if timezone.is_naive(value):
            value = timezone.make_aware(value)
        return value

    def _post_streams(self):
        combined = self.combined
        if hasattr(combined, "new_qs") and hasattr(combined, "old_qs"):
            return [iter(combined.new_qs), iter(combined.old_qs)]
        return [iter(combined)]

    def _merged(self):
        streams = [iter(self.polls), *self._post_streams()]
        return heapq.merge(*streams, key=self._date_key, reverse=True)

    def _ensure(self, count):
        if self._iter is None:
            self._iter = self._merged()
        while len(self._cache) < count:
            try:
                self._cache.append(next(self._iter))
            except StopIteration:
                break

    def __getitem__(self, index):
        if isinstance(index, slice):
            start, stop, step = index.indices(len(self))
            self._ensure(stop)
            items = self._cache[start:stop]
            if step != 1:
                return items[::step]
            return items
        if index < 0:
            index += len(self)
        self._ensure(index + 1)
        return self._cache[index]


def home_page(request):
    from polls.models import Poll
    from polls.services import attach_poll_results

    active_polls = list(attach_poll_results(
        Poll.objects.visible().filter(options__isnull=False).distinct().order_by("-start_at"), request.user
    ))
    if active_polls:
        from interactive.services import comment_counts_for, reaction_counts_for

        poll_comments = comment_counts_for("poll", active_polls)
        poll_reactions = reaction_counts_for("poll", active_polls)
        for poll in active_polls:
            poll.comments_count = poll_comments.get(poll.pk, 0)
            counts = poll_reactions.get(poll.pk, {"likes": 0, "dislikes": 0})
            poll.likes = counts["likes"]
            poll.dislikes = counts["dislikes"]

    combined = HomeFeed(active_polls, CombinedPostList())
    paginator = Paginator(combined, PAGE_SIZE)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    from interactive.services import attach_post_interaction_counts

    attach_post_interaction_counts(page_obj.object_list)
    featured_posts = list(FeaturedPost.objects.all().order_by("-id")[:6])
    attach_post_interaction_counts([item.post for item in featured_posts])

    top_ad = Ad.active_for(AdLocations.TOP)
    down_ad = Ad.active_for(AdLocations.DOWN)

    return render(request, "home.html", {
        "page_obj": page_obj,  
        "special_posts": SpecialPost.objects.all().order_by("-id")[:10],
        "more_view_posts": Post.objects.published().order_by("-views", "-publish_date").filter(publish_date__gte=timezone.now()-timezone.timedelta(days=8))[:7],
        "featured_post": featured_posts,
        "tags": Tag.objects.annotate(post_count=Count("posts")).order_by("-post_count")[:100],
        "top_ad": top_ad,
        "down_ad": down_ad
    })

def offline_page(request):
    return render(request, "offline.html", {
        
    })

def about_page(request):
    return render(request, "about.html", {
        
    })
