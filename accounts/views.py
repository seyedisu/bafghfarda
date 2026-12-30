import re
import secrets
import time

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods

from .models import PhoneOTP, is_user_banned
from .sms import send_otp_sms
from .utils import normalize_phone, PERSIAN_DIGITS

User = get_user_model()

OTP_TTL_SECONDS = 600  # 10 minutes
RESEND_COOLDOWN_SECONDS = 60  # 1 minute
MAX_OTP_ATTEMPTS = 5
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


def validate_signup_password(password):
    """Password rule: 8+ ASCII characters with at least one letter and one digit.

    English symbols such as ! @ * are allowed; non-English characters
    (Persian, Chinese, ...) and spaces are rejected.
    """
    if len(password) < PASSWORD_MIN_LENGTH:
        return "رمز عبور باید حداقل ۸ کاراکتر باشد."
    if len(password) > PASSWORD_MAX_LENGTH:
        return "رمز عبور بیش از حد طولانی است."
    if not re.fullmatch(r"[\x21-\x7E]+", password):
        return "رمز عبور فقط می‌تواند شامل حروف انگلیسی، اعداد و کاراکترهای خاص انگلیسی باشد."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "رمز عبور باید هم حرف و هم عدد داشته باشد."
    return ""


def _safe_next(request, default):
    candidate = request.POST.get("next") or request.GET.get("next") or ""
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return candidate
    return default


def _send_new_otp(phone):
    code = f"{secrets.randbelow(1000000):06d}"
    otp = PhoneOTP.create_for_phone(phone, code, ttl_seconds=OTP_TTL_SECONDS)
    send_otp_sms(phone, code)
    return otp


def _latest_otp(phone):
    return PhoneOTP.objects.filter(phone=phone).order_by("-created_at").first()


def _resend_wait(otp):
    if not otp:
        return 0
    elapsed = (time.time() - otp.created_at.timestamp())
    return max(0, int(RESEND_COOLDOWN_SECONDS - elapsed))


def auth_view(request):
    if request.user.is_authenticated:
        return redirect(_safe_next(request, reverse("home:home")))

    step = "phone"
    phone = ""
    error = ""

    if request.method == "POST":
        action = request.POST.get("action", "phone")
        if action == "password":
            phone = normalize_phone(request.POST.get("phone", ""))
            password = request.POST.get("password", "")
            if not phone:
                step = "phone"
                error = "شماره تلفن معتبر نیست."
            else:
                user = authenticate(request, username=phone, password=password)
                if user is None:
                    step = "password"
                    error = "شماره تلفن یا رمز عبور درست نیست."
                elif is_user_banned(user):
                    step = "password"
                    error = "این اکانت مسدود شده. با پشتیبانی تماس بگیرید"
                else:
                    login(request, user)
                    return redirect(_safe_next(request, reverse("home:home")))
        else:
            phone = normalize_phone(request.POST.get("phone", ""))
            if not phone:
                error = "شماره تلفن را درست وارد کنید. مثال: ۰۹۱۲۱۲۳۴۵۶۷"
            elif User.objects.filter(username=phone, is_active=True).exists():
                step = "password"
            else:
                try:
                    _send_new_otp(phone)
                except Exception as exc:
                    error = str(exc) or "ارسال کد تایید ممکن نشد. کمی بعد دوباره امتحان کنید."
                else:
                    request.session["otp_phone"] = phone
                    return redirect(reverse("accounts:verify"))

    return render(
        request,
        "accounts/auth.html",
        {"step": step, "phone": phone, "error": error, "next": _safe_next(request, "")},
    )


