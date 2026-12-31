from django.urls import path

from . import views

app_name = "interactive"

urlpatterns = [
    path("", views.report_list, name="list"),
    path("report/", views.report_create, name="report_create"),
    path("my-reports/", views.my_reports, name="my_reports"),
    path("my-comments/", views.my_comments, name="my_comments"),
    path("moderation/", views.moderation_dashboard, name="moderation"),
    path("report/<int:pk>/moderate/", views.report_moderate, name="report_moderate"),
    path("report/<int:pk>/edit/", views.report_edit, name="report_edit"),
    path("report/<int:pk>/followup/", views.report_followup, name="report_followup"),
    path("report/<int:pk>/<str:slug>/", views.report_detail, name="report_detail"),
    path("report/<int:pk>/", views.report_short_link, name="report_short_link"),
    path("comment/<int:pk>/archive/", views.comment_archive, name="comment_archive"),
    path("comment/<int:pk>/restore/", views.comment_restore, name="comment_restore"),
    path("api/comment/", views.comment_create, name="comment_create"),
    path("api/comment/<int:pk>/edit/", views.comment_edit, name="comment_edit"),
    path("api/comment/<int:pk>/delete/", views.comment_delete, name="comment_delete"),
    path("api/reaction/", views.reaction_toggle, name="reaction_toggle"),
]
