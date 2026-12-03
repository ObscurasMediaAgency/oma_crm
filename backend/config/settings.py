import os
from pathlib import Path
from typing import List, Dict

import sentry_sdk

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'change-me-in-production')

DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('true', '1', 'yes')

def _env_list(name: str, default: str = '') -> List[str]:
    return [v.strip() for v in os.environ.get(name, default).split(',') if v.strip()]


ALLOWED_HOSTS = _env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1')

CSRF_TRUSTED_ORIGINS = _env_list('DJANGO_CSRF_TRUSTED_ORIGINS')
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# TLS terminiert am vorgelagerten Edge-Proxy → Cookies in Produktion nur über HTTPS
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

# --- Apps ---
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
    'django_filters',
    'drf_spectacular',
    'storages',
    # Local
    'apps.accounts',
    'apps.leads',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES: List[Dict[str, object]] = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# --- Database ---
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'oma_crm'),
        'USER': os.environ.get('POSTGRES_USER', 'oma_crm'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'oma_crm_secret'),
        'HOST': os.environ.get('POSTGRES_HOST', 'db'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }
}

# --- Auth ---
AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# --- REST Framework ---
REST_FRAMEWORK: Dict[str, object] = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'config.pagination.FlexiblePageNumberPagination',
    'PAGE_SIZE': 25,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
    },
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# --- drf-spectacular (OpenAPI 3.0) ---
SPECTACULAR_SETTINGS = {
    'TITLE': 'OMA CRM API',
    'DESCRIPTION': (
        'REST API für das OMA Customer Relationship Management System.\n\n'
        '## Authentifizierung\n'
        'Alle Endpoints (außer Login) erfordern einen gültigen Token:\n\n'
        '```\nAuthorization: Token <dein-api-token>\n```\n\n'
        '## Rate Limiting\n'
        '- Anonym: 100 Anfragen/Stunde\n'
        '- Authentifiziert: 1.000 Anfragen/Stunde\n'
    ),
    'VERSION': '2.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'SERVE_PERMISSIONS': ['rest_framework.permissions.AllowAny'],
    'TAGS': [
        {'name': 'Auth', 'description': 'Login, Logout, Benutzerverwaltung'},
        {'name': 'Leads', 'description': 'Lead-CRUD, Import/Export, Duplikat-Prüfung'},
        {'name': 'Kommentare', 'description': 'Kommentare zu Leads'},
        {'name': 'Aufgaben', 'description': 'Aufgabenverwaltung pro Lead'},
        {'name': 'Wiedervorlagen', 'description': 'Wiedervorlagen & Follow-ups'},
        {'name': 'Pipeline', 'description': 'Pipeline-Stages & Workflow'},
        {'name': 'Aktivitäten', 'description': 'Aktivitäten-Log pro Lead'},
        {'name': 'Website-Analyse', 'description': 'Automatische Website-Scans'},
        {'name': 'E-Mail', 'description': 'E-Mail-Vorlagen & Nachrichten'},
        {'name': 'Webhooks', 'description': 'Webhook-Konfiguration & Logs'},
        {'name': 'API-Keys', 'description': 'API-Key-Verwaltung'},
        {'name': 'Dateien', 'description': 'Datei-Upload pro Lead'},
        {'name': 'Filter', 'description': 'Gespeicherte Filteransichten'},
        {'name': 'Crawler', 'description': 'Crawl-Jobs & Zeitpläne'},
        {'name': 'Benachrichtigungen', 'description': 'In-App-Benachrichtigungen'},
        {'name': 'System', 'description': 'Import/Export-Logs, Health-Check'},
    ],
    'ENUM_NAME_OVERRIDES': {
        'PotenzialEnum': 'apps.leads.models.Lead.Potenzial',
        'PipelineStageEnum': 'apps.leads.models.Lead.PipelineStage',
    },
    'COMPONENT_SPLIT_REQUEST': True,
    'SCHEMA_PATH_PREFIX': '/api/v[0-9]+',
}

# --- CORS ---
CORS_ALLOWED_ORIGINS = _env_list('CORS_ALLOWED_ORIGINS', 'http://localhost:4200,http://localhost')

# --- i18n ---
LANGUAGE_CODE = 'de'
TIME_ZONE = 'Europe/Berlin'
USE_I18N = True
USE_TZ = True

# --- Static ---
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- S3 / MinIO (Datei-Uploads) ---
USE_S3 = os.environ.get('USE_S3', 'False').lower() in ('true', '1', 'yes')

if USE_S3:
    # S3-kompatibel (AWS oder MinIO)
    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID', 'minioadmin')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY', 'minioadmin')
    AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME', 'oma-crm-media')
    AWS_S3_ENDPOINT_URL = os.environ.get('AWS_S3_ENDPOINT_URL', 'http://minio:9000')
    AWS_S3_REGION_NAME = os.environ.get('AWS_S3_REGION_NAME', 'eu-central-1')
    AWS_S3_FILE_OVERWRITE = False
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = True
    AWS_S3_SIGNATURE_VERSION = 's3v4'
    AWS_S3_ADDRESSING_STYLE = 'path'
    # Öffentliche Basis-URL für signierte Download-Links (z. B. https://crm.example.de).
    # Der Upload läuft weiter intern über AWS_S3_ENDPOINT_URL; Nginx leitet /<bucket>/ an MinIO weiter.
    AWS_S3_PUBLIC_ENDPOINT_URL = os.environ.get('AWS_S3_PUBLIC_ENDPOINT_URL', '')

    STORAGES = {
        'default': {
            'BACKEND': 'config.storage.MinioStorage',
        },
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }
    MEDIA_URL = f'{AWS_S3_ENDPOINT_URL}/{AWS_STORAGE_BUCKET_NAME}/'
