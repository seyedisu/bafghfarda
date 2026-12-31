from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from django import forms
from django.db import models

from jalali_date_new.fields import JalaliDateTimeField
from jalali_date_new.widgets import AdminJalaliDateTimeWidget
from jalali_date_new.utils import datetime2jalali

from .models import Post, Category, Tag, PostStatus, PostImage


class PostImageInline(admin.TabularInline):
    model = PostImage
    extra = 1
    fields = ("image", "preview", "caption", "order")
    readonly_fields = ("preview",)
    ordering = ("order", "id")

    def preview(self, obj):
        if obj and getattr(obj, "image", None):
            return format_html(
                '<img src="{}" alt="" class="admin-image-thumb gallery-image-preview" data-preview="true">',
                obj.image.url,
            )
        return format_html(
            '<img alt="" class="admin-image-thumb gallery-image-preview" data-preview="true" style="display:none;">'
        )
    preview.short_description = "پیش‌نمایش"

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        # Allow selecting multiple files at once (mobile gallery, etc.)
        try:
            formset.form.base_fields["image"].widget.attrs["multiple"] = True
            formset.form.base_fields["image"].widget.attrs["class"] = (
                (formset.form.base_fields["image"].widget.attrs.get("class", "") + " gallery-multi-file").strip()
            )
        except Exception:
            pass
        return formset


