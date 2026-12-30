from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse

from .models import is_user_banned


class BanMiddleware:
    """Log out banned users and show the ban message."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and is_user_banned(user):
            logout(request)
            return redirect(reverse("accounts:banned"))
        return self.get_response(request)


class ForceProfileMiddleware:
    """Force logged-in users to enter first and last name before using the site."""

    EXEMPT_PREFIXES = ("/admin", "/static", "/media", "/account/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if (
            user is not None
            and user.is_authenticated
            and not user.is_staff
            and not (user.first_name.strip() and user.last_name.strip())
            and not request.path.startswith(self.EXEMPT_PREFIXES)
        ):
            return redirect(reverse("accounts:complete_profile"))
        return self.get_response(request)
