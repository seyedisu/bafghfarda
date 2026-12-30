from django.urls import path
from .views import category_list, category_detail

app_name = "category"
urlpatterns = [
    path("", category_list, name="list"),
    path("<str:slug>/", category_detail, name="detail")
]