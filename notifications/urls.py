from django.urls import path

from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.notifications_page, name="list"),
    path("device/", views.register_device, name="register_device"),
    path("pending/", views.pending_notifications, name="pending_notifications"),
]
