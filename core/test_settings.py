"""Settings used only for running local tests (sqlite, no docker services)."""

from .settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "test_db.sqlite3",
    },
    "old": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "OldNews.sqlite3",
    },
}
LOGIN_URL = "accounts:auth"

MEDIA_ROOT = "/tmp/bafghfarda-test-media"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
CELERY_TASK_ALWAYS_EAGER = True
SMS_BACKEND = "accounts.sms.ConsoleSMSBackend"
