import json
from urllib.parse import quote_plus

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from home.models import Ad, AdLocations

from . import services
from notifications.push import broadcast as notify_broadcast

from .models import (
    Comment,
    FollowUpStatus,
    Reaction,
    Report,
    ReportStatus,
    SiteSettings,
)

PAGE_SIZE = 24


def report_list(request):
    qs = (
        Report.objects.filter(status=ReportStatus.APPROVED)
        .select_related("author")
        .order_by("-approved_at", "-created_at")
    )
    paginator = Paginator(qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    services.attach_report_interaction_counts(page_obj.object_list)

    return render(
        request,
        "interactive/list.html",
        {
            "page_obj": page_obj,
            "interactive_ad": Ad.active_for(AdLocations.INTERACTIVE),
            "is_moderator": services.can_moderate_reports(request.user),
        },
    )


@login_required
def report_create(request):
    error = ""
    data = {"title": "", "body": "", "is_anonymous": False}
    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()
        body = (request.POST.get("body") or "").strip()
        image = request.FILES.get("image")
        needs_follow_up = bool(request.POST.get("needs_follow_up"))
        is_anonymous = bool(request.POST.get("is_anonymous"))
        author_device_id = (request.POST.get("device_id") or "").strip()[:64]
        data = {"title": title, "body": body, "needs_follow_up": needs_follow_up, "is_anonymous": is_anonymous}

        if not title:
            error = "عنوان گزارش را وارد کنید."
        elif len(title) > 200:
            error = "عنوان گزارش حداکثر ۲۰۰ کاراکتر است."
        elif not body:
            error = "متن گزارش را وارد کنید."
        else:
            settings_obj = SiteSettings.get_solo()
            report = Report(
                author=request.user,
                title=title,
                body=body,
                is_anonymous=is_anonymous,
                author_device_id=author_device_id,
                follow_up_requested=needs_follow_up and settings_obj.follow_up_enabled,
            )
            if image is not None:
                report.image = image
            try:
                report.full_clean(exclude=["slug", "approved_at", "approved_by"])
            except Exception as exc:
                messages_list = []
                if hasattr(exc, "message_dict"):
                    for field_errors in exc.message_dict.values():
                        messages_list.extend(field_errors)
                error = " ".join(messages_list) or "اطلاعات وارد شده معتبر نیست."
            else:
                report.save()
                try:
                    if report.author_device_id:
                        notify_broadcast(
                            f"گزارش {report.title} ثبت شد. در انتظار تایید مدیر.",
                            "",
                            report.get_absolute_url(),
                            target_device=report.author_device_id,
                        )
                except Exception:
                    pass
                messages.success(
                    request,
                    "گزارش شما ارسال شد و بعد از تایید در بخش «بافق‌فردا تعاملی» نمایش داده می‌شود.",
                )
                return redirect(report.get_absolute_url())

    return render(
        request,
        "interactive/report_form.html",
        {
            "error": error,
            "data": data,
            "follow_up_enabled": SiteSettings.get_solo().follow_up_enabled,
        },
    )


@login_required
def my_reports(request):
    qs = (
        Report.objects.filter(author=request.user)
        .select_related("author")
        .order_by("-created_at")
    )
    paginator = Paginator(qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    services.attach_report_interaction_counts(page_obj.object_list)
    return render(request, "interactive/my_reports.html", {"page_obj": page_obj})


def report_detail(request, pk, slug=None):
    report = get_object_or_404(Report.objects.select_related("author"), pk=pk)
    is_approved = report.status == ReportStatus.APPROVED
    can_view_pending = request.user.is_authenticated and (
        report.author_id == request.user.id
        or services.can_moderate_reports(request.user)
    )
    if not is_approved and not can_view_pending:
        messages.error(request, "این گزارش هنوز تایید نشده است.")
        return redirect(reverse("interactive:list"))

    viewed_reports = request.session.get("viewed_reports", [])
    if report.pk not in viewed_reports:
        Report.objects.filter(pk=report.pk).update(views=F("views") + 1)
        viewed_reports.append(report.pk)
        request.session["viewed_reports"] = viewed_reports
        report.views += 1

    context = {
        "report": report,
        "is_moderator": services.can_moderate_reports(request.user),
        "follow_up_choices": FollowUpStatus.choices,
        "follow_up_enabled": SiteSettings.get_solo().follow_up_enabled,
        "interactive_ad": Ad.active_for(AdLocations.INTERACTIVE),
        "interactions": services.build_interactions_context(
            "report", report.pk, request, enabled=is_approved
        ),
    }
    return render(request, "interactive/detail.html", context)


def report_short_link(request, pk):
    report = get_object_or_404(Report.objects.select_related("author"), pk=pk)
    return redirect(report.get_absolute_url())


def _parse_body(request):
    if request.content_type == "application/json":
        try:
            return json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return {}
    return request.POST


@login_required
def my_comments(request):
    qs = (
        Comment.objects.filter(user=request.user, is_active=True, archived_at__isnull=True)
        .select_related("user", "content_type")
        .order_by("-created_at")
    )
    paginator = Paginator(qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    for comment in page_obj.object_list:
        target = comment.target
        comment.target_title = str(target) if target is not None else "مطلب حذف‌شده"
        comment.target_url = target.get_absolute_url() if target is not None and hasattr(target, "get_absolute_url") else ""
    return render(request, "interactive/my_comments.html", {"page_obj": page_obj})


@login_required
@require_POST
def comment_archive(request, pk):
    if not services.can_moderate_comments(request.user):
        return JsonResponse({"ok": False, "error": "دسترسی ندارید."}, status=403)
    comment = get_object_or_404(Comment, pk=pk)
    comment.is_active = False
    comment.archived_at = timezone.now()
    comment.save(update_fields=["is_active", "archived_at"])
    if request.content_type == "application/json" or request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"ok": True})
    messages.success(request, "نظر آرشیو شد.")
    return redirect(request.META.get("HTTP_REFERER") or reverse("interactive:list"))


@login_required
@require_POST
def comment_restore(request, pk):
    if not services.can_moderate_comments(request.user):
        return JsonResponse({"ok": False, "error": "دسترسی ندارید."}, status=403)
    comment = get_object_or_404(Comment, pk=pk)
    comment.is_active = True
    comment.archived_at = None
    comment.save(update_fields=["is_active", "archived_at"])
    if request.content_type == "application/json" or request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"ok": True})
    messages.success(request, "نظر بازگردانده شد.")
    return redirect(request.META.get("HTTP_REFERER") or reverse("interactive:moderation"))


