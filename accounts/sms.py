import json
import logging
import urllib.parse
import urllib.request

from django.conf import settings
from django.utils.module_loading import import_string

logger = logging.getLogger(__name__)


class ConsoleSMSBackend:
    """Development backend: prints the message to the log instead of sending it."""

    def send(self, phone, message):
        logger.warning("[SMS console] to %s: %s", phone, message)
        print(f"[SMS console] to {phone}: {message}")
        return True


class KavenegarSMSBackend:
    """Kavenegar SMS backend using only the standard library.

    Settings:
      KAVENEGAR_API_KEY: API key from kavenegar.com
      KAVENEGAR_SENDER: sender line for normal SMS (optional)
      KAVENEGAR_OTP_TEMPLATE: template name for verify/lookup (optional)
    """

    def send(self, phone, message):
        api_key = getattr(settings, "KAVENEGAR_API_KEY", "")
        if not api_key:
            raise RuntimeError("KAVENEGAR_API_KEY در تنظیمات وارد نشده است.")
        sender = getattr(settings, "KAVENEGAR_SENDER", "")
        data = {"receptor": phone, "message": message}
        if sender:
            data["sender"] = sender
        return self._call(f"https://api.kavenegar.com/v1/{api_key}/sms/send.json", data)

    def send_otp(self, phone, code):
        template = getattr(settings, "KAVENEGAR_OTP_TEMPLATE", "")
        if not template:
            message = f"کد تایید بافق فردا: {code}\nاین کد تا ۱۰ دقیقه معتبر است."
            return self.send(phone, message)
        api_key = getattr(settings, "KAVENEGAR_API_KEY", "")
        if not api_key:
            raise RuntimeError("KAVENEGAR_API_KEY در تنظیمات وارد نشده است.")
        return self._call(
            f"https://api.kavenegar.com/v1/{api_key}/verify/lookup.json",
            {"receptor": phone, "token": code, "template": template},
        )

    def _call(self, url, data):
        body = urllib.parse.urlencode(data).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            logger.exception("SMS sending failed")
            raise RuntimeError("ارسال پیامک با خطا روبه‌رو شد.") from exc
        status = payload.get("return", {}).get("status")
        if status != 200:
            message = payload.get("return", {}).get("message") or "خطای نامشخص"
            logger.error("SMS provider error: %s", payload)
            raise RuntimeError(f"ارسال پیامک ناموفق بود: {message}")
        return True


def _backend():
    backend_cls = import_string(settings.SMS_BACKEND)
    return backend_cls()


def send_sms(phone, message):
    return _backend().send(phone, message)


def send_otp_sms(phone, code):
    backend = _backend()
    if hasattr(backend, "send_otp"):
        return backend.send_otp(phone, code)
    message = f"کد تایید بافق فردا: {code}\nاین کد تا ۱۰ دقیقه معتبر است."
    return backend.send(phone, message)
