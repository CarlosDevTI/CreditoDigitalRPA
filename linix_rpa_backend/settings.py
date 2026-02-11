import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env(key: str, default: str | None = None, required: bool = False) -> str | None:
    value = os.getenv(key, default)
    if required and (value is None or value == ""):
        raise RuntimeError(f"Missing required environment variable: {key}")
    return value


def env_bool(key: str, default: bool = False) -> bool:
    value = str(env(key, str(default))).strip().lower()
    return value in {"1", "true", "yes", "on"}


def env_int(key: str, default: int) -> int:
    value = env(key, str(default))
    return int(value) if value is not None else default


SECRET_KEY = env("SECRET_KEY", "unsafe-dev-key")
DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = [h.strip() for h in env("ALLOWED_HOSTS", "*").split(",") if h.strip()]

USE_LOCAL_DATABASE = env_bool("USE_LOCAL_DATABASE", False)
ENABLE_ADMIN = env_bool("ENABLE_ADMIN", False) and USE_LOCAL_DATABASE
USE_DB_TOKEN_AUTH = env_bool("USE_DB_TOKEN_AUTH", False) and USE_LOCAL_DATABASE

try:
    import drf_spectacular  # noqa: F401

    HAS_SPECTACULAR = True
except Exception:
    HAS_SPECTACULAR = False

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "rest_framework",
    "rpa",
]

if USE_LOCAL_DATABASE:
    INSTALLED_APPS.extend(
        [
            "django.contrib.auth",
            "django.contrib.sessions",
            "django.contrib.messages",
        ]
    )

if ENABLE_ADMIN:
    INSTALLED_APPS.append("django.contrib.admin")

if USE_DB_TOKEN_AUTH:
    INSTALLED_APPS.append("rest_framework.authtoken")

if HAS_SPECTACULAR:
    INSTALLED_APPS.append("drf_spectacular")

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "linix_rpa_backend.middleware.RequestIDMiddleware",
]

if USE_LOCAL_DATABASE:
    MIDDLEWARE.extend(
        [
            "django.contrib.sessions.middleware.SessionMiddleware",
            "django.contrib.auth.middleware.AuthenticationMiddleware",
            "django.contrib.messages.middleware.MessageMiddleware",
        ]
    )

ROOT_URLCONF = "linix_rpa_backend.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
            ],
        },
    },
]

if USE_LOCAL_DATABASE:
    TEMPLATES[0]["OPTIONS"]["context_processors"].extend(
        [
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
        ]
    )

WSGI_APPLICATION = "linix_rpa_backend.wsgi.application"

if USE_LOCAL_DATABASE:
    DATABASES = {
        "default": {
            "ENGINE": env("DB_ENGINE", "django.db.backends.sqlite3"),
            "NAME": env("DB_NAME", str(BASE_DIR / "db.sqlite3")),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.dummy",
        }
    }

AUTH_PASSWORD_VALIDATORS = []
if USE_LOCAL_DATABASE:
    AUTH_PASSWORD_VALIDATORS = [
        {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
        {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
        {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
        {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    ]

LANGUAGE_CODE = "es-co"
TIME_ZONE = env("TIME_ZONE", "America/Bogota")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

API_VERSION = env("API_VERSION", "v1")
API_BEARER_TOKENS = [token.strip() for token in env("API_BEARER_TOKENS", "change-me-token").split(",") if token.strip()]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        (
            "linix_rpa_backend.authentication.BearerTokenAuthentication"
            if USE_DB_TOKEN_AUTH
            else "linix_rpa_backend.authentication.EnvBearerAuthentication"
        ),
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_SCHEMA_CLASS": (
        "drf_spectacular.openapi.AutoSchema"
        if HAS_SPECTACULAR
        else "rest_framework.schemas.openapi.AutoSchema"
    ),
    "EXCEPTION_HANDLER": "linix_rpa_backend.exceptions.custom_exception_handler",
    "UNAUTHENTICATED_USER": None,
}

if HAS_SPECTACULAR:
    SPECTACULAR_SETTINGS = {
        "TITLE": "LINIX RPA Oracle API",
        "DESCRIPTION": "API para centralizar SP Oracle de desembolso LINIX para RPA.",
        "VERSION": API_VERSION,
    }

ORACLE_DRIVER = env("ORACLE_DRIVER", "auto").lower()
ORACLE_NAME = env("ORACLE_NAME", env("ORACLE_DB_NAME"))
ORACLE_USER = env("ORACLE_USER", env("ORACLE_DB_USER"), required=True)
ORACLE_PASSWORD = env("ORACLE_PASSWORD", env("ORACLE_DB_PASSWORD"), required=True)
ORACLE_HOST = env("ORACLE_HOST", env("ORACLE_DB_HOST"))
ORACLE_PORT = int(env("ORACLE_PORT", env("ORACLE_DB_PORT", "1521")))
ORACLE_DSN = env("ORACLE_DSN")
if not ORACLE_DSN and ORACLE_HOST and ORACLE_NAME:
    ORACLE_DSN = f"{ORACLE_HOST}:{ORACLE_PORT}/{ORACLE_NAME}"
ORACLE_SERVICE_NAME = env("ORACLE_SERVICE_NAME", ORACLE_NAME)
ORACLE_SID = env("ORACLE_SID")
ORACLE_ENCODING = env("ORACLE_ENCODING", env("ORACLE_DB_ENCODING", "UTF-8"))
ORACLE_USE_POOL = env_bool("ORACLE_USE_POOL", True)
ORACLE_POOL_MIN = env_int("ORACLE_POOL_MIN", 1)
ORACLE_POOL_MAX = env_int("ORACLE_POOL_MAX", 5)
ORACLE_POOL_INCREMENT = env_int("ORACLE_POOL_INCREMENT", 1)
ORACLE_POOL_TIMEOUT = env_int("ORACLE_POOL_TIMEOUT", 60)
ORACLE_CALL_TIMEOUT_MS = env_int("ORACLE_CALL_TIMEOUT_MS", 15000)
ORACLE_PROCEDURE_DOCUMENTOS = env("ORACLE_PROCEDURE_DOCUMENTOS", "SP_DOCUMENTOSOPO")
ORACLE_PROCEDURE_AHORROS = env("ORACLE_PROCEDURE_AHORROS", "SP_CTAHORRO")

DATABASES["oracle"] = {
    "ENGINE": env("ORACLE_DB_ENGINE", "django.db.backends.oracle"),
    "NAME": ORACLE_NAME or "",
    "USER": ORACLE_USER or "",
    "PASSWORD": ORACLE_PASSWORD or "",
    "HOST": ORACLE_HOST or "",
    "PORT": str(ORACLE_PORT),
    "OPTIONS": {
        "encoding": ORACLE_ENCODING,
    },
}

AUDIT_TO_DB = env_bool("AUDIT_TO_DB", False) and USE_LOCAL_DATABASE

LOG_LEVEL = env("LOG_LEVEL", "INFO")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "linix_rpa_backend.logging_config.JsonFormatter",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
        }
    },
    "root": {
        "handlers": ["console"],
        "level": LOG_LEVEL,
    },
    "loggers": {
        "django": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "rpa": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
    },
}
