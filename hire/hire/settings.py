import os
from pathlib import Path
from .configuration import env_value

BASE_DIR = Path(__file__).resolve().parent.parent


def _read_env_value(name):
    value = os.environ.get(name)
    if value:
        return value

    env_path = BASE_DIR.parent / ".env"
    if not env_path.exists():
        return ""

    for line in env_path.read_text(encoding="utf-8").splitlines():
        key, separator, env_value = line.partition("=")
        if separator and key.strip() == name:
            return env_value.strip().strip('"').strip("'")

    return ""


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-%1&tqwo*@-x)r-tlzz*eis620i4#326$4=hdli0o37v)5%0jg!"

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = []


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "home",
    "accounts",
    "jobs",
    "messaging",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "hire.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "messaging.context_processors.unread_messages",
            ],
        },
    },
]

WSGI_APPLICATION = "hire.wsgi.application"


# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/

STATIC_URL = "static/"

LOGIN_URL = "accounts.login"
LOGIN_REDIRECT_URL = "home.index"
LOGOUT_REDIRECT_URL = "home.index"
GEOAPIFY_KEY = _read_env_value("GEOAPIFY_KEY")

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Outgoing email (recruiter outreach). Without EMAIL_HOST, emails print to the
# runserver console instead of being delivered. Set these in .env or the
# environment to send real mail over SMTP.
_ENV_FILE = BASE_DIR.parent / ".env"
EMAIL_HOST = env_value(_ENV_FILE, "EMAIL_HOST")
EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend" if EMAIL_HOST
    else "django.core.mail.backends.console.EmailBackend"
)
EMAIL_PORT = int(env_value(_ENV_FILE, "EMAIL_PORT", default="587"))
EMAIL_HOST_USER = env_value(_ENV_FILE, "EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env_value(_ENV_FILE, "EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = env_value(_ENV_FILE, "EMAIL_USE_TLS", default="true").lower() in ("1", "true", "yes")
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env_value(_ENV_FILE, "DEFAULT_FROM_EMAIL", default="4hire <no-reply@4hire.local>")
