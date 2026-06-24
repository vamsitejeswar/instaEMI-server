from pathlib import Path
from datetime import timedelta
import os
from dotenv import load_dotenv

load_dotenv()
# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-7gtr!!te46ddo^y2f$nznuyjivlh7(8mmhe783=jcb=x^y6hlg"

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG =True

# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    # packages
    "storages",
    "whitenoise.runserver_nostatic",
    "corsheaders",
    "rest_framework",
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    "django_filters",
    # installed apps
    "apps.common_apis",
    "apps.authentication",
    "apps.customer",
    "apps.admins",
    "apps.process_associate",
    "apps.bank_coordinator",
    "apps.executive",
    "apps.national_sales_manager",
    "apps.credit_manager",
    "apps.regional_sales_manager",
    "apps.zonal_sales_manager",
    'apps.loan_advisor',
    'apps.cibil_integration',
    'apps.document_processing',
    'apps.smtp_handling'
]




MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
]

ROOT_URLCONF = "core.urls"

DJANGO_SETTINGS_MODULE='core.settings.development'

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            os.path.join(BASE_DIR, 'templates'),
        ],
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

ASGI_APPLICATION = "core.asgi.application"


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

# DATABASES = {
#     "default": {
#         "ENGINE": "django.db.backends.sqlite3",
#         "NAME": BASE_DIR / "db.sqlite3",
#     }
# }


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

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

AUTH_USER_MODEL = 'authentication.Customuser'

POSTGRES_EXTRA_FLAGS = ["uuid-ossp"]

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'apps.authentication.services.authentication_service.CustomUserBackend',  # Update to correct path
]

# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True

# AUTHENTICATION_BACKENDS = [
#     'django.contrib.auth.backends.ModelBackend',
#     'apps.authentication.services.authentication_services.CustomUserBackend',  
# ]

# REST_FRAMEWORK = {
#     'DEFAULT_FILTER_BACKENDS': ['django_filters.rest_framework.DjangoFilterBackend'],
#     'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
#     "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
#     'DEFAULT_AUTHENTICATION_CLASSES': (
#         'rest_framework_simplejwt.authentication.JWTAuthentication',
#     ),
# }



REST_FRAMEWORK = {
    'DEFAULT_FILTER_BACKENDS': ['django_filters.rest_framework.DjangoFilterBackend'],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',

    # 'DEFAULT_AUTHENTICATION_CLASSES': (
    #     'rest_framework_simplejwt.authentication.JWTAuthentication',
    # ),

    'DEFAULT_AUTHENTICATION_CLASSES': (
        'apps.authentication.utils.CustomJWTAuthentication',  
    ),

    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}


SECRET_KEY = os.getenv("SECRET_KEY")

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=480),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": False,
    "ALGORITHMS": ["HS256"],
    "SIGNING_KEY": SECRET_KEY,
    "VERIFYING_KEY": None,
    "AUDIENCE": None,
    "ISSUER": None,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",
    "USER_ID_FIELD": "Customuser_id",
    "USER_ID_CLAIM": "user_id",
    "USER_AUTHENTICATION_RULE": "rest_framework_simplejwt.authentication.default_user_authentication_rule",
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
    "TOKEN_TYPE_CLAIM": "token_type",
    "JTI_CLAIM": "jti",
    "SLIDING_TOKEN_REFRESH_EXP_CLAIM": "refresh_exp",
    "SLIDING_TOKEN_LIFETIME": timedelta(hours=3),
    "SLIDING_TOKEN_REFRESH_LIFETIME": timedelta(days=1),
}

# Static (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static/

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"




LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
        "db": {
            "class": "apps.admins.utils.DatabaseLogHandler",  # Keep your custom DB logger
            "level": "DEBUG",
            "formatter": "verbose",
        },
    },
    "loggers": {
        "admin": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "customer": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "executive": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "process_associate": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "bank_coordinator": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "sales_manager": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "credit_manager": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "regional_sales_manager": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "zonal_sales_manager": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "national_sales_manager": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "celery_tasks": {
            "handlers": ["db", "console"],
            "level": "DEBUG",
            "propagate": False,
        },
    },
}


EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'  # Example: Gmail SMTP server
EMAIL_PORT = 587  # Common port for SMTP with TLS
EMAIL_USE_TLS = True  # Use TLS for secure connection
EMAIL_HOST_USER = 'daramprakashkumar587@gmail.com'  # Your email address
EMAIL_HOST_PASSWORD = 'hyos fhti mehi fkgq'  # Your app-specific password or email password