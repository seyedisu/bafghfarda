from django.urls import path
from .views import post_detail, short_link, redirect_to_home
from .feeds import LatestNewsFeed

app_name = "news"
urlpatterns = [
    path("", redirect_to_home, name="news"),
    path("<int:pk>/<str:slug>", post_detail, name="detail"),
    path("<int:pk>/", short_link, name="short_link"),
    path("feed", LatestNewsFeed(), name="RSS")
]
