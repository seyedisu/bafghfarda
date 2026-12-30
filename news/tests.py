import io
import os
import shutil

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from .models import Post, PostStatus

MEDIA_ROOT = "/tmp/bafghfarda-news-test-media"


def make_post_image():
    buffer = io.BytesIO()
    Image.new("RGB", (160, 90), color=(200, 100, 50)).save(buffer, format="JPEG")
    return SimpleUploadedFile("post.jpg", buffer.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class PostMediaCleanupTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def _ckeditor_file(self, name):
        path = os.path.join(MEDIA_ROOT, "ckeditor", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(b"fake-image")
        return path

    def test_deleting_post_removes_image_and_ckeditor_images(self):
        ck_name = "2026/12/29/post-image.jpg"
        ck_path = self._ckeditor_file(ck_name)
        post = Post.objects.create(
            title="پست تست حذف",
            content=f'<p>متن</p><img src="/media/ckeditor/{ck_name}" alt="">',
            status=PostStatus.DRAFT,
        )
        post.image.save("post-main.jpg", make_post_image(), save=True)
        image_path = post.image.path
        self.assertTrue(os.path.exists(image_path))
        self.assertTrue(os.path.exists(ck_path))

        with self.captureOnCommitCallbacks(execute=True):
            post.delete()

        self.assertFalse(os.path.exists(image_path))
        self.assertFalse(os.path.exists(ck_path))

    def test_ckeditor_image_shared_by_two_posts_is_kept_until_last_delete(self):
        ck_name = "2026/12/29/shared-image.jpg"
        ck_path = self._ckeditor_file(ck_name)
        html = f'<p>متن</p><img src="/media/ckeditor/{ck_name}">'
        first = Post.objects.create(title="پست اول", content=html, status=PostStatus.DRAFT)
        second = Post.objects.create(title="پست دوم", content=html, status=PostStatus.DRAFT)

        with self.captureOnCommitCallbacks(execute=True):
            first.delete()
        self.assertTrue(os.path.exists(ck_path))

        with self.captureOnCommitCallbacks(execute=True):
            second.delete()
        self.assertFalse(os.path.exists(ck_path))

    def test_removing_ckeditor_image_from_content_deletes_unused_file(self):
        ck_name = "2026/12/29/removed-image.jpg"
        ck_path = self._ckeditor_file(ck_name)
        post = Post.objects.create(
            title="پست ویرایش",
            content=f'<p>متن</p><img src="/media/ckeditor/{ck_name}">',
            status=PostStatus.DRAFT,
        )
        post.content = "<p>متن بدون تصویر</p>"
        with self.captureOnCommitCallbacks(execute=True):
            post.save()
        self.assertFalse(os.path.exists(ck_path))
