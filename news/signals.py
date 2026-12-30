import logging
import re
from html import unescape
from urllib.parse import unquote, urlsplit

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from core.storage import CKEditorStorage

from .models import Post

logger = logging.getLogger(__name__)

IMAGE_SRC_RE = re.compile(r'<img\b[^>]*\bsrc\s*=\s*["\']([^"\']+)["\']', re.I)
CKEDITOR_MARKER = "/ckeditor/"


def extract_ckeditor_image_names(html_content):
    """Return safe CKEditor storage-relative paths referenced by <img> tags."""
    names = set()
    for src in IMAGE_SRC_RE.findall(html_content or ""):
        path = urlsplit(unescape(src)).path
        index = path.lower().find(CKEDITOR_MARKER)
        if index == -1:
            continue
        name = unquote(path[index + len(CKEDITOR_MARKER):]).lstrip("/")
        if not name:
            continue
        parts = name.split("/")
        if any(part in ("", ".", "..") for part in parts):
            continue
        names.add(name)
    return names


def _names_used_elsewhere(names, exclude_pk=None):
    if not names:
        return set()
    queryset = Post.objects.all()
    if exclude_pk:
        queryset = queryset.exclude(pk=exclude_pk)
    used = set()
    for name in names:
        filename = name.rsplit("/", 1)[-1]
        if not filename:
            continue
        for content in queryset.filter(content__contains=filename).values_list("content", flat=True):
            used |= extract_ckeditor_image_names(content)
    return used


def _delete_ckeditor_images(names):
    if not names:
        return
    storage = CKEditorStorage()
    for name in names:
        try:
            if storage.exists(name):
                storage.delete(name)
        except Exception:
            logger.exception("Could not delete CKEditor image %s", name)


def schedule_ckeditor_image_cleanup(names, exclude_pk=None):
    names = set(names or [])
    if not names:
        return

    def run():
        still_used = _names_used_elsewhere(names, exclude_pk=exclude_pk)
        _delete_ckeditor_images(names - still_used)

    transaction.on_commit(run, using="default")


@receiver(pre_save, sender=Post)
def remember_old_ckeditor_content(sender, instance, raw=False, **kwargs):
    if raw or not instance.pk:
        return
    try:
        old_content = sender.objects.only("content").get(pk=instance.pk).content
    except sender.DoesNotExist:
        return
    instance._old_ckeditor_content = old_content


@receiver(post_save, sender=Post)
def cleanup_removed_ckeditor_images(sender, instance, raw=False, created=False, **kwargs):
    if raw or created:
        return
    old_content = getattr(instance, "_old_ckeditor_content", None)
    if old_content is None:
        return
    try:
        del instance._old_ckeditor_content
    except AttributeError:
        pass
    removed = extract_ckeditor_image_names(old_content) - extract_ckeditor_image_names(instance.content)
    if removed:
        schedule_ckeditor_image_cleanup(removed, exclude_pk=instance.pk)


@receiver(post_delete, sender=Post)
def cleanup_deleted_post_ckeditor_images(sender, instance, **kwargs):
    names = extract_ckeditor_image_names(instance.content)
    if names:
        schedule_ckeditor_image_cleanup(names)


@receiver(post_delete, sender=Post)
def delete_post_interactions(sender, instance, **kwargs):
    from interactive.services import delete_interactions

    delete_interactions(Post, [instance.pk])
