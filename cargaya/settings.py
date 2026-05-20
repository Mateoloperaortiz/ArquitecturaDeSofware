"""Configuracion de Django para CargaYA."""

import os
import sys
from pathlib import Path

from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def build_database_config():
    engine = os.getenv("DB_ENGINE", "sqlite").strip().lower()
    if engine in {"postgres", "postgresql"}:
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "cargaya"),
            "USER": os.getenv("DB_USER", "cargaya"),
            "PASSWORD": os.getenv("DB_PASSWORD", "cargaya"),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    return {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }

SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "django-insecure-cargaya-dev-key-no-usar-en-produccion",
)
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "*")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")
APP_ENV = os.getenv("APP_ENV", "development")
APP_VERSION = os.getenv("APP_VERSION", "2026.2")
DEPLOYMENT_TARGET = os.getenv("DEPLOYMENT_TARGET", "local")

if not DEBUG and (SECRET_KEY.startswith("django-insecure-") or SECRET_KEY in {"", "change-me"}):
    import warnings

    warnings.warn(
        "DJANGO_SECRET_KEY no fue configurado para producción. "
        "Genere uno con: python -c \"import secrets;print(secrets.token_urlsafe(64))\"",
        stacklevel=1,
    )

if not DEBUG and ALLOWED_HOSTS == ["*"]:
    import warnings

    warnings.warn(
        "DJANGO_ALLOWED_HOSTS=* en producción es inseguro. Restrinja a la IP/dominio de la EC2.",
        stacklevel=1,
    )

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "usuarios",
    "reservas",
    "operacion",
    "pagos",
    "api",
    "shared",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "cargaya.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "cargaya.wsgi.application"
ASGI_APPLICATION = "cargaya.asgi.application"

DATABASES = {"default": build_database_config()}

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

LANGUAGE_CODE = "es-co"
LANGUAGES = [
    ("es-co", "Español (Colombia)"),
    ("en", "English"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True
LANGUAGE_COOKIE_NAME = "cargaya_language"

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "usuarios.Usuario"

REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
}

RESERVA_GRACIA_MINUTOS = int(os.getenv("RESERVA_GRACIA_MINUTOS", "10"))
IDLE_TOLERANCIA_MINUTOS = int(os.getenv("IDLE_TOLERANCIA_MINUTOS", "5"))
TARIFA_KWH = os.getenv("TARIFA_KWH", "1200")
TARIFA_IDLE_POR_MINUTO = os.getenv("TARIFA_IDLE_POR_MINUTO", "250")
PENALIDAD_NO_SHOW = os.getenv("PENALIDAD_NO_SHOW", "12000")
UMBRAL_BLOQUEO_NO_SHOW = int(os.getenv("UMBRAL_BLOQUEO_NO_SHOW", "3"))
PAYMENT_BACKEND = os.getenv("PAYMENT_BACKEND", "MOCK").upper()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", REDIS_URL)
RUNNING_TESTS = "test" in sys.argv

CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", RUNNING_TESTS)
CELERY_TASK_EAGER_PROPAGATES = env_bool("CELERY_TASK_EAGER_PROPAGATES", False)
CELERY_BROKER_CONNECTION_TIMEOUT = float(os.getenv("CELERY_BROKER_CONNECTION_TIMEOUT", "1.0"))
CELERY_BROKER_CONNECTION_RETRY = env_bool("CELERY_BROKER_CONNECTION_RETRY", False)
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = env_bool("CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP", False)
CELERY_REDIS_SOCKET_CONNECT_TIMEOUT = float(os.getenv("CELERY_REDIS_SOCKET_CONNECT_TIMEOUT", "1.0"))
CELERY_REDIS_SOCKET_TIMEOUT = float(os.getenv("CELERY_REDIS_SOCKET_TIMEOUT", "1.0"))
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    "procesar-no-show": {
        "task": "shared.tasks.process_no_show_reservations",
        "schedule": crontab(minute="*/5"),
    },
    "warming-integraciones": {
        "task": "shared.tasks.warm_external_integrations_cache",
        "schedule": crontab(minute="*/15"),
    },
    "reporte-operativo": {
        "task": "shared.tasks.generate_operational_report",
        "schedule": crontab(minute=0, hour="*/2"),
    },
}

SERVICE_PROXY_ENABLED = env_bool("SERVICE_PROXY_ENABLED", False)
if RUNNING_TESTS:
    # Tests must exercise the in-process handlers against Django's test DB
    # instead of forwarding requests to live microservice containers.
    SERVICE_PROXY_ENABLED = False
INTERNAL_SERVICE_TIMEOUT = float(os.getenv("INTERNAL_SERVICE_TIMEOUT", "3.0"))
RESERVAS_SERVICE_URL = os.getenv("RESERVAS_SERVICE_URL", "http://reservas-service:5001")
OPERACION_SERVICE_URL = os.getenv("OPERACION_SERVICE_URL", "http://operacion-service:5002")
PAGOS_SERVICE_URL = os.getenv("PAGOS_SERVICE_URL", "http://pagos-service:5003")
INTEGRACIONES_SERVICE_URL = os.getenv("INTEGRACIONES_SERVICE_URL", "http://integraciones-service:5004")
USUARIOS_SERVICE_URL = os.getenv("USUARIOS_SERVICE_URL", "http://usuarios-service:5005")
SERVICE_HEALTH_TIMEOUT = float(os.getenv("SERVICE_HEALTH_TIMEOUT", "1.5"))

JWT_SECRET = os.getenv("JWT_SECRET", "django-insecure-jwt-dev")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TTL_MINUTES = int(os.getenv("JWT_ACCESS_TTL_MINUTES", "60"))
JWT_REFRESH_TTL_DAYS = int(os.getenv("JWT_REFRESH_TTL_DAYS", "7"))

ALLY_BASE_URL = os.getenv("ALLY_BASE_URL", "")
ALLY_TIMEOUT = float(os.getenv("ALLY_TIMEOUT", "2.5"))
ALLY_CACHE_TTL = int(os.getenv("ALLY_CACHE_TTL", "300"))

OPEN_CHARGE_MAP_BASE_URL = os.getenv("OPEN_CHARGE_MAP_BASE_URL", "https://api.openchargemap.io/v3/poi/")
OPEN_CHARGE_MAP_API_KEY = os.getenv("OPEN_CHARGE_MAP_API_KEY", "")
OPEN_CHARGE_MAP_TIMEOUT = float(os.getenv("OPEN_CHARGE_MAP_TIMEOUT", "2.5"))
OPEN_CHARGE_MAP_CACHE_TTL = int(os.getenv("OPEN_CHARGE_MAP_CACHE_TTL", "600"))
OCM_SYNC_DISTANCE_KM = int(os.getenv("OCM_SYNC_DISTANCE_KM", "10"))
OCM_SYNC_MAX_RESULTS = int(os.getenv("OCM_SYNC_MAX_RESULTS", "15"))

MAP_DEFAULT_LAT = float(os.getenv("MAP_DEFAULT_LAT", "6.244203"))
MAP_DEFAULT_LNG = float(os.getenv("MAP_DEFAULT_LNG", "-75.581215"))
MAP_DEFAULT_ZOOM = int(os.getenv("MAP_DEFAULT_ZOOM", "12"))