# Post Admin
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    inlines = [PostImageInline]

    class Media:
        js = ("js/admin-gallery-preview.js",)

    # =========================
    # FORM OVERRIDES
    # =========================
    formfield_overrides = {
        models.DateTimeField: {
            "form_class": JalaliDateTimeField,
            "widget": AdminJalaliDateTimeWidget,
        },
    }

    # =========================
    # LIST PAGE
    # =========================
    list_display = (
        "title",
        "author_column",
        "category",
        "publication_column",
        "delete_status_column",
        "publish_date_column",
        "created_date_column",
        "updated_date_column",
        "views",
        "is_publish",
    )

    list_display_links = ("title",)
    list_per_page = 30

    # =========================
    # SEARCH / FILTER / ORDERING
    # =========================
    search_fields = ("title", "slug", "summary", "content")

    list_filter = (
        "status",
        "category",
        "publish_date",
        "created_date",
    )

    ordering = ("-created_date",)

    # =========================
    # IS PUBLISH
    # =========================
    def is_publish(self, obj):
        return obj.status == PostStatus.PUBLISHED and obj.publish_date <= timezone.now()

    is_publish.boolean = True
    is_publish.short_description = "نمایش"

    # =========================
    # QUERYSET (ROLE BASED)
    # =========================
    def get_queryset(self, request):
        qs = super().get_queryset(request).select_related("author", "category")

        if request.user.is_superuser or request.user.has_perm("news.view_all_posts"):
            return qs

        return qs.filter(author=request.user)

    # =========================
    # CHANGE PERMISSION
    # =========================
    def has_change_permission(self, request, obj=None):
        if obj is None:
            return True

        if request.user.is_superuser or request.user.has_perm("news.change_all_posts"):
            return True

        return obj.author_id == request.user.id

    # =========================
    # SAFE DELETE (FIXED + EXTENDED ROLE)
    # =========================
    def has_delete_permission(self, request, obj=None):

        # superuser full access
        if request.user.is_superuser:
            return True

        # editor / special user (your new requirement)
        if request.user.has_perm("news.delete_posts"):
            return True

        # normal users cannot delete
        return False

    # =========================
    # FIELDS (UNCHANGED LOGIC)
    # =========================
    def get_fields(self, request, obj=None):

        fields = [
            "title",
            "slug",
            "summary",
            "content",
            "image",
            "image_preview",
            "image_alt",
            "author",
            "category",
            "tags",
            "status",
            "publish_date",
            "send_push",
            "meta_description",
            "views",
            "created_date",
            "updated_date",
        ]

        self.readonly_fields = ["image_preview"]

        if not request.user.is_superuser:
            fields = [
                field for field in fields
                if field not in (
                    "author",
                    "views",
                    "created_date",
                    "updated_date",
                    "slug",
                )
            ]

        return fields

    # =========================
    # FIXED FORM (🔥 500 FIX HERE)
    # =========================
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)

        # 🔥 FIX: slug might not exist in form for non-superusers
        if "slug" in form.base_fields:
            form.base_fields["slug"].validators = []

        return form

    # =========================
    # SAVE MODEL
    # =========================
    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user

        return super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        # Support selecting multiple files at once in gallery image inputs.
        post = form.instance
        for key, files in request.FILES.lists():
            if not (key.startswith("gallery_images-") and key.endswith("-image")):
                continue
            if len(files) <= 1:
                continue
            for extra_file in files[1:]:
                PostImage.objects.create(post=post, image=extra_file)

    # =========================
    # IMAGE PREVIEW
    # =========================
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" alt="" class="admin-image-preview">',
                obj.image.url
            )
        return "تصویری انتخاب نشده!"

    # =========================
    # LIST COLUMNS
    # =========================
    @admin.display(description="نویسنده", ordering="author__username")
    def author_column(self, obj):
        if not obj.author:
            return "—"
        return (obj.author.first_name or "") + " " + (obj.author.last_name or "")

    @admin.display(description="وضعیت انتشار", ordering="status")
    def publication_column(self, obj):
        if obj.status == PostStatus.PUBLISHED:
            return "✅ منتشر شده"
        if obj.status == PostStatus.DRAFT:
            return "📝 پیش‌نویس"
        if obj.status == PostStatus.ARCHIVED:
            return "🔴🗄️ آرشیو"
        return obj.get_status_display()

    @admin.display(description="آرشیو", ordering="archived_at")
    def delete_status_column(self, obj):
        if obj.archived_at is None:
            return "_"

        delete_after = obj.archived_at + timezone.timedelta(days=30)
        remaining = delete_after - timezone.now()

        days = max(0, remaining.days)

        return f"{datetime2jalali(obj.archived_at).strftime('%Y/%m/%d %H:%M')} ({days} روز تا حذف کامل)"

    @admin.display(description="تاریخ انتشار", ordering="publish_date")
    def publish_date_column(self, obj):
        if not obj.publish_date:
            return "—"
        return datetime2jalali(obj.publish_date).strftime("%Y/%m/%d %H:%M")

    @admin.display(description="ساخته‌شده", ordering="created_date")
    def created_date_column(self, obj):
        if not obj.created_date:
            return "—"
        return datetime2jalali(obj.created_date).strftime("%Y/%m/%d %H:%M")

    @admin.display(description="آخرین آپدیت", ordering="updated_date")
    def updated_date_column(self, obj):
        if not obj.updated_date:
            return "—"
        return datetime2jalali(obj.updated_date).strftime("%Y/%m/%d %H:%M")

    # =========================
    # ACTIONS
    # =========================
    actions = (
        "publish_posts",
        "draft_posts",
        "archive_posts",
    )

    def get_actions(self, request):
        actions = super().get_actions(request)

        if not (request.user.is_superuser or request.user.has_perm("news.delete_all_posts")):
            actions.pop("restore_posts", None)

        return actions

    @admin.action(description="انتشار")
    def publish_posts(self, request, queryset):
        now = timezone.now()
        updated = 0
        for post in queryset:
            old_status = post.status
            if old_status != PostStatus.PUBLISHED:
                post.push_sent_at = None
                if not post.publish_date or post.publish_date <= now:
                    post.publish_date = now
            post.status = PostStatus.PUBLISHED
            post.save()
            updated += 1
        self.message_user(request, f"{updated} پست منتشر شد.", messages.SUCCESS)

    @admin.action(description="پیش نویس")
    def draft_posts(self, request, queryset):
        updated = queryset.draft()
        self.message_user(request, f"{updated} پست به پیش‌نویس برگشت.", messages.SUCCESS)

    @admin.action(description="آرشیو")
    def archive_posts(self, request, queryset):
        updated = queryset.archive()
        self.message_user(request, f"{updated} پست آرشیو شد", messages.WARNING)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = ["name", "slug"]

    def get_fields(self, request, obj=None):
        fields = [
            "name",
        ]
        if request.user.is_superuser:
            fields.append("slug")
        return fields

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):

    list_display = ["name", "slug"]

    def get_fields(self, request, obj=None):
        fields = [
            "name",
        ]
        if request.user.is_superuser:
            fields.append("slug")
        return fields

