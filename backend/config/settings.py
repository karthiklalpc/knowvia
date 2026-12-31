"""Django settings for the Knowvia AI-Based Personal Tutor platform."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve base backend directory and load environment variables from .env.
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def get_env_bool(key: str, default: bool = False) -> bool:
    """Convert an environment variable string into a Python boolean value."""
    value = os.getenv(key)
    if value is None:
        return default
    return value.strip().lower() in ("true", "1", "yes", "on")


def get_env_list(key: str, default: str = "") -> list[str]:
    """Split a comma-separated environment variable into a clean list of strings."""
    raw = os.getenv(key, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


# Core security and debug configuration.
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "knowvia-insecure-dev-key")
DEBUG = get_env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = get_env_list("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost")

# Installed Django, third-party, and modular Knowvia apps.
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party API & CORS packages
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    # Knowvia modular applications
    "apps.accounts",
    "apps.learning",
    "apps.students",
    "apps.portal",
]

# Request/response middleware pipeline.
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

# HTML template directories and context processors for the web portal.
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# PostgreSQL database connection configured via backend/.env.
DATABASES = {
    "default": {
        "ENGINE": os.getenv("DB_ENGINE", "django.db.backends.postgresql"),
        "NAME": os.getenv("DB_NAME", "knowvia_db"),
        "USER": os.getenv("DB_USER", "postgres"),
        "PASSWORD": os.getenv("DB_PASSWORD", ""),
        "HOST": os.getenv("DB_HOST", "127.0.0.1"),
        "PORT": os.getenv("DB_PORT", "5433"),
        "CONN_MAX_AGE": 60,
    }
}

# Password validation rules for accounts created through Django forms/admin.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 6}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

# Localization and timezone configuration (IST for CBSE curriculum context).
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

# Static assets configuration (CSS, JS, SVG graphics).
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Default primary key field type for all models.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Authentication redirect URLs for the Knowvia Admin Portal.
LOGIN_URL = "/admin-portal/login/"
LOGIN_REDIRECT_URL = "/admin-portal/dashboard/"
LOGOUT_REDIRECT_URL = "/"

# Django REST Framework configuration for React Native Web & Mobile clients.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

# CORS settings allowing future React Native / Expo web origins to call the API.
CORS_ALLOWED_ORIGINS = get_env_list(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:8081,http://127.0.0.1:8081,http://localhost:19006,http://localhost:3000",
)
CORS_ALLOW_CREDENTIALS = True

# Default seeded admin credentials reference (loaded from .env).
KNOWVIA_ADMIN_USERNAME = os.getenv("KNOWVIA_ADMIN_USERNAME", "knowvia")
KNOWVIA_ADMIN_PASSWORD = os.getenv("KNOWVIA_ADMIN_PASSWORD", "12345678")
KNOWVIA_ADMIN_EMAIL = os.getenv("KNOWVIA_ADMIN_EMAIL", "admin@knowvia.local")

# Email configuration used by the Forgot Password reset flow (console backend in local dev).
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "Knowvia Support <no-reply@knowvia.local>")

# Optional Google / Gmail OAuth Client IDs (configure in backend/.env to enable real Gmail login).
GOOGLE_OAUTH_CLIENT_ID = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "")
GOOGLE_OAUTH_WEB_CLIENT_ID = os.getenv("GOOGLE_OAUTH_WEB_CLIENT_ID", "")
GOOGLE_OAUTH_ANDROID_CLIENT_ID = os.getenv("GOOGLE_OAUTH_ANDROID_CLIENT_ID", "")