@login_required
def moderation_dashboard(request):
    can_comments = services.can_moderate_comments(request.user)
    can_reports = services.can_moderate_reports(request.user)
    if not (can_comments or can_reports):
        messages.error(request, "دسترسی به بخش مدیریت داخل سایت ندارید.")
        return redirect(reverse("home:home"))
    pending_reports = []
    approved_reports = []
    rejected_reports = []
    archived_reports = []
    if can_reports:
        pending_qs = (
            Report.objects.filter(status=ReportStatus.PENDING)
            .exclude(status=ReportStatus.ARCHIVED)
            .select_related("author")
            .order_by("-created_at")
        )
        pending_reports = Paginator(pending_qs, 20).get_page(request.GET.get("reports_page", 1))
        approved_qs = (
            Report.objects.filter(status=ReportStatus.APPROVED)
            .select_related("author")
            .order_by("-approved_at", "-created_at")
        )
        approved_reports = Paginator(approved_qs, 20).get_page(request.GET.get("approved_page", 1))
        rejected_qs = (
            Report.objects.filter(status=ReportStatus.REJECTED)
            .select_related("author")
            .order_by("-created_at")
        )
        rejected_reports = Paginator(rejected_qs, 20).get_page(request.GET.get("rejected_page", 1))
        archived_qs = (
            Report.objects.filter(status=ReportStatus.ARCHIVED)
            .select_related("author")
            .order_by("-archived_at")
        )
        archived_reports = Paginator(archived_qs, 20).get_page(request.GET.get("archived_reports_page", 1))
    archived_comments = []
    active_comments = []
    if can_comments:
        archived_qs = Comment.objects.archived().select_related("user").order_by("-archived_at")
        active_qs = (
            Comment.objects.filter(is_active=True, archived_at__isnull=True)
            .select_related("user", "content_type")
            .order_by("-created_at")
        )
        archived_comments = Paginator(archived_qs, 20).get_page(request.GET.get("archived_page", 1))
        active_comments = Paginator(active_qs, 20).get_page(request.GET.get("comments_page", 1))
        for comment in list(archived_comments.object_list) + list(active_comments.object_list):
            target = comment.target
            comment.target_title = str(target) if target is not None else "مطلب حذف‌شده"
    return render(
        request,
        "interactive/moderation.html",
        {
            "pending_reports": pending_reports,
            "approved_reports": approved_reports,
            "rejected_reports": rejected_reports,
            "archived_reports": archived_reports,
            "active_comments": active_comments,
            "archived_comments": archived_comments,
            "can_moderate_reports": can_reports,
            "can_moderate_comments": can_comments,
        },
    )


