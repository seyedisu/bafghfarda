from django.urls import path
from django.views.static import serve
from django.conf import settings

from .views import offline_page, home_page, about_page

app_name = "home"
urlpatterns = [
    # path("sw.js", serve, {"document_root": settings.BASE_DIR / "static", "path": "js/sw.js"}), # توی پروداکشن باید اینو با nginx سرو کنی
    path("", home_page, name="home"),
    path("offline-page", offline_page, name="offline-page"),
    path("about", about_page, name="about"),
]
