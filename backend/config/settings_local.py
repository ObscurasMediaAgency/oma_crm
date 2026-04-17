"""Lokale Entwicklung ohne Docker — SQLite + LocMemCache."""
from config.settings import *  # noqa: F401,F403

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',  # noqa: F405
    }
}

# Cache: LocMem statt Redis
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Celery: synchron (kein Redis/Broker nötig)
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# E-Mail: Console-Backend (Mails werden ins Terminal geloggt)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# S3/MinIO deaktivieren
USE_S3 = False