def verify_view(request):
    if request.user.is_authenticated:
        return redirect(reverse("home:home"))

    phone = request.session.get("otp_phone", "")
    if not phone:
        return redirect(reverse("accounts:auth"))

    error = ""
    if request.method == "POST":
        action = request.POST.get("action", "verify")
        otp = _latest_otp(phone)

        if action == "resend":
            wait = _resend_wait(otp)
            if wait > 0:
                error = f"برای ارسال مجدد {wait} ثانیه صبر کنید."
            else:
                try:
                    _send_new_otp(phone)
                except Exception as exc:
                    error = str(exc) or "ارسال کد تایید ممکن نشد."
                else:
                    messages.success(request, "کد تایید جدید برای شما پیامک شد.")
        else:
            code = (request.POST.get("code", "") or "").translate(PERSIAN_DIGITS).strip()
            code = "".join(ch for ch in code if ch.isdigit())
            if not otp or otp.used:
                error = "کد تایید معتبر نیست. یک کد جدید بگیرید."
            elif otp.is_expired:
                error = "زمان کد تایید تمام شده است. کد جدید بگیرید."
            elif otp.attempts >= MAX_OTP_ATTEMPTS:
                error = "تعداد تلاش بیش از حد مجاز است. کد جدید بگیرید."
            else:
                otp.attempts += 1
                otp.save(update_fields=["attempts"])
                if otp.code != code:
                    error = "کد تایید درست نیست."
                else:
                    otp.used = True
                    otp.save(update_fields=["used"])
                    if User.objects.filter(username=phone, is_active=True).exists():
                        messages.success(request, "این شماره قبلاً ثبت شده است. با رمز عبور وارد شوید.")
                        return redirect(reverse("accounts:auth"))
                    request.session["verified_phone"] = phone
                    return redirect(reverse("accounts:register"))

    otp = _latest_otp(phone)
    wait = _resend_wait(otp)
    context = {
        "phone": phone,
        "error": error,
        "resend_wait": wait,
        "expires_in": max(0, int(otp.expires_at.timestamp() - time.time())) if otp and not otp.used else 0,
    }
    return render(request, "accounts/auth.html", {"step": "verify", **context})


def register_view(request):
    if request.user.is_authenticated:
        return redirect(reverse("home:home"))

    phone = request.session.get("verified_phone", "")
    if not phone:
        return redirect(reverse("accounts:auth"))
    if User.objects.filter(username=phone).exists():
        request.session.pop("verified_phone", None)
        return redirect(reverse("accounts:auth"))

    error = ""
    data = {"first_name": "", "last_name": ""}
    if request.method == "POST":
        first_name = (request.POST.get("first_name") or "").strip()
        last_name = (request.POST.get("last_name") or "").strip()
        password1 = request.POST.get("password1") or ""
        password2 = request.POST.get("password2") or ""
        data = {"first_name": first_name, "last_name": last_name}

        if not first_name or not last_name:
            error = "وارد کردن نام و نام خانوادگی اجباری است."
        elif len(first_name) > 150 or len(last_name) > 150:
            error = "نام یا نام خانوادگی بیش از حد طولانی است."
        elif not password1:
            error = "رمز عبور را وارد کنید."
        elif password1 != password2:
            error = "رمز عبور و تکرار آن یکسان نیستند."
        else:
            error = validate_signup_password(password1)
            if not error:
                user = User.objects.create_user(
                    username=phone,
                    password=password1,
                    first_name=first_name,
                    last_name=last_name,
                )
                request.session.pop("verified_phone", None)
                request.session.pop("otp_phone", None)
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                messages.success(request, "حساب شما ساخته شد. خوش آمدید!")
                return redirect(reverse("home:home"))

    return render(
        request,
        "accounts/auth.html",
        {"step": "register", "phone": phone, "error": error, "data": data},
    )


def complete_profile_view(request):
    if not request.user.is_authenticated:
        return redirect(reverse("accounts:auth"))
    if request.user.is_staff or (request.user.first_name.strip() and request.user.last_name.strip()):
        return redirect(reverse("home:home"))

    error = ""
    data = {"first_name": request.user.first_name, "last_name": request.user.last_name}
    if request.method == "POST":
        first_name = (request.POST.get("first_name") or "").strip()
        last_name = (request.POST.get("last_name") or "").strip()
        data = {"first_name": first_name, "last_name": last_name}
        if not first_name or not last_name:
            error = "وارد کردن نام و نام خانوادگی اجباری است."
        else:
            request.user.first_name = first_name[:150]
            request.user.last_name = last_name[:150]
            request.user.save(update_fields=["first_name", "last_name"])
            messages.success(request, "نام و نام خانوادگی شما ذخیره شد.")
            return redirect(_safe_next(request, reverse("home:home")))

    return render(
        request,
        "accounts/auth.html",
        {"step": "complete", "error": error, "data": data, "phone": request.user.username},
    )


