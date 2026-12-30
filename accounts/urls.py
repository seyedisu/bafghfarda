from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.auth_view, name="auth"),
    path("verify/", views.verify_view, name="verify"),
    path("register/", views.register_view, name="register"),
    path("complete-profile/", views.complete_profile_view, name="complete_profile"),
    path("profile/", views.profile_view, name="profile"),
    path("logout/", views.logout_view, name="logout"),
    path("logged-out/", views.logged_out_view, name="logged_out"),
    path("banned/", views.banned_view, name="banned"),
]
