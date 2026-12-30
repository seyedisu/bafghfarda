from django.urls import path

from . import views

app_name = "polls"

urlpatterns = [
    path("", views.poll_list, name="list"),
    path("<int:pk>/vote/", views.poll_vote, name="vote"),
    path("<int:pk>/<str:slug>/", views.poll_detail, name="detail"),
    path("<int:pk>/", views.poll_short_link, name="short_link"),
]
