from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import PhoneOTP
from .utils import normalize_phone

User = get_user_model()

PHONE = "09121234567"


class AccountFlowTests(TestCase):
    databases = {"default", "old"}

    def test_normalize_phone(self):
        self.assertEqual(normalize_phone("۰۹۱۲ ۱۲۳ ۴۵۶۷"), PHONE)
        self.assertEqual(normalize_phone("+989121234567"), PHONE)
        self.assertEqual(normalize_phone("9121234567"), PHONE)
        self.assertEqual(normalize_phone("12345"), "")

    def test_signup_flow(self):
        response = self.client.post(reverse("accounts:auth"), {"action": "phone", "phone": PHONE})
        self.assertRedirects(response, reverse("accounts:verify"))
        otp = PhoneOTP.objects.filter(phone=PHONE).latest("created_at")
        self.assertEqual(len(otp.code), 6)
        self.assertFalse(otp.is_expired)
        self.assertGreater(otp.expires_at, timezone.now() + timedelta(minutes=9))

        # Wrong code
        response = self.client.post(reverse("accounts:verify"), {"action": "verify", "code": "000000" if otp.code != "000000" else "111111"})
        self.assertContains(response, "کد تایید درست نیست")

        # Right code
        response = self.client.post(reverse("accounts:verify"), {"action": "verify", "code": otp.code})
        self.assertRedirects(response, reverse("accounts:register"))
        otp.refresh_from_db()
        self.assertTrue(otp.used)

        # Names are mandatory
        response = self.client.post(reverse("accounts:register"), {
            "first_name": "", "last_name": "", "password1": "StrongPass123", "password2": "StrongPass123",
        })
        self.assertContains(response, "وارد کردن نام و نام خانوادگی اجباری است")

        response = self.client.post(reverse("accounts:register"), {
            "first_name": "علی", "last_name": "رضایی", "password1": "StrongPass123", "password2": "StrongPass123",
        })
        self.assertRedirects(response, reverse("home:home"), fetch_redirect_response=False)
        user = User.objects.get(username=PHONE)
        self.assertEqual(user.first_name, "علی")
        self.assertEqual(user.last_name, "رضایی")
        self.assertTrue(user.check_password("StrongPass123"))

        # Logged in after signup
        self.assertIn("_auth_user_id", self.client.session)

    def test_existing_user_password_login(self):
        User.objects.create_user(username=PHONE, password="StrongPass123", first_name="علی", last_name="رضایی")

        response = self.client.post(reverse("accounts:auth"), {"action": "phone", "phone": PHONE})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ورود با رمز عبور")
        self.assertEqual(PhoneOTP.objects.filter(phone=PHONE).count(), 0)

        response = self.client.post(reverse("accounts:auth"), {"action": "password", "phone": PHONE, "password": "wrong"})
        self.assertContains(response, "رمز عبور درست نیست")

        response = self.client.post(reverse("accounts:auth"), {"action": "password", "phone": PHONE, "password": "StrongPass123"})
        self.assertRedirects(response, reverse("home:home"), fetch_redirect_response=False)

    def test_resend_cooldown_and_expiry(self):
        self.client.post(reverse("accounts:auth"), {"action": "phone", "phone": PHONE})
        otp = PhoneOTP.objects.filter(phone=PHONE).latest("created_at")

        response = self.client.post(reverse("accounts:verify"), {"action": "resend"})
        self.assertContains(response, "ثانیه صبر کنید")
        self.assertEqual(PhoneOTP.objects.filter(phone=PHONE).count(), 1)

        # After one minute resend is allowed
        PhoneOTP.objects.filter(pk=otp.pk).update(created_at=timezone.now() - timedelta(seconds=61))
        response = self.client.post(reverse("accounts:verify"), {"action": "resend"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PhoneOTP.objects.filter(phone=PHONE).count(), 2)

        latest = PhoneOTP.objects.filter(phone=PHONE).latest("created_at")
        PhoneOTP.objects.filter(pk=latest.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.client.post(reverse("accounts:verify"), {"action": "verify", "code": latest.code})
        self.assertContains(response, "زمان کد تایید تمام شده است")

    def test_simple_password_rules(self):
        self.client.post(reverse("accounts:auth"), {"action": "phone", "phone": PHONE})
        otp = PhoneOTP.objects.filter(phone=PHONE).latest("created_at")
        self.client.post(reverse("accounts:verify"), {"action": "verify", "code": otp.code})

        def try_register(password):
            return self.client.post(reverse("accounts:register"), {
                "first_name": "علی",
                "last_name": "رضایی",
                "password1": password,
                "password2": password,
            })

        # Common password is accepted when it has letters and numbers.
        response = try_register("Password123")
        self.assertRedirects(response, reverse("home:home"), fetch_redirect_response=False)
        self.assertTrue(User.objects.get(username=PHONE).check_password("Password123"))

    def test_password_allows_symbols_and_rejects_non_english(self):
        self.client.post(reverse("accounts:auth"), {"action": "phone", "phone": PHONE})
        otp = PhoneOTP.objects.filter(phone=PHONE).latest("created_at")
        self.client.post(reverse("accounts:verify"), {"action": "verify", "code": otp.code})

        response = self.client.post(reverse("accounts:register"), {
            "first_name": "علی", "last_name": "رضایی", "password1": "12345678", "password2": "12345678",
        })
        self.assertContains(response, "هم حرف و هم عدد")

        response = self.client.post(reverse("accounts:register"), {
            "first_name": "علی", "last_name": "رضایی", "password1": "Pass1234ش", "password2": "Pass1234ش",
        })
        self.assertContains(response, "فقط می‌تواند شامل حروف انگلیسی")

        response = self.client.post(reverse("accounts:register"), {
            "first_name": "علی", "last_name": "رضایی", "password1": "Pass1234!", "password2": "Pass1234!",
        })
        self.assertRedirects(response, reverse("home:home"), fetch_redirect_response=False)
        self.assertTrue(User.objects.get(username=PHONE).check_password("Pass1234!"))

    def test_profile_change_password(self):
        user = User.objects.create_user(username=PHONE, password="OldPass123", first_name="علی", last_name="رضایی")
        self.client.force_login(user)

        response = self.client.get(reverse("accounts:profile"))
        self.assertContains(response, "تغییر رمز عبور")

        response = self.client.post(reverse("accounts:profile"), {
            "action": "change_password",
            "current_password": "wrong",
            "password1": "NewPass1!",
            "password2": "NewPass1!",
        })
        self.assertContains(response, "رمز عبور فعلی درست نیست")

        response = self.client.post(reverse("accounts:profile"), {
            "action": "change_password",
            "current_password": "OldPass123",
            "password1": "NewPass1@",
            "password2": "NewPass1@",
        })
        self.assertRedirects(response, reverse("accounts:profile"))
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewPass1@"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_superuser_can_change_any_user_password_in_admin(self):
        admin_user = User.objects.create_superuser(
            username="09350000000", password="AdminPass1", first_name="مدیر", last_name="ارشد"
        )
        target = User.objects.create_user(username=PHONE, password="OldPass123", first_name="علی", last_name="رضایی")
        self.client.force_login(admin_user)

        url = reverse("admin:auth_user_password_change", args=[target.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        response = self.client.post(url, {"password1": "Changed1!", "password2": "Changed1!"})
        self.assertEqual(response.status_code, 302)
        target.refresh_from_db()
        self.assertTrue(target.check_password("Changed1!"))

    def test_profile_logout_and_logged_out_pages(self):
        user = User.objects.create_user(username=PHONE, password="Password123", first_name="علی", last_name="رضایی")
        self.client.force_login(user)

        response = self.client.get(reverse("accounts:profile"))
        self.assertContains(response, "اطلاعات حساب من")
        self.assertContains(response, "علی رضایی")
        self.assertContains(response, "خروج از حساب کاربری")

        response = self.client.post(reverse("accounts:profile"), {"action": "logout"})
        self.assertRedirects(response, reverse("accounts:logged_out"))
        response = self.client.get(reverse("accounts:logged_out"))
        self.assertContains(response, "از حساب خود خارج شدید")

        self.client.force_login(user)
        response = self.client.get(reverse("accounts:logout"))
        self.assertContains(response, "می‌خواهید از حساب خود خارج شوید")
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("accounts:logged_out"))

    def test_force_profile_completion(self):
        user = User.objects.create_user(username=PHONE, password="StrongPass123")
        self.client.force_login(user)
        response = self.client.get(reverse("home:home"))
        self.assertRedirects(response, reverse("accounts:complete_profile"))

        response = self.client.post(reverse("accounts:complete_profile"), {"first_name": "سارا", "last_name": "احمدی"})
        self.assertRedirects(response, reverse("home:home"), fetch_redirect_response=False)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "سارا")
        self.assertEqual(user.last_name, "احمدی")