@login_required
@require_POST
def report_moderate(request, pk):
    if not services.can_moderate_reports(request.user):
        return JsonResponse({"ok": False, "error": "دسترسی ندارید."}, status=403)
    report = get_object_or_404(Report, pk=pk)
    action = (request.POST.get("action") or "").strip()
    if action == "approve":
        report.status = ReportStatus.APPROVED
        report.approved_at = report.approved_at or timezone.now()
        report.approved_by = request.user
        report.rejection_reason = ""
        report.archived_at = None
    elif action == "reject":
        report.status = ReportStatus.REJECTED
        report.approved_at = None
        report.approved_by = request.user
        report.rejection_reason = (request.POST.get("reason") or "").strip()
        report.archived_at = None
    elif action == "archive":
        report.status = ReportStatus.ARCHIVED
        report.archived_at = timezone.now()
    elif action == "restore":
        report.status = ReportStatus.PENDING
        report.archived_at = None
        report.rejection_reason = ""
    messages.success(request, "وضعیت گزارش به‌روزرسانی شد.")
    report.save()
    services.sync_report_post(report)
    next_url = request.META.get("HTTP_REFERER") or report.get_absolute_url()
    try:
        if report.author_device_id:
            if action == "approve":
                notify_broadcast(
                    f"گزارش {report.title} تایید شد",
                    "",
                    report.get_absolute_url(),
                    target_device=report.author_device_id,
                )
            elif action == "reject":
                notify_broadcast(
                    f"گزارش {report.title} رد شد.",
                    report.rejection_reason,
                    report.get_absolute_url(),
                    target_device=report.author_device_id,
                )
    except Exception:
        pass
    return redirect(next_url)


@login_required
@require_POST
def report_followup(request, pk):
    if not services.can_moderate_reports(request.user):
        return JsonResponse({"ok": False, "error": "دسترسی ندارید."}, status=403)
    report = get_object_or_404(Report, pk=pk)
    action = (request.POST.get("action") or "").strip()
    if action == "clear":
        report.follow_up_requested = False
        report.follow_up_status = FollowUpStatus.NONE
        report.follow_up_note = ""
        report.follow_up_by = None
        report.follow_up_at = None
    else:
        status = (request.POST.get("status") or "").strip()
        if status in dict(FollowUpStatus.choices):
            report.follow_up_status = status
            report.follow_up_note = (request.POST.get("note") or "").strip()
            report.follow_up_by = request.user
            report.follow_up_at = timezone.now()
            if status != FollowUpStatus.NONE:
                report.follow_up_requested = True
    messages.success(request, "پیگیری گزارش به‌روزرسانی شد.")
    report.save()
    try:
        if report.author_device_id:
            if report.follow_up_status == FollowUpStatus.IN_PROGRESS:
                notify_broadcast(
                    f"گزارش {report.title} درحال پیگیری میباشد.",
                    "",
                    report.get_absolute_url(),
                    target_device=report.author_device_id,
                )
            elif report.follow_up_status == FollowUpStatus.DONE:
                notify_broadcast(
                    f"پیگیری گزارش {report.title} انجام شد",
                    report.follow_up_note,
                    report.get_absolute_url(),
                    target_device=report.author_device_id,
                )
    except Exception:
        pass
    return redirect(report.get_absolute_url())


@require_POST
def comment_create(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {
                "ok": False,
                "error": "برای ثبت نظر باید وارد حساب خود شوید.",
                "login_url": reverse("accounts:auth"),
            },
            status=401,
        )

    data = _parse_body(request)
    kind = (data.get("kind") or "").strip()
    try:
        object_id = int(data.get("object_id") or 0)
    except (TypeError, ValueError):
        object_id = 0
    body = (data.get("body") or "").strip()

    target = services.resolve_target(kind, object_id)
    if target is None:
        return JsonResponse({"ok": False, "error": "مطلب مورد نظر پیدا نشد."}, status=404)
    if not body:
        return JsonResponse({"ok": False, "error": "متن نظر را وارد کنید."}, status=400)
    if len(body) > 1000:
        return JsonResponse({"ok": False, "error": "متن نظر حداکثر ۱۰۰۰ کاراکتر است."}, status=400)

    ct = services.content_type_for(kind)
    comment = Comment.objects.create(
        user=request.user,
        content_type=ct,
        object_id=object_id,
        body=body,
    )
    html = render_to_string(
        "partials/_comment_item.html",
        {"comment": comment, "moderator": services.can_moderate_comments(request.user)},
        request=request,
    )
    count = services.comments_for(kind, object_id).count()
    return JsonResponse(
        {"ok": True, "html": html, "count": count, "is_moderator": services.can_moderate_comments(request.user)}
    )


