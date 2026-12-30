from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from .models import Poll, PollOption, PollVote


def attach_poll_results(polls, user=None):
    """Attach options with counts/percent and the user's selected option ids."""
    polls = list(polls)
    if not polls:
        return polls
    poll_ids = [p.pk for p in polls]
    options = list(
        PollOption.objects.filter(poll_id__in=poll_ids)
        .annotate(vote_count=Count("votes"))
        .order_by("order", "id")
    )
    total_map = {}
    options_map = {}
    for option in options:
        options_map.setdefault(option.poll_id, []).append(option)
        total_map.setdefault(option.poll_id, 0)
        total_map[option.poll_id] += option.vote_count

    user_votes = {}
    if user is not None and getattr(user, "is_authenticated", False):
        rows = PollVote.objects.filter(poll_id__in=poll_ids, user=user).values_list(
            "poll_id", "option_id"
        )
        for poll_id, option_id in rows:
            user_votes.setdefault(poll_id, []).append(option_id)

    for poll in polls:
        poll.poll_options = options_map.get(poll.pk, [])
        poll.total_votes = total_map.get(poll.pk, 0)
        selected = user_votes.get(poll.pk, [])
        poll.user_option_ids = selected
        poll.user_option_id = selected[0] if selected else None
        for option in poll.poll_options:
            option.percent = round((option.vote_count / poll.total_votes) * 100) if poll.total_votes else 0
    return polls


def vote(poll, user, option_ids):
    """Save a single or multiple-choice vote. Returns (options, error)."""
    if not poll.is_active or poll.status != "approved":
        return None, "این نظرسنجی فعال نیست."
    if not poll.options.exists():
        return None, "این نظرسنجی هنوز گزینه‌ای ندارد."
    if not isinstance(option_ids, (list, tuple, set)):
        option_ids = [option_ids]
    ids = []
    for raw in option_ids:
        try:
            value = int(raw)
        except (TypeError, ValueError):
            continue
        if value not in ids:
            ids.append(value)
    if not ids:
        return None, "گزینه انتخاب‌شده معتبر نیست."

    options = list(PollOption.objects.filter(poll=poll, pk__in=ids))
    if len(options) != len(ids):
        return None, "گزینه انتخاب‌شده معتبر نیست."

    if not poll.allow_multiple:
        if len(ids) != 1:
            return None, "برای این نظرسنجی فقط یک گزینه را انتخاب کنید."
    elif poll.max_choices and len(ids) > poll.max_choices:
        return None, f"حداکثر {poll.max_choices} گزینه می‌توانید انتخاب کنید."

    with transaction.atomic():
        PollVote.objects.filter(poll=poll, user=user).exclude(option_id__in=ids).delete()
        existing = set(
            PollVote.objects.filter(poll=poll, user=user).values_list("option_id", flat=True)
        )
        for option_id in ids:
            if option_id not in existing:
                PollVote.objects.create(poll=poll, user=user, option_id=option_id)
    return PollOption.objects.filter(poll=poll, pk__in=ids), None


def _fa_digits(value):
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def admin_chart_data(poll):
    options = list(
        PollOption.objects.filter(poll=poll)
        .annotate(vote_count=Count("votes"))
        .order_by("order", "id")
    )
    total = sum(o.vote_count for o in options)
    for option in options:
        option.percent = int(round((option.vote_count / total) * 100)) if total else 0
        option.percent_display = f"{_fa_digits(option.percent)}٪"
    return {
        "chart_options": options,
        "chart_total": total,
        "chart_total_display": _fa_digits(total),
    }
