from django.urls import path
from .views import tag_list, tag_detail

app_name = "tag"
urlpatterns = [
    path("", tag_list, name="list"),
    path("<str:slug>/", tag_detail, name="detail")
]