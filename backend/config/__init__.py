# Celery App laden, sobald Django startet
from .celery import app as celery_app

__all__ = ('celery_app',)
