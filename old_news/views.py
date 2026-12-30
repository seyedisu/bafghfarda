from django.shortcuts import render, get_object_or_404
from django.http.response import HttpResponse
from .models import OldPost

# Create your views here.

def old_news_detail(request, pk):
    post = get_object_or_404(OldPost, id=pk)
    return render(request, "old_news_detail.html", {
        "post": post
    })