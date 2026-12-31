from django.shortcuts import render, get_object_or_404, redirect
from django.http.response import HttpResponse
from django.core.paginator import Paginator
from django.db.models import F

from . import models

# Create your views here.

PAGE_SIZE = 24

def category_detail(request, slug):
    category = get_object_or_404(models.Category, slug=slug)
    posts = category.posts.published().order_by("-publish_date")
    paginator = Paginator(posts, PAGE_SIZE)

    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)
    from interactive.services import attach_post_interaction_counts
    attach_post_interaction_counts(page_obj.object_list)
    return render(request, "category.html", {
        "category": category,
        "page_obj": page_obj,
    })

def category_list(request):
    categories = models.Category.objects.all().order_by("-id")
    paginator = Paginator(categories, 100)

    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)
    return render(request, "categories.html", {
        "page_obj": page_obj
    })



def tag_detail(request, slug):
    tag = get_object_or_404(models.Tag, slug=slug)
    posts = tag.posts.published().order_by("-publish_date")
    paginator = Paginator(posts, PAGE_SIZE)

    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)
    from interactive.services import attach_post_interaction_counts
    attach_post_interaction_counts(page_obj.object_list)
    return render(request, "tag.html", {
        "tag": tag,
        "page_obj": page_obj,
    })

def tag_list(request):
    tags = models.Tag.objects.all().order_by("-id")
    paginator = Paginator(tags, 100)

    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)
    return render(request, "tags.html", {
        "page_obj": page_obj
    })

def post_detail(request, pk, slug):
    post = get_object_or_404(
        models.Post.objects.published().prefetch_related("gallery_images"),
        pk=pk,
        slug=slug,
    )

    viewed_posts = request.session.get("viewed_posts", [])
    if post.pk not in viewed_posts:
        models.Post.objects.filter(pk=post.pk).update(views=F("views") + 1)
        viewed_posts.append(post.pk)

    request.session["viewed_posts"] = viewed_posts

    from interactive.services import build_interactions_context
    from home.models import Ad, AdLocations

    return render(request, "news_detail.html", {
        "post": post,
        "article_ad": Ad.active_for(AdLocations.ARTICLE),
        "interactions": build_interactions_context("post", post.pk, request),
    })

def short_link(request, pk):
    post = get_object_or_404(models.Post.objects.published(), pk=pk)
    return redirect(post.get_absolute_url())

def redirect_to_home(request):
    return redirect("home:home")