from django.shortcuts import render
from django.http.response import HttpResponse

# Create your views here.

def archive_list(request):
    return HttpResponse("archive list")

def archive_detail(request, year, month):
    return HttpResponse(f"archive detail, {year}, {month}")