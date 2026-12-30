from datetime import datetime

from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from jalali_date_new.utils import datetime2jalali

from news.models import Post

PAGE_SIZE = 24

PERSIAN_MONTHS = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
]


def _fa_digits(value):
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def _jalali_parts(value):
    local_value = timezone.localtime(value) if timezone.is_aware(value) else value
    return datetime2jalali(local_value)


def _month_label(jalali_year, jalali_month):
    return f"{PERSIAN_MONTHS[jalali_month - 1]} {_fa_digits(jalali_year)}"


def archive_list(request):
    months = {}
    for publish_date in Post.objects.published().values_list("publish_date", flat=True):
        if not publish_date:
            continue
        parts = _jalali_parts(publish_date)
        key = (parts.year, parts.month)
        months[key] = months.get(key, 0) + 1

    month_groups = [
        {
            "year": year,
            "month": month,
            "label": _month_label(year, month),
            "count": count,
        }
        for (year, month), count in sorted(months.items(), reverse=True)
    ]
    return render(request, "archive_index.html", {"month_groups": month_groups})


def archive_detail(request, year, month):
    if month < 1 or month > 12 or year < 1200:
        raise Http404("ماه آرشیو معتبر نیست.")

    # Jalali year Y starts around March of Gregorian year Y + 621.
    start = timezone.make_aware(datetime(year + 621, 3, 18))
    end = timezone.make_aware(datetime(year + 622, 3, 23))
    candidates = Post.objects.published().filter(publish_date__gte=start, publish_date__lt=end).order_by("-publish_date")
    posts = []
    for post in candidates:
        parts = _jalali_parts(post.publish_date)
        if parts.year == year and parts.month == month:
            posts.append(post)

    paginator = Paginator(posts, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    from interactive.services import attach_post_interaction_counts

    attach_post_interaction_counts(page_obj.object_list)

    return render(
        request,
        "archive_month.html",
        {
            "month_label": _month_label(year, month),
            "year": year,
            "month": month,
            "page_obj": page_obj,
            "paginator": paginator,
        },
    )
