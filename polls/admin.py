from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import models
from django.forms.models import BaseInlineFormSet
from django.utils import timezone
from django.utils.html import format_html

from jalali_date_new.fields import JalaliDateTimeField
from jalali_date_new.utils import datetime2jalali
from jalali_date_new.widgets import AdminJalaliDateTimeWidget

from . import services
from .models import Poll, PollOption, PollStatus, PollVote


def _jalali(value):
    if not value:
        return "—"
    try:
        return datetime2jalali(value).strftime("%Y/%m/%d - %H:%M")
    except Exception:
        return value.strftime("%Y/%m/%d - %H:%M")


class PollOptionInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        if getattr(self.instance, "status", None) != PollStatus.APPROVED:
            return
        kept = 0
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data:
                continue
            if data.get("DELETE"):
                continue
            if (data.get("text") or "").strip():
                kept += 1
        if kept < 2:
            raise ValidationError("نظرسنجی منتشرشده باید حداقل دو گزینه داشته باشد.")


class PollOptionInline(admin.StackedInline):
    model = PollOption
    formset = PollOptionInlineFormSet
    extra = 3
    fields = ("text", "order")
    verbose_name = "گزینه نظرسنجی"
    verbose_name_plural = "گزینه‌های نظرسنجی"


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.DateTimeField: {
            "form_class": JalaliDateTimeField,
            "widget": AdminJalaliDateTimeWidget,
        },
    }
    change_form_template = "admin/polls/poll/change_form.html"
    list_display = (
        "question",
        "status_column",
        "start_at_column",
        "end_at_column",
        "votes_column",
        "views",
        "push_column",
        "delete_status_column",
    )
    list_filter = ("status", "allow_multiple", "start_at", "end_at")
    search_fields = ("question", "summary", "content", "description")
    ordering = ("-start_at", "-id")
    fields = (
        "question",
        "slug",
        "summary",
        "content",
        "description",
        "image",
        "image_preview",
        "image_alt",
        "allow_multiple",
        "max_choices",
        "status",
        "start_at",
        "end_at",
        "send_push",
        "push_sent_at",
        "created_by",
        "views",
        "meta_description",
        "created_at",
    )
    readonly_fields = ("push_sent_at", "created_at", "image_preview")
    inlines = (PollOptionInline,)
    actions = ("approve_polls", "draft_polls", "archive_polls")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("created_by")

    def has_add_permission(self, request):
        return request.user.is_superuser or super().has_add_permission(request)

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    @admin.display(description="تصویر")
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" alt="" class="admin-image-preview">',
                obj.image.url,
            )
        return "تصویری انتخاب نشده!"

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        poll = self.get_object(request, object_id)
        if poll is not None:
            extra_context.update(services.admin_chart_data(poll))
        return super().change_view(request, object_id, form_url, extra_context)

    @admin.display(description="آرشیو", ordering="archived_at")
    def delete_status_column(self, obj):
        if obj.archived_at is None:
            return "_"

        delete_after = obj.archived_at + timezone.timedelta(days=30)
        remaining = delete_after - timezone.now()

        days = max(0, remaining.days)

        from jalali_date_new.utils import datetime2jalali

        return f"{datetime2jalali(obj.archived_at).strftime('%Y/%m/%d %H:%M')} ({days} روز تا حذف کامل)"

    @admin.display(description="وضعیت", ordering="status")
    def status_column(self, obj):
        colors = {
            PollStatus.DRAFT: "#b45309",
            PollStatus.APPROVED: "#15803d",
            PollStatus.ARCHIVED: "#6b7280",
        }
        return format_html(
            '<span style="color:{};font-weight:700">{}</span>',
            colors.get(obj.status, "#374151"),
            obj.get_status_display(),
        )

    @admin.display(description="شروع", ordering="start_at")
    def start_at_column(self, obj):
        return _jalali(obj.start_at)

    @admin.display(description="پایان", ordering="end_at")
    def end_at_column(self, obj):
        return _jalali(obj.end_at)

    @admin.display(description="تعداد رأی")
    def votes_column(self, obj):
        return PollVote.objects.filter(poll=obj).count()

    @admin.display(description="اعلان")
    def push_column(self, obj):
        if obj.push_sent_at:
            return f"ارسال شده ({_jalali(obj.push_sent_at)})"
        if obj.send_push:
            return "در انتظار انتشار"
        return "غیرفعال"

    @admin.action(description="انتشار نظرسنجی‌های انتخاب‌شده")
    def approve_polls(self, request, queryset):
        now = timezone.now()
        updated = 0
        skipped = 0
        for poll in queryset:
            if poll.options.count() < 2:
                skipped += 1
                continue
            old_status = poll.status
            if old_status != PollStatus.APPROVED:
                poll.push_sent_at = None
            should_stamp = old_status != PollStatus.APPROVED or poll.push_sent_at is None
            if not poll.start_at or (should_stamp and poll.start_at <= now):
                poll.start_at = now
            poll.status = PollStatus.APPROVED
            poll.save()
            updated += 1
        if updated:
            self.message_user(request, f"{updated} نظرسنجی منتشر شد.", messages.SUCCESS)
        if skipped:
            self.message_user(
                request,
                f"{skipped} نظرسنجی به دلیل نداشتن حداقل دو گزینه منتشر نشد.",
                messages.WARNING,
            )

    @admin.action(description="برگشت به پیش‌نویس")
    def draft_polls(self, request, queryset):
        updated = queryset.draft()
        self.message_user(request, f"{updated} نظرسنجی پیش‌نویس شد.", messages.SUCCESS)

    @admin.action(description="آرشیو نظرسنجی‌ها")
    def archive_polls(self, request, queryset):
        updated = queryset.archive()
        self.message_user(request, f"{updated} نظرسنجی آرشیو شد.", messages.WARNING)


@admin.register(PollVote)
class PollVoteAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.DateTimeField: {
            "form_class": JalaliDateTimeField,
            "widget": AdminJalaliDateTimeWidget,
        },
    }
    list_display = ("poll", "user", "option", "created_at_column")
    list_filter = ("poll",)
    search_fields = ("user__username", "user__first_name", "user__last_name", "poll__question")
    readonly_fields = ("created_at_jalali",)
    fields = ("poll", "user", "option", "created_at_jalali")

    def get_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ("poll", "user", "option", "created_at")
        return ("poll", "user", "option", "created_at_jalali")

    @admin.display(description="زمان رأی", ordering="created_at")
    def created_at_column(self, obj):
        return _jalali(obj.created_at)

    @admin.display(description="زمان رأی")
    def created_at_jalali(self, obj):
        return _jalali(obj.created_at)
