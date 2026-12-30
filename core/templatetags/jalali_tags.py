from datetime import date, datetime, time

from django import template
from django.utils import timezone

register = template.Library()

_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _to_jalali(value, fmt):
    if not value:
        return ""
    if isinstance(value, date) and not isinstance(value, datetime):
        value = datetime.combine(value, time.min)
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    try:
        from jalali_date_new.utils import datetime2jalali

        jalali_value = datetime2jalali(value)
    except Exception:
        return ""
    return jalali_value.strftime(fmt).translate(_PERSIAN_DIGITS)


@register.filter
def jalali(value):
    """Format a date/datetime as a Jalali date with Persian digits."""
    return _to_jalali(value, "%Y/%m/%d")


@register.filter
def jalali_datetime(value):
    """Format a datetime as a Jalali date and time with Persian digits."""
    return _to_jalali(value, "%Y/%m/%d - %H:%M")
