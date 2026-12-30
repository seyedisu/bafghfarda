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
    """Paginated home feed: active polls first, then new and old posts."""

    def __init__(self, polls, combined):
        self.polls = list(polls)
        self.combined = combined

    def __len__(self):
        return len(self.polls) + len(self.combined)

    def __getitem__(self, index):
        poll_count = len(self.polls)
        if isinstance(index, slice):
            start, stop, step = index.indices(len(self))
            items = []
            if start < poll_count:
                items += self.polls[start:min(stop, poll_count)]
            if stop > poll_count:
                combined_start = max(start, poll_count) - poll_count
                combined_stop = stop - poll_count
                items += self.combined[combined_start:combined_stop]
            if step != 1:
                return items[::step]
            return items
        if index < 0:
            index += len(self)
        if index < poll_count:
            return self.polls[index]
        return self.combined[index - poll_count]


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
