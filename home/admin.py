from django.contrib import admin
from django.utils.html import format_html
from django.db import models
from django.utils import timezone

from jalali_date_new.fields import JalaliDateTimeField
from jalali_date_new.widgets import AdminJalaliDateTimeWidget
from jalali_date_new.utils import datetime2jalali

from .models import SpecialPost, FeaturedPost, Ad

# Register your models here.

admin.site.site_header = "مدیریت بافق‌فردا"
admin.site.site_title = "بافق‌فردا"
admin.site.index_title = "داشبورد"


@admin.register(SpecialPost)
class SpecialPostAdmin(admin.ModelAdmin):

    list_display = [
        "post",
        "created_at",
    ]

    list_display_links = [
        "post",
    ]

    ordering = [
        "-created_at",
    ]

    autocomplete_fields = [
        "post",
    ]


@admin.register(FeaturedPost)
class FeaturedPostAdmin(admin.ModelAdmin):

    list_display = [
        "post",
        "created_at",
    ]

    list_display_links = [
        "post",
    ]

    ordering = [
        "-created_at",
    ]

    autocomplete_fields = [
        "post",
    ]

@admin.register(Ad)
class AdAdmin(admin.ModelAdmin):

    # Form
    formfield_overrides = {
        models.DateTimeField: {
            "form_class": JalaliDateTimeField,
            "widget": AdminJalaliDateTimeWidget,
        },
    }

    list_display = (
        "title",
        "desktop_image_preview",
        "mobile_image_preview",
        "location",
        "status_column",
        "link_column",
        "publish_date_column",
        "expires_date_column",
    )

    list_filter = (
        "location",
        "publish_date",
        "expires_date",
    )

    search_fields = ("title", "link")

    ordering = ("-publish_date",)

    readonly_fields = ("desktop_image_preview", "mobile_image_preview")

    fields = ("title", "desktop_image", "desktop_image_preview", "mobile_image", "mobile_image_preview", "link", "publish_date", "expires_date", "location",)

    def desktop_image_preview(self, obj):
        if obj.desktop_image:
            return format_html(
                '<img src="{}" alt="" class="admin-image-thumb" />',
                obj.desktop_image.url
            )
        return "-"
    desktop_image_preview.short_description = "پیش‌نمایش بنر دسکتاپ"

    def mobile_image_preview(self, obj):
            if obj.mobile_image:
                return format_html(
                    '<img src="{}" alt="" class="admin-image-thumb" />',
                    obj.mobile_image.url
                )
            return "-"
    mobile_image_preview.short_description = "پیش‌نمایش بنر موبایل"

    def is_active(self, obj):
        now = timezone.now()
        return obj.publish_date <= now <= obj.expires_date
    is_active.boolean = True
    is_active.short_description = "فعال"

    @admin.display(description="وضعیت", ordering="publish_date")
    def status_column(self, obj):
        status = obj.status_label
        if status == "active":
            return format_html('<span style="color:#15803d;font-weight:700">فعال</span>')
        if status == "scheduled":
            return format_html('<span style="color:#b45309;font-weight:700">زمان‌بندی‌شده</span>')
        return format_html('<span style="color:#b91c1c;font-weight:700">منقضی</span>')

    @admin.display(description="لینک")
    def link_column(self, obj):
        if not obj.link:
            return "—"
        label = obj.link if len(obj.link) <= 40 else obj.link[:40] + "…"
        return format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>',
            obj.link,
            label,
        )

    @admin.display(description="زمان انتشار", ordering="publish_date")
    def publish_date_column(self, obj):
        if not obj.publish_date:
            return "—"
        return datetime2jalali(obj.publish_date).strftime("%Y/%m/%d %H:%M")

    @admin.display(description="تاریخ انقضا", ordering="expires_date")
    def expires_date_column(self, obj):
        if not obj.expires_date:
            return "—"
        return datetime2jalali(obj.expires_date).strftime("%Y/%m/%d %H:%M")
