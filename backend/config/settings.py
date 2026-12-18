import json
import logging
import os
import uuid
from contextvars import ContextVar
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv

request_id_context = ContextVar("request_id", default=None)


class SafeJsonFormatter(logging.Formatter):
    """Emit structured records without serializing arbitrary log arguments."""

    def format(self, record):
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "event": getattr(record, "event", "application_event"),
        }
        for key in ("status", "count", "error_type"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        for key in ("request_id", "run_id", "route", "method", "users_to_check", "users_checked", "users_with_alerts", "emails_sent", "items_queued", "failures"):
            value = getattr(record, key, None)
            if key == "request_id" and value is None:
                value = request_id_context.get()
            if value is not None:
                payload[key] = value
        return json.dumps(payload, separators=(",", ":"))


class RequestIDMiddleware:
    """Assign an opaque server-generated identifier to every HTTP request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = uuid.uuid4().hex
        token = request_id_context.set(request.request_id)
        try:
            response = self.get_response(request)
            response["X-Request-ID"] = request.request_id
            return response
        finally:
            request_id_context.reset(token)

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
DEBUG = os.getenv("DJANGO_DEBUG", "true").lower() == "true"
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "corsheaders",
    "tracker.apps.TrackerConfig",
]
MIDDLEWARE = [
    "config.settings.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"

database_url = os.getenv("DATABASE_URL", "sqlite:///" + str(BASE_DIR / "db.sqlite3"))
parsed = urlparse(database_url.replace("postgresql+psycopg://", "postgresql://", 1))
if parsed.scheme in ("postgres", "postgresql"):
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": parsed.path.lstrip("/"),
        "USER": parsed.username or "", "PASSWORD": parsed.password or "", "HOST": parsed.hostname or "",
        "PORT": parsed.port or 5432}}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": parsed.path}}

CORS_ALLOWED_ORIGINS = ["http://localhost:5173", "http://localhost:3000"]
REST_FRAMEWORK = {"DEFAULT_AUTHENTICATION_CLASSES": ["tracker.authentication.BearerAuthentication"],
                  "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
                  "DEFAULT_THROTTLE_RATES": {"auth": "5/min"},
                  "EXCEPTION_HANDLER": "tracker.views.api_exception_handler"}
EMAIL_HOST = os.getenv("SMTP_HOST", "")
EMAIL_PORT = int(os.getenv("SMTP_PORT", "587"))
EMAIL_HOST_USER = os.getenv("SMTP_USERNAME", "")
EMAIL_HOST_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "noreply@supplement-tracker.local")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
NOTIFICATIONS_SECRET = os.getenv("NOTIFICATIONS_SECRET", "")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"safe_json": {"()": "config.settings.SafeJsonFormatter"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "safe_json",
        }
    },
    "root": {"handlers": ["console"], "level": os.getenv("LOG_LEVEL", "INFO")},
}