else:
    MEDIA_URL = '/media/'
    MEDIA_ROOT = BASE_DIR / 'media'

# --- Redis / Cache ---
REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')

CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': 'oma_crm',
        'TIMEOUT': 300,  # 5 Minuten Default-TTL
    }
}

# Session-Backend über Redis (schneller als DB)
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'

# --- Celery (Async Task Queue) ---
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 300  # 5 Minuten Timeout
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

# Celery Beat (Scheduled Tasks)
CELERY_BEAT_SCHEDULE = {
    'wiedervorlagen-pruefen': {
        'task': 'apps.leads.tasks.check_wiedervorlagen',
        'schedule': 3600.0,  # Stündlich
    },
    'cache-stats-aufwaermen': {
        'task': 'apps.leads.tasks.warm_stats_cache',
        'schedule': 300.0,  # Alle 5 Minuten
    },
    'db-backup-taeglich': {
        'task': 'apps.leads.tasks.run_db_backup',
        'schedule': 86400.0,  # Täglich (24h)
    },
    'woechentlicher-report': {
        'task': 'apps.leads.tasks.send_weekly_report',
        'schedule': 604800.0,  # Wöchentlich (7 Tage)
    },
    'crawl-schedules-pruefen': {
        'task': 'apps.leads.tasks.run_scheduled_crawls',
        'schedule': 3600.0,  # Stündlich
    },
    'opt-in-ablauf-pruefen': {
        'task': 'apps.leads.tasks.check_expired_opt_ins',
        'schedule': 86400.0,  # Täglich
    },
}

# --- E-Mail ---
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True').lower() == 'true'
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'noreply@oma-crm.local')

# --- Lead Machine (Phase 7) ---
FRONTEND_URL = os.environ.get('FRONTEND_URL', 'http://localhost:4200')

# --- Logging ---
LOG_DIR = BASE_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,

    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name} {module}.{funcName}:{lineno} — {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
        'simple': {
            'format': '[{asctime}] {levelname} — {message}',
            'style': '{',
            'datefmt': '%H:%M:%S',
        },
    },

    'filters': {
        'require_debug_true': {
            '()': 'django.utils.log.RequireDebugTrue',
        },
        'require_debug_false': {
            '()': 'django.utils.log.RequireDebugFalse',
        },
    },

    'handlers': {
        # Konsole — immer aktiv, farbig im Dev
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
            'level': 'DEBUG' if DEBUG else 'INFO',
        },
        # App-Log — alles aus unseren Apps
        'file_app': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / 'app.log',
            'maxBytes': 5 * 1024 * 1024,  # 5 MB
            'backupCount': 5,
            'formatter': 'verbose',
            'level': 'DEBUG',
            'encoding': 'utf-8',
        },
        # Error-Log — nur WARNING+
        'file_error': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / 'error.log',
            'maxBytes': 5 * 1024 * 1024,
            'backupCount': 10,
            'formatter': 'verbose',
            'level': 'WARNING',
            'encoding': 'utf-8',
        },
        # Security-Log — Auth-Events
        'file_security': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / 'security.log',
            'maxBytes': 5 * 1024 * 1024,
            'backupCount': 10,
            'formatter': 'verbose',
            'level': 'INFO',
            'encoding': 'utf-8',
        },
    },

    'loggers': {
        # Django-interne Logs
        'django': {
            'handlers': ['console', 'file_error'],
            'level': 'INFO',
            'propagate': False,
        },
        # HTTP-Requests (4xx, 5xx)
        'django.request': {
            'handlers': ['console', 'file_error'],
            'level': 'WARNING',
            'propagate': False,
        },
        # Datenbank-Queries (nur im Debug)
        'django.db.backends': {
            'handlers': ['console'],
            'level': 'DEBUG' if DEBUG else 'WARNING',
            'filters': ['require_debug_true'],
            'propagate': False,
        },
        # Security (CSRF, Auth)
        'django.security': {
            'handlers': ['console', 'file_security'],
            'level': 'INFO',
            'propagate': False,
        },
        # === Unsere Apps ===
        'apps': {
            'handlers': ['console', 'file_app', 'file_error'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
        'apps.accounts': {
            'handlers': ['console', 'file_app', 'file_security'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
        'apps.leads': {
            'handlers': ['console', 'file_app', 'file_error'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
    },

    # Root-Logger als Fallback
    'root': {
        'handlers': ['console', 'file_error'],
        'level': 'WARNING',
    },
}

# --- Sentry (Error Tracking) ---
SENTRY_DSN = os.environ.get('SENTRY_DSN', '')
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        traces_sample_rate=0.1,
        profiles_sample_rate=0.1,
        send_default_pii=False,
        environment='production' if not DEBUG else 'development',
    )
