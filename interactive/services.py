import os

from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db.models import Count
from django.utils import timezone

from news.models import Post, PostStatus

from .models import Comment, Reaction, Report, ReportStatus

from polls.models import Poll, PollStatus

from .permissions import is_comment_moderator, is_report_moderator

KIND_MODELS = {
    "post": Post,
    "report": Report,
    "poll": Poll,
}

COMMENT_PAGE_SIZE = 10


def can_moderate(user):
    return is_report_moderator(user)


def can_moderate_comments(user):
    return is_comment_moderator(user)


def can_moderate_reports(user):
    return is_report_moderator(user)


def content_type_for(kind):
    model = KIND_MODELS.get(kind)
    if model is None:
        return None
    return ContentType.objects.get_for_model(model)


def resolve_target(kind, object_id):
    """Return a visible target for reactions/comments, or None."""
    if kind == "post":
        return Post.objects.published().filter(pk=object_id).first()
    if kind == "report":
        return Report.objects.filter(pk=object_id, status=ReportStatus.APPROVED).first()
    if kind == "poll":
        return Poll.objects.filter(pk=object_id, status=PollStatus.APPROVED).first()
    return None


def reaction_data(kind, object_id, user=None):
    ct = content_type_for(kind)
    if ct is None:
        return {"likes": 0, "dislikes": 0, "user_reaction": 0}
    rows = (
        Reaction.objects.filter(content_type=ct, object_id=object_id, is_active=True)
        .values("value")
        .annotate(total=Count("id"))
    )
    likes = 0
    dislikes = 0
    for row in rows:
        if row["value"] == Reaction.Value.LIKE:
            likes = row["total"]
        elif row["value"] == Reaction.Value.DISLIKE:
            dislikes = row["total"]
    user_reaction = 0
    if user is not None and user.is_authenticated:
        reaction = Reaction.objects.filter(
            content_type=ct, object_id=object_id, user=user, is_active=True
        ).first()
        if reaction:
            user_reaction = reaction.value
    return {"likes": likes, "dislikes": dislikes, "user_reaction": user_reaction}


def build_interactions_context(kind, object_id, request, enabled=True):
    if not enabled:
        return {"enabled": False}
    user = request.user if request.user.is_authenticated else None
    data = reaction_data(kind, object_id, user)
    comments = comments_for(kind, object_id)
    comments_count = comments.count()
    paginator = Paginator(comments, COMMENT_PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("comments_page", 1))
    return {
        "enabled": True,
        "kind": kind,
        "object_id": object_id,
        "likes": data["likes"],
        "dislikes": data["dislikes"],
        "user_reaction": data["user_reaction"],
        "comments": page_obj.object_list,
        "comments_count": comments_count,
        "comments_page_obj": page_obj,
        "is_moderator": can_moderate_comments(user),
    }


def comments_for(kind, object_id):
    ct = content_type_for(kind)
    if ct is None:
        return Comment.objects.none()
    return (
        Comment.objects.filter(
            content_type=ct,
            object_id=object_id,
            is_active=True,
            archived_at__isnull=True,
        )
        .select_related("user")
        .order_by("created_at")
    )


def toggle_reaction(user, kind, object_id, value):
    ct = content_type_for(kind)
    if ct is None:
        return None
    existing = Reaction.objects.filter(content_type=ct, object_id=object_id, user=user).first()
    if existing is None:
        Reaction.objects.create(
            user=user, content_type=ct, object_id=object_id, value=value
        )
    elif existing.value == value and existing.is_active:
        existing.delete()
    else:
        existing.value = value
        existing.is_active = True
        existing.archived_at = None
        existing.save(update_fields=["value", "is_active", "archived_at"])
    return reaction_data(kind, object_id, user)


def archive_interactions(model, object_ids):
    """Archive comments and reactions that belong to the given model objects."""
    ids = [pk for pk in object_ids if pk is not None]
    if not ids:
        return
    ct = ContentType.objects.get_for_model(model)
    now = timezone.now()
    Comment.objects.filter(
        content_type=ct,
        object_id__in=ids,
        is_active=True,
        archived_at__isnull=True,
    ).update(is_active=False, archived_at=now)
    Reaction.objects.filter(
        content_type=ct,
        object_id__in=ids,
        is_active=True,
    ).update(is_active=False, archived_at=now)


