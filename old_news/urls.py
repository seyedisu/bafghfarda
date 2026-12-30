from django.urls import path
from .views import old_news_detail

app_name = "old-news"
urlpatterns = [
    path("<int:pk>", old_news_detail, name="detail")
]