from urllib.parse import quote_plus

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from .config import SEARCH_CONFIIG
from news.models import Post
from interactive.models import Report, ReportStatus
from polls.models import Poll, PollStatus

# Create your views here.

PAGE_SIZE = 24


class ChainedQuerySets:

    def __init__(self, querysets):
        self.querysets = list(querysets)
        self._counts = None

    def _get_counts(self):
        if self._counts is None:
            self._counts = [qs.count() for qs in self.querysets]
        return self._counts

    def __len__(self):
        return sum(self._get_counts())

    def __getitem__(self, k):
        if not isinstance(k, slice):
            return self[k:k + 1][0]

        start, stop, _ = k.indices(len(self))
        counts = self._get_counts()

        result = []
        offset = 0
        for qs, count in zip(self.querysets, counts):
            qs_start, qs_end = offset, offset + count

            if stop <= qs_start:
                break

            if start < qs_end:
                local_start = max(start, qs_start) - qs_start
                local_stop = min(stop, qs_end) - qs_start

                result.extend(list(qs[local_start:local_stop]))

            offset = qs_end

        return result


def search(request):
    query = request.GET.get("q", "").strip()
    page_number = request.GET.get("page", 1)

    if query:
        report_filter = Q(title__icontains=query) | Q(body__icontains=query)
    else:
        report_filter = Q()
    reports = (
        Report.objects.filter(status=ReportStatus.APPROVED)
        .filter(report_filter)
        .select_related("author")
        .order_by("-approved_at", "-created_at")
    )

    if query:
        poll_filter = (
            Q(question__icontains=query)
            | Q(summary__icontains=query)
            | Q(description__icontains=query)
            | Q(content__icontains=query)
        )
    else:
        poll_filter = Q()
    polls = (
        Poll.objects.filter(status=PollStatus.APPROVED)
        .filter(poll_filter)
        .order_by("-start_at", "-id")
    )

    querysets = [reports, polls]
    for entry in SEARCH_CONFIIG:
        model = entry["model"]
        fields = entry["fields"]
        order_by = entry["order_by"]

        q_filter = Q()
        for field in fields:
            q_filter |= Q(**{f"{field}__icontains": query})

        if model == Post:
            querysets.append(model.objects.published().filter(q_filter).order_by(order_by).distinct())
        else:
            querysets.append(model.objects.filter(q_filter).order_by(order_by).distinct())

    combined = ChainedQuerySets(querysets)
    paginator = Paginator(combined, PAGE_SIZE)
    page_obj = paginator.get_page(page_number)

    from interactive.services import attach_post_interaction_counts, attach_report_interaction_counts
    from polls.services import attach_poll_results

    items = list(page_obj.object_list)
    attach_post_interaction_counts([item for item in items if isinstance(item, Post)])
    attach_report_interaction_counts([item for item in items if isinstance(item, Report)])
    poll_items = [item for item in items if isinstance(item, Poll)]
    if poll_items:
        attach_poll_results(poll_items, request.user)
        from interactive.services import comment_counts_for, reaction_counts_for

        poll_comments = comment_counts_for("poll", poll_items)
        poll_reactions = reaction_counts_for("poll", poll_items)
        for poll in poll_items:
            poll.comments_count = poll_comments.get(poll.pk, 0)
            counts = poll_reactions.get(poll.pk, {"likes": 0, "dislikes": 0})
            poll.likes = counts["likes"]
            poll.dislikes = counts["dislikes"]
    page_obj.object_list = items

    return render(request, "search.html", {
        "query": query,
        "page_obj": page_obj,
        "extra_qs": f"q={quote_plus(query)}" if query else "",
    })
