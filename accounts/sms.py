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


# Placeholder value used in docker-compose.dev.yml until a real Amoot token is set.
AMOOT_DEV_TOKENS = {"", "developmod", "develop", "dev", "test"}


class AmootSMSBackend:
    """Amoot SMS backend (portal.amootsms.com).

    Uses SendQuickOTP for OTP delivery. Requires an approved OTP pattern
    (with a ``code`` variable) configured in the Amoot panel.

    When AMOOT_API_TOKEN is empty or a placeholder (e.g. "developmod"),
    the backend behaves like ConsoleSMSBackend (logs only, no real SMS).
    This keeps development and tests working without a real token.

    Settings:
      AMOOT_API_TOKEN: REST token from the Amoot panel
      AMOOT_SENDER: sender line for normal SMS (optional)
    """

    API_BASE = "https://portal.amootsms.com/rest"

    def __init__(self):
        self.token = (getattr(settings, "AMOOT_API_TOKEN", "") or "").strip()
        self.sender = getattr(settings, "AMOOT_SENDER", "Public") or "Public"
        self.dev_mode = self.token in AMOOT_DEV_TOKENS

    def _dev_log(self, phone, message):
        logger.warning("[SMS amoot-dev] to %s: %s", phone, message)
        print(f"[SMS amoot-dev] to {phone}: {message}")
        return True

    def _call(self, method, data):
        if not self.token or self.token in AMOOT_DEV_TOKENS:
            raise RuntimeError("AMOOT_API_TOKEN در تنظیمات وارد نشده است.")
        url = f"{self.API_BASE}/{method}"
        body = urllib.parse.urlencode(data).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": self.token,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            logger.exception("Amoot SMS sending failed")
            raise RuntimeError("ارسال پیامک با خطا روبه‌رو شد.") from exc
        status = payload.get("Status")
        if status != "Success":
            message = payload.get("StatusText") or "خطای نامشخص"
            logger.error("Amoot SMS provider error: %s", payload)
            raise RuntimeError(f"ارسال پیامک ناموفق بود: {message}")
        return payload

    def send(self, phone, message):
        if self.dev_mode:
            return self._dev_log(phone, message)
        data = {
            "SendDateTime": "0",
            "SMSMessageText": message,
            "LineNumber": self.sender,
            "Mobiles": phone,
        }
        self._call("SendSimple", data)
        return True

    def send_otp(self, phone, code):
        if self.dev_mode:
            return self._dev_log(phone, f"کد تایید بافق فردا: {code}")
        data = {
            "Mobile": phone,
            "CodeLength": 6,
            "OptionalCode": code,
        }
        self._call("SendQuickOTP", data)
        return True