@require_POST
def comment_edit(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse(
            {
                "ok": False,
                "error": "برای ویرایش نظر باید وارد حساب خود شوید.",
                "login_url": reverse("accounts:auth"),
            },
            status=401,
        )
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user_id != request.user.id:
        return JsonResponse({"ok": False, "error": "فقط صاحب نظر می‌تواند آن را ویرایش کند."}, status=403)
    if not comment.is_active or comment.archived_at is not None:
        return JsonResponse({"ok": False, "error": "این نظر قابل ویرایش نیست."}, status=400)

    data = _parse_body(request)
    body = (data.get("body") or "").strip()
    if not body:
        return JsonResponse({"ok": False, "error": "متن نظر را وارد کنید."}, status=400)
    if len(body) > 1000:
        return JsonResponse({"ok": False, "error": "متن نظر حداکثر ۱۰۰۰ کاراکتر است."}, status=400)

    comment.body = body
    comment.save(update_fields=["body"])
    target = comment.target
    comment.target_title = str(target) if target is not None else "مطلب حذف‌شده"
    comment.target_url = (
        target.get_absolute_url()
        if target is not None and hasattr(target, "get_absolute_url")
        else ""
    )
    html = render_to_string(
        "partials/_comment_item.html",
        {"comment": comment, "moderator": services.can_moderate_comments(request.user)},
        request=request,
    )
    return JsonResponse({"ok": True, "html": html})


@require_POST
def comment_delete(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse(
            {
                "ok": False,
                "error": "برای حذف نظر باید وارد حساب خود شوید.",
                "login_url": reverse("accounts:auth"),
            },
            status=401,
        )
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user_id != request.user.id:
        return JsonResponse({"ok": False, "error": "فقط صاحب نظر می‌تواند آن را حذف کند."}, status=403)

    if comment.is_active or comment.archived_at is None:
        comment.is_active = False
        comment.archived_at = timezone.now()
        comment.save(update_fields=["is_active", "archived_at"])
    count = Comment.objects.filter(
        content_type_id=comment.content_type_id,
        object_id=comment.object_id,
        is_active=True,
        archived_at__isnull=True,
    ).count()
    return JsonResponse({"ok": True, "count": count})


@require_POST
def reaction_toggle(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {
                "ok": False,
                "error": "برای ثبت بازخورد باید وارد حساب خود شوید.",
                "login_url": reverse("accounts:auth"),
            },
            status=401,
        )

    data = _parse_body(request)
    kind = (data.get("kind") or "").strip()
    try:
        object_id = int(data.get("object_id") or 0)
        value = int(data.get("value") or 0)
    except (TypeError, ValueError):
        object_id = 0
        value = 0

    if value not in (Reaction.Value.LIKE, Reaction.Value.DISLIKE):
        return JsonResponse({"ok": False, "error": "بازخورد نامعتبر است."}, status=400)
    if services.resolve_target(kind, object_id) is None:
        return JsonResponse({"ok": False, "error": "مطلب مورد نظر پیدا نشد."}, status=404)

    summary = services.toggle_reaction(request.user, kind, object_id, value)
    return JsonResponse({"ok": True, **summary})


@login_required
def report_edit(request, pk):
    if not services.can_moderate_reports(request.user):
        messages.error(request, "دسترسی به ویرایش گزارش ندارید.")
        return redirect(reverse("interactive:list"))

    report = get_object_or_404(Report, pk=pk)
    error = ""
    data = {
        "title": report.title,
        "body": report.body,
    }

    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()
        body = (request.POST.get("body") or "").strip()
        image = request.FILES.get("image")
        remove_image = bool(request.POST.get("remove_image"))
        data = {"title": title, "body": body}

        if not title:
            error = "عنوان گزارش را وارد کنید."
        elif len(title) > 200:
            error = "عنوان گزارش حداکثر ۲۰۰ کاراکتر است."
        elif not body:
            error = "متن گزارش را وارد کنید."
        else:
            report.title = title
            report.body = body
            if remove_image:
                report.image = None
            elif image is not None:
                report.image = image
            try:
                report.full_clean(exclude=["slug", "approved_at", "approved_by"])
            except Exception as exc:
                messages_list = []
                if hasattr(exc, "message_dict"):
                    for field_errors in exc.message_dict.values():
                        messages_list.extend(field_errors)
                error = " ".join(messages_list) or "اطلاعات وارد شده معتبر نیست."
            else:
                report.save()
                services.sync_report_post(report)
                messages.success(request, "گزارش به‌روزرسانی شد.")
                return redirect(report.get_absolute_url())

    return render(
        request,
        "interactive/report_edit.html",
        {
            "report": report,
            "error": error,
            "data": data,
        },
    )
