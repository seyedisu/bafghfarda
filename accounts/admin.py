from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm
from django.core.exceptions import ValidationError

from .models import PhoneOTP, UserBan
from .views import validate_signup_password

User = get_user_model()


class AccountPasswordChangeForm(AdminPasswordChangeForm):
    """Admin password change form with the same simple password rule as the site."""

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("رمز عبور و تکرار آن یکسان نیستند.", code="password_mismatch")
        if password2:
            error = validate_signup_password(password2)
            if error:
                raise ValidationError(error)
        return password2


try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass


@admin.register(User)
class AccountUserAdmin(BaseUserAdmin):
    change_password_form = AccountPasswordChangeForm


@admin.register(UserBan)
class UserBanAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "is_banned",
        "banned_at",
        "archive_comments",
        "archive_reports",
        "comments_archived",
        "reports_archived",
    )
    list_filter = ("is_banned", "archive_comments", "archive_reports")
    search_fields = ("user__username", "user__first_name", "user__last_name")
    fields = (
        "user",
        "is_banned",
        "reason",
        "archive_comments",
        "archive_reports",
        "banned_at",
        "comments_archived",
        "reports_archived",
    )
    readonly_fields = ("comments_archived", "reports_archived")

    def has_add_permission(self, request):
        return request.user.is_superuser or super().has_add_permission(request)


@admin.register(PhoneOTP)
class PhoneOTPAdmin(admin.ModelAdmin):
    list_display = ("phone", "code", "created_at", "expires_at", "used", "attempts")
    list_filter = ("used",)
    search_fields = ("phone",)
    fields = ("phone", "code", "created_at", "expires_at", "used", "attempts")

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ()
        return ("phone", "code", "created_at", "expires_at", "used", "attempts")

    def has_add_permission(self, request):
        return request.user.is_superuser or super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser or super().has_change_permission(request, obj)

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or super().has_view_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser or super().has_delete_permission(request, obj)
