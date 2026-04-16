"""Test-spezifische Django Settings – nutzt SQLite in-memory."""
from config.settings import *  # noqa: F401,F403

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Schnellere Passwort-Hashing in Tests
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# Rate Limiting in Tests deaktivieren
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []  # type: ignore[index]  # noqa: F405
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {}  # type: ignore[index]  # noqa: F405

# Cache: LocMem statt Redis in Tests
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Celery: immer synchron in Tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
