import io
import os
import shutil

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from news.models import Post, PostStatus

from .models import Comment, Reaction, Report, ReportStatus

User = get_user_model()


def make_image(name="test.jpg"):
    buffer = io.BytesIO()
    Image.new("RGB", (200, 120), color=(200, 100, 50)).save(buffer, format="JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT="/tmp/bafghfarda-test-media")
class InteractionTests(TestCase):
    databases = {"default", "old"}

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree("/tmp/bafghfarda-test-media", ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user(
            username="09121234567", password="StrongPass123", first_name="علی", last_name="رضایی"
        )
        self.post = Post.objects.create(
            title="خبر آزمایشی",
            summary="خلاصه",
            content="متن خبر",
            status=PostStatus.PUBLISHED,
            publish_date=timezone.now(),
        )

    def test_anonymous_can_read_but_not_comment_or_react(self):
        response = self.client.get(self.post.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "نظرات")
        self.assertContains(response, "وارد حساب خود شوید")

        response = self.client.post(
            reverse("interactive:comment_create"),
            {"kind": "post", "object_id": self.post.pk, "body": "نظر مهمان"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

        response = self.client.post(
            reverse("interactive:reaction_toggle"),
            {"kind": "post", "object_id": self.post.pk, "value": "1"},
        )
        self.assertEqual(response.status_code, 401)

    def test_logged_in_comment_and_reaction_toggle(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("interactive:comment_create"),
            {"kind": "post", "object_id": self.post.pk, "body": "نظر من"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], 1)
        self.assertIn("نظر من", data["html"])
        self.assertIn("علی رضایی", data["html"])
        self.assertEqual(Comment.objects.count(), 1)

        # Like
        response = self.client.post(
            reverse("interactive:reaction_toggle"),
            {"kind": "post", "object_id": self.post.pk, "value": "1"},
        )
        data = response.json()
        self.assertEqual((data["likes"], data["dislikes"], data["user_reaction"]), (1, 0, 1))

        # Same again removes it
        data = self.client.post(
            reverse("interactive:reaction_toggle"),
            {"kind": "post", "object_id": self.post.pk, "value": "1"},
        ).json()
        self.assertEqual((data["likes"], data["dislikes"], data["user_reaction"]), (0, 0, 0))

        # Dislike
        data = self.client.post(
            reverse("interactive:reaction_toggle"),
            {"kind": "post", "object_id": self.post.pk, "value": "-1"},
        ).json()
        self.assertEqual((data["likes"], data["dislikes"], data["user_reaction"]), (0, 1, -1))

        # Switch back to like
        data = self.client.post(
            reverse("interactive:reaction_toggle"),
            {"kind": "post", "object_id": self.post.pk, "value": "1"},
        ).json()
        self.assertEqual((data["likes"], data["dislikes"], data["user_reaction"]), (1, 0, 1))
        self.assertEqual(Reaction.objects.count(), 1)

        response = self.client.get(self.post.get_absolute_url())
        self.assertContains(response, "نظر من")

    def test_comment_validation(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("interactive:comment_create"),
            {"kind": "post", "object_id": self.post.pk, "body": "   "},
        )
        self.assertEqual(response.status_code, 400)
        response = self.client.post(
            reverse("interactive:comment_create"),
            {"kind": "post", "object_id": self.post.pk, "body": "x" * 1001},
        )
        self.assertEqual(response.status_code, 400)
        response = self.client.post(
            reverse("interactive:comment_create"),
            {"kind": "post", "object_id": 999999, "body": "سلام"},
        )
        self.assertEqual(response.status_code, 404)

    def test_report_submit_and_approve_flow(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("interactive:report_create"),
            {"title": "گزارش بدون تصویر", "body": "متن بدون تصویر"},
        )
        report_no_image = Report.objects.get(title="گزارش بدون تصویر")
        self.assertEqual(report_no_image.status, ReportStatus.PENDING)
        self.assertFalse(report_no_image.image)
        self.assertRedirects(response, report_no_image.get_absolute_url())

        response = self.client.post(
            reverse("interactive:report_create"),
            {"title": "گزارش شهروندی", "body": "متن گزارش", "image": make_image()},
        )
        report = Report.objects.get(title="گزارش شهروندی")
        self.assertEqual(report.status, ReportStatus.PENDING)
        self.assertRedirects(response, report.get_absolute_url())
        self.assertContains(self.client.get(report.get_absolute_url()), "در انتظار تایید")

        # Anonymous cannot see pending report
        self.client.logout()
        response = self.client.get(report.get_absolute_url())
        self.assertRedirects(response, reverse("interactive:list"))
        response = self.client.get(reverse("interactive:list"))
        self.assertNotContains(response, "گزارش شهروندی")

        # Admin in "مدیر تعاملی" group can approve
        reviewer = User.objects.create_user(
            username="reviewer", password="StrongPass123", first_name="مریم", last_name="کریمی", is_staff=True
        )
        group = Group.objects.get(name="مدیر تعاملی")
        reviewer.groups.add(group)
        self.client.force_login(reviewer)

        response = self.client.get(reverse("admin:interactive_report_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "گزارش شهروندی")

        response = self.client.post(
            reverse("admin:interactive_report_changelist"),
            {"action": "approve_reports", "_selected_action": [report.pk]},
        )
        self.assertEqual(response.status_code, 302)
        report.refresh_from_db()
        self.assertEqual(report.status, ReportStatus.APPROVED)
        self.assertEqual(report.approved_by, reviewer)
        self.assertIsNotNone(report.approved_at)

        # Now public list and detail show it with author name
        self.client.logout()
        response = self.client.get(reverse("interactive:list"))
        self.assertContains(response, "گزارش شهروندی")
        self.assertContains(response, "علی رضایی")
        detail = self.client.get(report.get_absolute_url())
        self.assertContains(detail, "گزارش شهروندی")
        self.assertContains(detail, "نظرات")

        # Comments and reactions on approved report
        self.client.force_login(self.user)
        data = self.client.post(
            reverse("interactive:comment_create"),
            {"kind": "report", "object_id": report.pk, "body": "گزارش خوبی بود"},
        ).json()
        self.assertTrue(data["ok"])
        data = self.client.post(
            reverse("interactive:reaction_toggle"),
            {"kind": "report", "object_id": report.pk, "value": "1"},
        ).json()
        self.assertEqual(data["likes"], 1)

    def test_my_reports_shows_pending_approved_and_rejected(self):
        self.client.force_login(self.user)
        now = timezone.now()
        Report.objects.create(author=self.user, title="گزارش در انتظار", body="متن", status=ReportStatus.PENDING)
        Report.objects.create(
            author=self.user,
            title="گزارش تاییدشده",
            body="متن",
            status=ReportStatus.APPROVED,
            approved_at=now,
        )
        Report.objects.create(author=self.user, title="گزارش ردشده", body="متن", status=ReportStatus.REJECTED)

        response = self.client.get(reverse("interactive:my_reports"))
        self.assertContains(response, "گزارش در انتظار")
        self.assertContains(response, "گزارش تاییدشده")
        self.assertContains(response, "گزارش ردشده")
        self.assertContains(response, "در انتظار بررسی")
        self.assertContains(response, "تایید شده")
        self.assertContains(response, "رد شده")

        self.client.logout()
        response = self.client.get(reverse("interactive:my_reports"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:auth"), response.url)

    def test_interactive_list_uses_same_pagination_as_home(self):
        now = timezone.now()
        reports = [
            Report(
                author=self.user,
                title=f"گزارش شماره {i}",
                body="متن",
                status=ReportStatus.APPROVED,
                approved_at=now,
            )
            for i in range(1, 26)
        ]
        Report.objects.bulk_create(reports)

        response = self.client.get(reverse("interactive:list"))
        self.assertEqual(len(response.context["page_obj"].object_list), 24)
        self.assertContains(response, "class=\"pagination")
        self.assertContains(response, "class=\"pg-btn pg-active\"")
        self.assertContains(response, "page=2")

        response = self.client.get(reverse("interactive:list"), {"page": 2})
        self.assertEqual(len(response.context["page_obj"].object_list), 1)

    def test_report_views_increment_once_per_session_and_show_in_list(self):
        report = Report.objects.create(
            author=self.user,
            title="گزارش بازدید",
            body="متن",
            status=ReportStatus.APPROVED,
            approved_at=timezone.now(),
        )
        response = self.client.get(report.get_absolute_url())
        self.assertContains(response, "بازدید: 1")
        self.client.get(report.get_absolute_url())
        report.refresh_from_db()
        self.assertEqual(report.views, 1)

        listing = self.client.get(reverse("interactive:list"))
        self.assertContains(listing, "گزارش بازدید")
        self.assertContains(listing, "1 بازدید")

    def test_deleting_report_removes_uploaded_image(self):
        report = Report.objects.create(
            author=self.user,
            title="گزارش دارای تصویر",
            body="متن",
            status=ReportStatus.PENDING,
        )
        report.image.save("report-image.jpg", make_image(), save=True)
        image_path = report.image.path
        self.assertTrue(os.path.exists(image_path))
        with self.captureOnCommitCallbacks(execute=True):
            report.delete()
        self.assertFalse(os.path.exists(image_path))

    def test_superuser_admin_has_jalali_date_fields_and_views_editable(self):
        admin_user = User.objects.create_superuser(
            username="09350000001", password="AdminPass1", first_name="مدیر", last_name="ارشد"
        )
        report = Report.objects.create(author=self.user, title="گزارش ادمین", body="متن")
        self.client.force_login(admin_user)

        report_html = self.client.get(
            reverse("admin:interactive_report_change", args=[report.pk])
        ).content.decode()
        self.assertIn('name="created_at"', report_html)
        self.assertIn('name="views"', report_html)
        self.assertIn("jalali_date_new", report_html)

        comment_html = self.client.get(reverse("admin:interactive_comment_add")).content.decode()
        self.assertIn('name="created_at"', comment_html)

        reaction_html = self.client.get(reverse("admin:interactive_reaction_add")).content.decode()
        self.assertIn('name="created_at"', reaction_html)

    def test_groups_from_migration_have_approve_permission(self):
        interactive_group = Group.objects.get(name="مدیر تعاملی")
        general_group = Group.objects.get(name="مدیر کل")
        self.assertTrue(interactive_group.permissions.filter(codename="approve_reports").exists())
        self.assertTrue(general_group.permissions.filter(codename="approve_reports").exists())

    def test_staff_without_permission_cannot_review_reports(self):
        staff = User.objects.create_user(
            username="staffwriter", password="StrongPass123", first_name="ن", last_name="و", is_staff=True
        )
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:interactive_report_changelist"))
        self.assertEqual(response.status_code, 403)

    def test_anonymous_cannot_open_report_form(self):
        response = self.client.get(reverse("interactive:report_create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:auth"), response.url)
