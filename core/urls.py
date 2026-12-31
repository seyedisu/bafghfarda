"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include
from django.contrib.sitemaps.views import sitemap
from .sitemaps import sitemaps
from .views import llms_txt


urlpatterns = [
    path('admin/', admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
    path("llms.txt", llms_txt, name="llms_txt"),
    path('ckeditor5/',include('django_ckeditor_5.urls')),
    path("search/", include("search.urls")),
    path("", include("home.urls")),
    path("categories/", include("news.category-urls")),
    path("tags/", include("news.tag-urls")),
    path("archive/", include("archive.urls")),
    path("news/", include("news.urls")),
    path("news/old/", include("old_news.urls")),
    path("notifications/", include("notifications.urls")),
    path("account/", include("accounts.urls")),
    path("interactive/", include("interactive.urls")),
    path("polls/", include("polls.urls")),
]

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT )