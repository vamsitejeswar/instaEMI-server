# Development-specific settings

from .base import *
from dotenv import load_dotenv
import os
from azure.identity import DefaultAzureCredential
from celery.schedules import crontab

load_dotenv()

# DEBUG = True
DEBUG = True
# ALLOWED_HOSTS = ['*']
# Split the ALLOWED_HOSTS environment variable into a list
# ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '').split(',')
# ALLOWED_HOSTS = ['*']
ALLOWED_HOSTS = ["*"]
# SECRET_KEY = os.getenv('SECRET_KEY')


CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
]

CORS_ALLOW_CREDENTIALS = True

# AZURE_POSTGRESQL_CONNECTIONSTRING

# CONNECTION = os.environ['AZURE_POSTGRESQL_CONNECTIONSTRING']
# CONNECTION_STR = {pair.split('=')[0]:pair.split('=')[1] for pair in CONNECTION.split(' ')}

# DATABASES = {
#     "default": {
#         "ENGINE": "django.db.backends.postgresql",
#         "NAME": CONNECTION_STR['dbname'],
#         "HOST": CONNECTION_STR['host'],
#         "USER": CONNECTION_STR['user'],
#         "PASSWORD": CONNECTION_STR['password'],
#     }
# }

# CONNECTION = os.environ["AZURE_POSTGRESQL_CONNECTIONSTRING"]
# CONNECTION_STR = {
#     pair.split("=")[0]: pair.split("=")[1] for pair in CONNECTION.split(" ")
# }

# DATABASES = {
#     "default": {
#         "ENGINE": "django.db.backends.postgresql",
#         "NAME": CONNECTION_STR["dbname"],
#         "HOST": CONNECTION_STR["host"],
#         "USER": CONNECTION_STR["user"],
#         "PASSWORD": CONNECTION_STR["password"],
#     }
# }

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST'),
        'PORT': os.environ.get('DB_PORT'),
    }
}

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")
REDIS_URL = os.getenv("REDIS_URL", f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/0")

# Cache Configuration
# Cache Configuration
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "PASSWORD": REDIS_PASSWORD,
        },
    }
}



# CACHES = {
#     "default": {
#         "BACKEND": "django.core.cache.backends.db.DatabaseCache",
#         "LOCATION": "password_cache_table",  # Name of the database table for caching
#     }
# }



SMS_USERNAME = os.getenv("SMS_USERNAME")
SMS_PASSWORD = os.getenv("SMS_PASSWORD")
SMS_FROM = os.getenv("SMS_FROM")
SMS_TEMPLATE_ID = os.getenv("SMS_TEMPLATE_ID")



# Celery configuration
# CELERY_BROKER_URL = REDIS_URL
# CELERY_RESULT_BACKEND = REDIS_URL
# CELERY_ACCEPT_CONTENT = ["json"]
# CELERY_TASK_SERIALIZER = "json"
# CELERY_RESULT_SERIALIZER = "json"
# CELERY_RESULT_EXTENDED = True
# CELERY_RESULT_EXPIRES = 3600  # Results expire after 1 hour
# CELERY_TASK_TIME_LIMIT = 3600  # 1 hour hard limit
# CELERY_TASK_SOFT_TIME_LIMIT = 3000  # 50 minutes soft limit
# CELERY_WORKER_PREFETCH_MULTIPLIER = 1  # Process one task at a time
# CELERY_WORKER_MAX_TASKS_PER_CHILD = 3  # Restart worker after 50 tasks to prevent memory leaks
# CELERY_WORKER_CONCURRENCY = 1  # Adjust based on CPU cores (2-4 recommended)
# CELERY_TASK_ACKS_LATE = True  # Acknowledge task after completion
# CELERY_WORKER_DISABLE_RATE_LIMITS = False
# # CELERY_REDIS_BACKEND_USE_SSL = {"ssl_cert_reqs": ssl.CERT_NONE}
# # CELERY_BROKER_USE_SSL = {"ssl_cert_reqs": ssl.CERT_NONE}

# CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
# CELERY_BROKER_CONNECTION_RETRY = True
# CELERY_BROKER_CONNECTION_MAX_RETRIES = 10
# CELERY_WORKER_SEND_TASK_EVENTS = True
# CELERY_TASK_SEND_SENT_EVENT = True
# CELERY_WORKER_POOL_RESTARTS = True


# # Task tracking
# CELERY_TASK_TRACK_STARTED = True

# # Retry configuration
# CELERY_TASK_REJECT_ON_WORKER_LOST = True
# CELERY_TASK_ACKS_ON_FAILURE_OR_TIMEOUT = True


# # Celery Configuration
# CELERY_BEAT_SCHEDULE = {
#     'cleanup-stuck-document-processing': {
#         'task': 'apps.document_processing.tasks.cleanup_stuck_processing',
#         'schedule': crontab(minute='*/30'),  # Every 30 minutes
#     },
#     # Retry failed documents every hour
#     'retry-failed-documents': {
#         'task': 'apps.document_processing.tasks.retry_failed_documents',
#         'schedule': crontab(minute=0, hour='*/1'),  # Every hour
#     },
# }


# # IMPORTANT: Set to False for production async processing
# CELERY_TASK_ALWAYS_EAGER = False  # Set to True only for debugging
# CELERY_TASK_EAGER_PROPAGATES = False

# # Task Routes - separate queues for different priorities
# CELERY_TASK_ROUTES = {
#     'apps.document_processing.tasks.extract_customer_document_data': {
#         'queue': 'document_processing'
#     },
#     'apps.document_processing.tasks.validate_extracted_fields': {
#         'queue': 'validation'
#     },
#     'apps.document_processing.tasks.cleanup_stuck_processing': {
#         'queue': 'maintenance'
#     },
#     'apps.document_processing.tasks.retry_failed_documents': {
#         'queue': 'maintenance'
#     },
# }

# # Important: Add this to ensure tasks are discovered
# CELERY_IMPORTS = (
#     'apps.document_processing.tasks',
# )

# # Queue configuration
# CELERY_TASK_DEFAULT_QUEUE = 'default'
# CELERY_TASK_QUEUES = {
#     'default': {
#         'exchange': 'default',
#         'routing_key': 'default',
#     },
#     'document_processing': {
#         'exchange': 'document_processing',
#         'routing_key': 'document_processing',
#     },
#     'validation': { 
#         'exchange': 'validation',
#         'routing_key': 'validation',
#     },
#     'maintenance': {
#         'exchange': 'maintenance',
#         'routing_key': 'maintenance',
#     },
# }


CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_RESULT_EXTENDED = True
CELERY_RESULT_EXPIRES = 3600  # Results expire after 1 hour
CELERY_TASK_TIME_LIMIT = 3600  # 1 hour hard limit
CELERY_TASK_SOFT_TIME_LIMIT = 3000  # 50 minutes soft limit
CELERY_WORKER_PREFETCH_MULTIPLIER = 1  # Process one task at a time
CELERY_WORKER_MAX_TASKS_PER_CHILD = 3  # Restart worker after 50 tasks to prevent memory leaks
CELERY_WORKER_CONCURRENCY = 1  # Adjust based on CPU cores (2-4 recommended)
CELERY_TASK_ACKS_LATE = True  # Acknowledge task after completion
CELERY_WORKER_DISABLE_RATE_LIMITS = False
# CELERY_REDIS_BACKEND_USE_SSL = {"ssl_cert_reqs": ssl.CERT_NONE}
# CELERY_BROKER_USE_SSL = {"ssl_cert_reqs": ssl.CERT_NONE}
 
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BROKER_CONNECTION_RETRY = True
CELERY_BROKER_CONNECTION_MAX_RETRIES = 10
CELERY_WORKER_SEND_TASK_EVENTS = True
CELERY_TASK_SEND_SENT_EVENT = True
CELERY_WORKER_POOL_RESTARTS = True


# Task tracking
CELERY_TASK_TRACK_STARTED = True
 
# Retry configuration
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_TASK_ACKS_ON_FAILURE_OR_TIMEOUT = True

# Celery Beat Schedule
CELERY_BEAT_SCHEDULE = {
    'cleanup-stuck-document-processing': {
        'task': 'apps.document_processing.tasks.cleanup_stuck_processing',
        'schedule': crontab(minute='*/30'),  # Every 30 minutes
    },
    'retry-failed-documents': {
        'task': 'apps.document_processing.tasks.retry_failed_documents',
        'schedule': crontab(minute=0, hour='*/1'),  # Every hour
    },
}

# Ensure async processing in production
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_EAGER_PROPAGATES = False

# Task Routes - separate queues for different priorities
CELERY_TASK_ROUTES = {
    'apps.document_processing.tasks.extract_customer_document_data': {
        'queue': 'document_processing'
    },
    'apps.document_processing.tasks.extract_fields_with_ai_task': {
        'queue': 'ai'  # Added route for AI task
    },
    'apps.document_processing.tasks.validate_extracted_fields': {
        'queue': 'validation'
    },
    'apps.document_processing.tasks.cleanup_stuck_processing': {
        'queue': 'maintenance'
    },
    'apps.document_processing.tasks.retry_failed_documents': {
        'queue': 'maintenance'
    },
}

# Ensure tasks are discovered
CELERY_IMPORTS = (
    'apps.document_processing.tasks',
)

# Queue configuration
CELERY_TASK_DEFAULT_QUEUE = 'default'
CELERY_TASK_QUEUES = {
    'default': {
        'exchange': 'default',
        'routing_key': 'default',
    },
    'document_processing': {
        'exchange': 'document_processing',
        'routing_key': 'document_processing',
    },
    'ai': {  # Added queue for AI task
        'exchange': 'ai',
        'routing_key': 'ai',
    },
    'validation': {
        'exchange': 'validation',
        'routing_key': 'validation',
    },
    'maintenance': {
        'exchange': 'maintenance',
        'routing_key': 'maintenance',
    },
}


# smtp credentials

# EMAIL_BACKEND = os.getenv('EMAIL_BACKEND')
# EMAIL_HOST = os.getenv('EMAIL_HOST')
# EMAIL_PORT = os.getenv('EMAIL_PORT')
# DB_PASSWORD = os.getenv('DB_PASSWORD')
# EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS')
# EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
# EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')
# DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL')


EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'  # Example: Gmail SMTP server
EMAIL_PORT = 587  # Common port for SMTP with TLS
EMAIL_USE_TLS = True  # Use TLS for secure connection
EMAIL_HOST_USER = 'daramprakashkumar587@gmail.com'  # Your email address
EMAIL_HOST_PASSWORD = 'hyos fhti mehi fkgq'  # Your app-specific password or email password
# DEFAULT_FROM_EMAIL = 'your-email@gmail.com'  # Default sender email address


STATIC_URL = "static/"
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
# MEDIA_URL = 'media/'
# MEDIA_ROOT = os.path.join(BASE_DIR,'media')
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"


AZURE_SAS_TOKEN = os.getenv("AZURE_SAS_TOKEN")
AZURE_CONNECTION_STRING = os.getenv("AZURE_CONNECTION_STRING")

# Azure Storage Settings using Connection String
AZURE_ACCOUNT_NAME = os.getenv("AZURE_ACCOUNT_NAME")
AZURE_CONTAINER_NAME = os.getenv("AZURE_CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")


STORAGES = {
    "default": {
        "BACKEND": "storages.backends.azure_storage.AzureStorage",
        "OPTIONS": {
            "token_credential": DefaultAzureCredential(),
            "account_name": AZURE_ACCOUNT_NAME,
            "azure_container": AZURE_CONTAINER_NAME,
            "account_key": ACCOUNT_KEY,
        },
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}


DEFAULT_FILE_STORAGE = "storages.backends.azure_storage.AzureStorage"

MEDIA_URL = (
    f"https://{AZURE_ACCOUNT_NAME}.blob.core.windows.net/{AZURE_CONTAINER_NAME}/"
)
MEDIA_ROOT = ""


# AES Encryption Key
SECRET_KEY_AES = os.getenv("SECRET_KEY_AES")