from django.contrib import admin, messages
from django.db import models
from django.utils import timezone
from django.utils.html import format_html

from jalali_date_new.fields import JalaliDateTimeField
from jalali_date_new.utils import datetime2jalali
from jalali_date_new.widgets import AdminJalaliDateTimeWidget

from .models import (
    Comment,
    FollowUpStatus,
    Reaction,
    Report,
    ReportStatus,
    SiteSettings,
)
from .permissions import is_comment_moderator, is_report_moderator


def _jalali(value):
    if not value:
        return "—"
    try:
        return datetime2jalali(value).strftime("%Y/%m/%d - %H:%M")
    except Exception:
        return value.strftime("%Y/%m/%d - %H:%M")


def can_review_reports(user):
    return is_report_moderator(user)


class JalaliDateTimeAdminMixin:
    formfield_overrides = {
        models.DateTimeField: {
            "form_class": JalaliDateTimeField,
            "widget": AdminJalaliDateTimeWidget,
        },
    }


@admin.register(Report)
class ReportAdmin(JalaliDateTimeAdminMixin, admin.ModelAdmin):
    list_display = (
        "title",
        "author_column",
        "anonymous_column",
        "image_preview",
        "status_column",
        "publish_as_post_column",
        "follow_up_column",
        "archive_column",
        "views",
        "created_at_column",
        "approved_at_column",
        "approved_by_column",
    )
    list_display_links = ("title",)
    list_filter = ("status", "follow_up_status", "follow_up_requested", "created_at")
    search_fields = ("title", "body", "author__username", "author__first_name", "author__last_name")
    ordering = ("-created_at",)
    fields = (
        "title",
        "slug",
        "author",
        "image",
        "image_preview",
        "body",
        "status",
        "rejection_reason",
        "follow_up_requested",
        "follow_up_status",
        "follow_up_note",
        "follow_up_by",
        "follow_up_at",
        "views",
        "created_at",
        "approved_at",
        "approved_by",
        "archived_at",
        "is_anonymous",
        "publish_as_post",
        "published_post",
    )
    actions = (
        "approve_reports",
        "reject_reports",
        "archive_reports",
        "restore_reports",
        "clear_follow_up",
    )

    def _allowed(self, request):
        return can_review_reports(request.user)

    def get_fields(self, request, obj=None):
        if request.user.is_superuser:
            return list(super().get_fields(request, obj))
        return [
            "title",
            "author",
            "image",
            "image_preview",
            "body",
            "status",
            "rejection_reason",
            "follow_up_requested",
            "follow_up_status",
            "follow_up_note",
            "follow_up_by",
            "follow_up_at",
            "views_display",
            "created_at_jalali",
            "approved_at_jalali",
            "approved_by",
            "is_anonymous",
            "publish_as_post",
            "published_post",
        ]

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ("image_preview", "published_post")
        return (
            "author",
            "image_preview",
            "approved_by",
            "follow_up_requested",
            "views_display",
            "created_at_jalali",
            "approved_at_jalali",
            "is_anonymous",
            "published_post",
        )

    def has_module_permission(self, request):
        return self._allowed(request)

    def has_view_permission(self, request, obj=None):
        return self._allowed(request)

    def has_change_permission(self, request, obj=None):
        return self._allowed(request)

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not self._allowed(request):
            actions = {}
        return actions

    def save_model(self, request, obj, form, change):
        if request.user.is_superuser:
            if obj.status == ReportStatus.APPROVED:
                if not obj.approved_at:
                    obj.approved_at = timezone.now()
                if not obj.approved_by_id:
                    obj.approved_by = request.user
            super().save_model(request, obj, form, change)
            from .services import sync_report_post

            sync_report_post(obj)
            return

        if obj.status == ReportStatus.APPROVED:
            if not obj.approved_at:
                obj.approved_at = timezone.now()
            obj.approved_by = request.user
        else:
            obj.approved_at = None
            obj.approved_by = None
        super().save_model(request, obj, form, change)
        from .services import sync_report_post

        sync_report_post(obj)

    @admin.display(description="فرستنده", ordering="author__username")
    def author_column(self, obj):
        return obj.real_author_name

    @admin.display(description="ناشناس", boolean=True)
    def anonymous_column(self, obj):
        return obj.is_anonymous

    @admin.display(description="انتشار به‌عنوان خبر")
    def publish_as_post_column(self, obj):
        if obj.published_post_id:
            return format_html(
                '<a href="{}" target="_blank">مشاهده خبر ↗</a>',
                obj.published_post.get_absolute_url(),
            )
        if obj.publish_as_post:
            return "در انتظار تایید"
        return "—"

    @admin.display(description="تصویر")
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" alt="" style="max-width:180px;max-height:110px;border-radius:8px;">',
                obj.image.url,
            )
        return "—"

    @admin.display(description="وضعیت", ordering="status")
    def status_column(self, obj):
        colors = {
            ReportStatus.PENDING: "#b45309",
            ReportStatus.APPROVED: "#15803d",
            ReportStatus.REJECTED: "#b91c1c",
        }
        return format_html(
            '<span style="color:{};font-weight:700">{}</span>',
            colors.get(obj.status, "#374151"),
            obj.get_status_display(),
        )

    @admin.display(description="زمان ارسال", ordering="created_at")
    def created_at_column(self, obj):
        return _jalali(obj.created_at)

    @admin.display(description="زمان تایید", ordering="approved_at")
    def approved_at_column(self, obj):
        return _jalali(obj.approved_at)

    @admin.display(description="بازدید")
    def views_display(self, obj):
        return obj.views

    @admin.display(description="زمان ارسال")
    def created_at_jalali(self, obj):
        return _jalali(obj.created_at)

    @admin.display(description="زمان تایید")
    def approved_at_jalali(self, obj):
        return _jalali(obj.approved_at)

    @admin.display(description="وضعیت پیگیری", ordering="follow_up_status")
    def follow_up_column(self, obj):
        if not obj.follow_up_requested:
            return "—"
        colors = {
            FollowUpStatus.NEEDED: "#b45309",
            FollowUpStatus.IN_PROGRESS: "#1d4ed8",
            FollowUpStatus.DONE: "#15803d",
        }
        return format_html(
            '<span style="color:{};font-weight:700">{}</span>',
            colors.get(obj.follow_up_status, "#374151"),
            obj.get_follow_up_status_display(),
        )

    @admin.display(description="آرشیو", ordering="archived_at")
    def archive_column(self, obj):
        if obj.archived_at is None:
            return "_"
        delete_after = obj.archived_at + timezone.timedelta(days=30)
        days = max(0, (delete_after - timezone.now()).days)
        return f"{_jalali(obj.archived_at)} ({days} روز تا حذف کامل)"

    @admin.display(description="بررسی‌کننده")
    def approved_by_column(self, obj):
        if not obj.approved_by:
            return "—"
        return obj.approved_by.get_full_name() or obj.approved_by.get_username()

    @admin.action(description="تایید گزارش‌های انتخاب‌شده")
    def approve_reports(self, request, queryset):
        from .services import sync_report_post

        updated = 0
        for report in queryset:
            if report.status != ReportStatus.APPROVED:
                report.status = ReportStatus.APPROVED
                report.approved_at = timezone.now()
                report.approved_by = request.user
                report.archived_at = None
                report.save()
                updated += 1
            sync_report_post(report)
        self.message_user(request, f"{updated} گزارش تایید شد.", messages.SUCCESS)

    @admin.action(description="رد گزارش‌های انتخاب‌شده")
    def reject_reports(self, request, queryset):
        from .services import sync_report_post

        updated = 0
        for report in queryset.exclude(status=ReportStatus.REJECTED):
            report.status = ReportStatus.REJECTED
            report.approved_at = None
            report.approved_by = request.user
            report.save()
            sync_report_post(report)
            updated += 1
        self.message_user(request, f"{updated} گزارش رد شد.", messages.WARNING)

    @admin.action(description="آرشیو گزارش‌های انتخاب‌شده")
    def archive_reports(self, request, queryset):
        updated = queryset.archive()
        self.message_user(request, f"{updated} گزارش آرشیو شد.", messages.WARNING)

    @admin.action(description="بازگرداندن گزارش‌های آرشیوی")
    def restore_reports(self, request, queryset):
        updated = queryset.archived().restore()
        self.message_user(request, f"{updated} گزارش بازگردانده شد.", messages.SUCCESS)

    @admin.action(description="حذف قابلیت پیگیری از گزارش‌های انتخاب‌شده")
    def clear_follow_up(self, request, queryset):
        updated = queryset.update(
            follow_up_requested=False,
            follow_up_status=FollowUpStatus.NONE,
            follow_up_note="",
            follow_up_by=None,
            follow_up_at=None,
        )
        self.message_user(request, f"پیگیری {updated} گزارش برداشته شد.", messages.SUCCESS)


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ("follow_up_enabled",)

    def has_add_permission(self, request):
        return request.user.is_superuser and not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(Comment)
