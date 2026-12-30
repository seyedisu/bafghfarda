from django.shortcuts import render
from django.db.models import Q
from django.core.paginator import Paginator
from django.http.response import HttpResponse

from .config import SEARCH_CONFIIG
from news.models import Post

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
            pass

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

    querysets = []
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

    from interactive.services import attach_post_interaction_counts
    attach_post_interaction_counts(page_obj.object_list)

    return render(request, "search.html", {
        "query": query,
        "page_obj": page_obj
    })