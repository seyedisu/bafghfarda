from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import services
from .models import Poll, PollStatus

PAGE_SIZE = 24


def poll_list(request):
    qs = Poll.objects.approved().filter(options__isnull=False).distinct().order_by("-start_at", "-id")
    paginator = Paginator(qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    polls = list(page_obj.object_list)
    services.attach_poll_results(polls, request.user)

    from interactive.services import comment_counts_for, reaction_counts_for

    comments = comment_counts_for("poll", polls)
    reactions = reaction_counts_for("poll", polls)
    for poll in polls:
        poll.comments_count = comments.get(poll.pk, 0)
        counts = reactions.get(poll.pk, {"likes": 0, "dislikes": 0})
        poll.likes = counts["likes"]
        poll.dislikes = counts["dislikes"]

    return render(request, "polls/list.html", {"polls": polls, "page_obj": page_obj})


def poll_detail(request, pk, slug=None):
    poll = get_object_or_404(Poll.objects.filter(status=PollStatus.APPROVED), pk=pk)

    viewed_polls = request.session.get("viewed_polls", [])
    if poll.pk not in viewed_polls:
        Poll.objects.filter(pk=poll.pk).update(views=F("views") + 1)
        viewed_polls.append(poll.pk)
        request.session["viewed_polls"] = viewed_polls
        poll.views += 1

    services.attach_poll_results([poll], request.user)
    from interactive.services import build_interactions_context

    return render(
        request,
        "polls/detail.html",
        {
            "poll": poll,
            "interactions": build_interactions_context("poll", poll.pk, request),
        },
    )


def poll_short_link(request, pk):
    poll = get_object_or_404(Poll.objects.filter(status=PollStatus.APPROVED), pk=pk)
    return redirect(poll.get_absolute_url())


@login_required
@require_POST
def poll_vote(request, pk):
    poll = get_object_or_404(Poll.objects.filter(status=PollStatus.APPROVED), pk=pk)
    default_url = poll.get_absolute_url()
    next_url = request.POST.get("next") or default_url
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = default_url
    if not poll.is_active:
        messages.error(request, "این نظرسنجی فعال نیست.")
        return redirect(next_url)
    option_ids = request.POST.getlist("option")
    _, error = services.vote(poll, request.user, option_ids)
    if error:
        messages.error(request, error)
    else:
        messages.success(request, "رأی شما ثبت شد. می‌توانید رأی خود را تغییر دهید.")
    return redirect(next_url)