class CommentAdmin(JalaliDateTimeAdminMixin, admin.ModelAdmin):
    list_display = (
        "author_column",
        "body_short",
        "target_info",
        "is_active",
        "archive_column",
        "created_at_column",
    )
    list_filter = ("is_active", "archived_at", "created_at")
    search_fields = ("body", "user__username", "user__first_name", "user__last_name")
    ordering = ("-created_at",)
    actions = (
        "approve_comments",
        "reject_comments",
        "archive_comments",
        "restore_comments",
    )

    def _allowed(self, request):
        return is_comment_moderator(request.user)

    def get_fields(self, request, obj=None):
        if request.user.is_superuser:
            return (
                "user",
                "content_type",
                "object_id",
                "target_info",
                "body",
                "is_active",
                "archived_at",
                "created_at",
            )
        return ("user", "target_info", "body", "is_active", "archived_at", "created_at_jalali")

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ("target_info",)
        return ("user", "target_info", "body", "created_at_jalali")

    def has_module_permission(self, request):
        return self._allowed(request)

    def has_view_permission(self, request, obj=None):
        return self._allowed(request)

    def has_change_permission(self, request, obj=None):
        return self._allowed(request)

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return self._allowed(request)

    @admin.action(description="تایید نظرات انتخاب‌شده")
    def approve_comments(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} نظر تایید شد.", messages.SUCCESS)

    @admin.action(description="رد نظرات انتخاب‌شده")
    def reject_comments(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} نظر رد شد.", messages.WARNING)

    @admin.action(description="آرشیو نظرات انتخاب‌شده")
    def archive_comments(self, request, queryset):
        updated = queryset.archive()
        self.message_user(request, f"{updated} نظر آرشیو شد.", messages.WARNING)

    @admin.action(description="بازگرداندن نظرات آرشیوی")
    def restore_comments(self, request, queryset):
        updated = queryset.archived().restore()
        self.message_user(request, f"{updated} نظر بازگردانده شد.", messages.SUCCESS)

    @admin.display(description="آرشیو", ordering="archived_at")
    def archive_column(self, obj):
        if obj.archived_at is None:
            return "_"
        delete_after = obj.archived_at + timezone.timedelta(days=30)
        days = max(0, (delete_after - timezone.now()).days)
        return f"{_jalali(obj.archived_at)} ({days} روز تا حذف کامل)"

    @admin.display(description="نویسنده")
    def author_column(self, obj):
        return obj.author_name

    @admin.display(description="متن نظر")
    def body_short(self, obj):
        return obj.body[:80]

    @admin.display(description="روی")
    def target_info(self, obj):
        target = obj.target
        if target is None:
            return "—"
        return f"{target._meta.verbose_name}: {target}"

    @admin.display(description="زمان ثبت", ordering="created_at")
    def created_at_column(self, obj):
        return _jalali(obj.created_at)

    @admin.display(description="زمان ثبت")
    def created_at_jalali(self, obj):
        return _jalali(obj.created_at)


@admin.register(Reaction)
class ReactionAdmin(JalaliDateTimeAdminMixin, admin.ModelAdmin):
    list_display = ("user", "value", "target_info", "created_at_column")
    list_filter = ("value", "created_at")
    search_fields = ("user__username",)
    ordering = ("-created_at",)
    fields = ("user", "content_type", "object_id", "target_info", "value", "created_at")

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ("target_info",)
        return ("user", "content_type", "object_id", "target_info", "value", "created_at_jalali")

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    @admin.display(description="روی")
    def target_info(self, obj):
        target = obj.target
        if target is None:
            return "—"
        return f"{target._meta.verbose_name}: {target}"

    @admin.display(description="زمان ثبت", ordering="created_at")
    def created_at_column(self, obj):
        return _jalali(obj.created_at)

    @admin.display(description="زمان ثبت")
    def created_at_jalali(self, obj):
        return _jalali(obj.created_at)