def _jalali_datetime(value):
    if not value:
        return ""
    from jalali_date_new.utils import datetime2jalali
    from django.utils import timezone

    local_value = timezone.localtime(value) if timezone.is_aware(value) else value
    text = datetime2jalali(local_value).strftime("%Y/%m/%d")
    return text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


@require_http_methods(["GET", "POST"])
def profile_view(request):
    if not request.user.is_authenticated:
        next_url = request.get_full_path()
        return redirect(f"{reverse('accounts:auth')}?next={next_url}")

    from interactive.models import Comment, Report
    from interactive.permissions import (
        COMMENT_MODERATOR_GROUP,
        MODERATOR_GROUPS,
        REPORT_MODERATOR_GROUP,
        is_comment_moderator,
        is_report_moderator,
    )

    user = request.user
    error = ""
    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "toggle_group":
            from django.contrib.auth.models import Group

            group_name = (request.POST.get("group") or "").strip()
            if group_name in MODERATOR_GROUPS:
                group, _ = Group.objects.get_or_create(name=group_name)
                if user.groups.filter(pk=group.pk).exists():
                    user.groups.remove(group)
                    messages.success(request, f"از گروه «{group_name}» خارج شدید.")
                else:
                    user.groups.add(group)
                    messages.success(request, f"عضو گروه «{group_name}» شدید.")
            else:
                messages.error(request, "گروه انتخاب‌شده معتبر نیست.")
            return redirect(reverse("accounts:profile"))
        if action == "logout":
            logout(request)
            return redirect(reverse("accounts:logged_out"))
        if action == "update_name":
            first_name = (request.POST.get("first_name") or "").strip()
            last_name = (request.POST.get("last_name") or "").strip()
            if not first_name or not last_name:
                error = "وارد کردن نام و نام خانوادگی اجباری است."
            else:
                user.first_name = first_name[:150]
                user.last_name = last_name[:150]
                user.save(update_fields=["first_name", "last_name"])
                messages.success(request, "اطلاعات حساب ذخیره شد.")
                return redirect(reverse("accounts:profile"))
        if action == "change_password":
            current_password = request.POST.get("current_password") or ""
            password1 = request.POST.get("password1") or ""
            password2 = request.POST.get("password2") or ""
            if not user.check_password(current_password):
                error = "رمز عبور فعلی درست نیست."
            elif not password1:
                error = "رمز عبور جدید را وارد کنید."
            elif password1 != password2:
                error = "رمز عبور جدید و تکرار آن یکسان نیستند."
            else:
                error = validate_signup_password(password1)
                if not error:
                    user.set_password(password1)
                    user.save(update_fields=["password"])
                    update_session_auth_hash(request, user)
                    messages.success(request, "رمز عبور شما تغییر کرد.")
                    return redirect(reverse("accounts:profile"))

    is_comment_mod = is_comment_moderator(user)
    is_report_mod = is_report_moderator(user)
    context = {
        "error": error,
        "reports_count": Report.objects.filter(author=user).count(),
        "comments_count": Comment.objects.filter(user=user).count(),
        "approved_reports_count": Report.objects.filter(author=user, status="approved").count(),
        "pending_reports_count": Report.objects.filter(author=user, status="pending").count(),
        "joined_at": _jalali_datetime(user.date_joined),
        "comment_group_name": COMMENT_MODERATOR_GROUP,
        "report_group_name": REPORT_MODERATOR_GROUP,
        "is_comment_moderator": is_comment_mod,
        "is_report_moderator": is_report_mod,
        "can_access_moderation": is_comment_mod or is_report_mod,
    }
    return render(request, "accounts/profile.html", context)


@require_http_methods(["GET", "POST"])
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect(reverse("accounts:logged_out"))
    if not request.user.is_authenticated:
        return redirect(reverse("accounts:logged_out"))
    return render(request, "accounts/logout.html")


def logged_out_view(request):
    if request.user.is_authenticated:
        return redirect(reverse("home:home"))
    return render(request, "accounts/logged_out.html")


def banned_view(request):
    return render(request, "accounts/banned.html")
