from django.contrib import admin, messages
from django.db import models
from django.utils import timezone
from django.utils.html import format_html

from jalali_date_new.fields import JalaliDateTimeField
from jalali_date_new.widgets import AdminJalaliDateTimeWidget

from .models import (
    Device,
    Notification,
    ScheduledNotification,
    ScheduledNotificationStatus,
)


def datetime2jalali_str(value):
    if not value:
        return "—"
    try:
        from jalali_date_new.utils import datetime2jalali

        j = datetime2jalali(value)
        return j.strftime("%Y/%m/%d - %H:%M")
    except Exception:
        return value.strftime("%Y/%m/%d - %H:%M")


@admin.register(ScheduledNotification)
class ScheduledNotificationAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.DateTimeField: {
            "form_class": JalaliDateTimeField,
            "widget": AdminJalaliDateTimeWidget,
        },
    }

    list_display = (
        "title",
        "scheduled_at_column",
        "status_column",
        "sent_at_column",
        "result_column",
    )
    list_filter = ("status",)
    search_fields = ("title", "body")
    ordering = ("-scheduled_at",)
    fields = (
        "title",
        "body",
        "url",
        "scheduled_at",
        "status",
        "sent_at",
        "result",
        "created_at",
    )
    actions = ("send_now", "cancel_pending")

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ()
        return ("status", "sent_at", "result", "created_at")

    @admin.display(description="زمان ارسال", ordering="scheduled_at")
    def scheduled_at_column(self, obj):
        return datetime2jalali_str(obj.scheduled_at)

    @admin.display(description="وضعیت", ordering="status")
    def status_column(self, obj):
        colors = {
            ScheduledNotificationStatus.PENDING: "#b45309",
            ScheduledNotificationStatus.SENDING: "#1d4ed8",
            ScheduledNotificationStatus.SENT: "#15803d",
            ScheduledNotificationStatus.FAILED: "#b91c1c",
            ScheduledNotificationStatus.CANCELED: "#6b7280",
        }
        color = colors.get(obj.status, "#374151")
        return format_html(
            '<span style="color:{};font-weight:700">{}</span>',
            color,
            obj.get_status_display(),
        )

    @admin.display(description="زمان ارسال واقعی", ordering="sent_at")
    def sent_at_column(self, obj):
        return datetime2jalali_str(obj.sent_at) if obj.sent_at else "—"

    @admin.display(description="نتیجه")
    def result_column(self, obj):
        return obj.result or "—"

    @admin.action(description="ارسال فوری (همین حالا ارسال شود)")
    def send_now(self, request, queryset):
        updated = queryset.filter(status=ScheduledNotificationStatus.PENDING).update(
            scheduled_at=timezone.now()
        )
        self.message_user(
            request,
            f"{updated} اعلان برای ارسال فوری آماده شد.",
            messages.SUCCESS,
        )

    @admin.action(description="لغو اعلان‌های انتخاب‌شده")
    def cancel_pending(self, request, queryset):
        updated = queryset.filter(status=ScheduledNotificationStatus.PENDING).update(
            status=ScheduledNotificationStatus.CANCELED
        )
        self.message_user(request, f"{updated} اعلان لغو شد.", messages.SUCCESS)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.DateTimeField: {
            "form_class": JalaliDateTimeField,
            "widget": AdminJalaliDateTimeWidget,
        },
    }

    list_display = ("id", "title", "url", "created_at_column", "body_short")
    search_fields = ("title", "body")
    ordering = ("-id",)
    fields = ("title", "body", "url", "created_at")

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ()
        return ("title", "body", "url", "created_at")

    def has_add_permission(self, request):
        return request.user.is_superuser or super().has_add_permission(request)

    @admin.display(description="زمان ساخت", ordering="created_at")
    def created_at_column(self, obj):
        return datetime2jalali_str(obj.created_at)

    @admin.display(description="متن")
    def body_short(self, obj):
        return (obj.body or "—")[:80]


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.DateTimeField: {
            "form_class": JalaliDateTimeField,
            "widget": AdminJalaliDateTimeWidget,
        },
    }

    list_display = ("short_device", "platform", "is_active", "last_seen_column", "created_at_column")
    list_filter = ("platform", "is_active")
    search_fields = ("device_id",)
    fields = ("device_id", "platform", "is_active", "last_seen", "created_at")
    actions = ("activate", "deactivate")

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ()
        return ("device_id", "platform", "last_seen", "created_at")

    @admin.display(description="شناسه دستگاه")
    def short_device(self, obj):
        return obj.device_id[:24] + "..."

    @admin.display(description="آخرین اتصال", ordering="last_seen")
    def last_seen_column(self, obj):
        return datetime2jalali_str(obj.last_seen) if obj.last_seen else "—"

    @admin.display(description="زمان ثبت", ordering="created_at")
    def created_at_column(self, obj):
        return datetime2jalali_str(obj.created_at)

    @admin.action(description="فعال‌سازی")
    def activate(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="غیرفعال‌سازی")
    def deactivate(self, request, queryset):
        queryset.update(is_active=False)