def delete_interactions(model, object_ids):
    """Permanently delete comments and reactions of the given model objects."""
    ids = [pk for pk in object_ids if pk is not None]
    if not ids:
        return
    ct = ContentType.objects.get_for_model(model)
    Comment.objects.filter(content_type=ct, object_id__in=ids).delete()
    Reaction.objects.filter(content_type=ct, object_id__in=ids).delete()


def comment_counts_for(kind, objects):
    ct = content_type_for(kind)
    ids = [obj.pk for obj in objects]
    if not ids or ct is None:
        return {}
    rows = (
        Comment.objects.filter(
            content_type=ct,
            object_id__in=ids,
            is_active=True,
            archived_at__isnull=True,
        )
        .values("object_id")
        .annotate(total=Count("id"))
    )
    return {row["object_id"]: row["total"] for row in rows}


def reaction_counts_for(kind, objects):
    ct = content_type_for(kind)
    ids = [obj.pk for obj in objects]
    if not ids or ct is None:
        return {}
    rows = (
        Reaction.objects.filter(content_type=ct, object_id__in=ids, is_active=True)
        .values("object_id", "value")
        .annotate(total=Count("id"))
    )
    result = {pk: {"likes": 0, "dislikes": 0} for pk in ids}
    for row in rows:
        if row["value"] == Reaction.Value.LIKE:
            result[row["object_id"]]["likes"] = row["total"]
        elif row["value"] == Reaction.Value.DISLIKE:
            result[row["object_id"]]["dislikes"] = row["total"]
    return result


def comment_counts_for_reports(reports):
    return comment_counts_for("report", reports)


def reaction_counts_for_reports(reports):
    return reaction_counts_for("report", reports)


def attach_report_interaction_counts(reports):
    reports = list(reports)
    comments = comment_counts_for("report", reports)
    reactions = reaction_counts_for("report", reports)
    for report in reports:
        report.comments_count = comments.get(report.pk, 0)
        counts = reactions.get(report.pk, {"likes": 0, "dislikes": 0})
        report.likes = counts["likes"]
        report.dislikes = counts["dislikes"]
    return reports


def attach_post_interaction_counts(posts):
    post_list = [post for post in posts if isinstance(post, Post)]
    if not post_list:
        return posts
    comments = comment_counts_for("post", post_list)
    reactions = reaction_counts_for("post", post_list)
    for post in post_list:
        post.comments_count = comments.get(post.pk, 0)
        counts = reactions.get(post.pk, {"likes": 0, "dislikes": 0})
        post.likes = counts["likes"]
        post.dislikes = counts["dislikes"]
    return posts


def sync_report_post(report):
    """Create, update, or unpublish the news Post linked to an approved report."""
    post = report.published_post
    should_publish = report.status == ReportStatus.APPROVED and report.publish_as_post
    if should_publish:
        summary = (report.body or "").strip().replace("\n", " ")[:300]
        if post is None:
            post = Post(
                title=report.title[:200],
                summary=summary,
                content=report.body,
                status=PostStatus.PUBLISHED,
                publish_date=report.approved_at or timezone.now(),
                author=None if report.is_anonymous else report.author,
            )
            if report.image:
                try:
                    report.image.open("rb")
                    post.image.save(
                        os.path.basename(report.image.name),
                        ContentFile(report.image.read()),
                        save=False,
                    )
                except Exception:
                    pass
                finally:
                    try:
                        report.image.close()
                    except Exception:
                        pass
            post.save()
            Report.objects.filter(pk=report.pk).update(published_post=post)
            report.published_post = post
            return post
        post.title = report.title[:200]
        post.summary = summary
        post.content = report.body
        post.author = None if report.is_anonymous else report.author
        post.status = PostStatus.PUBLISHED
        if not post.publish_date:
            post.publish_date = report.approved_at or timezone.now()
        post.save()
        return post
    if post is not None and post.status != PostStatus.DRAFT:
        post.status = PostStatus.DRAFT
        post.save()
    return post
