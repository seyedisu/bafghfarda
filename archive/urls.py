from django.urls import path
from .views import archive_list, archive_detail

app_name = "archive"
urlpatterns = [
    path("", archive_list, name="list"),
    path("<int:year>/<int:month>", archive_detail, name="detail")
]