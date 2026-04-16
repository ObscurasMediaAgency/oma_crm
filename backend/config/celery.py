"""
OMA CRM — Celery App Configuration.

Startet den Celery Worker und Beat Scheduler.
"""
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('oma_crm')

# Celery-Konfiguration aus Django Settings (Prefix CELERY_)
app.config_from_object('django.conf:settings', namespace='CELERY')

# Autodiscover tasks.py in jeder installierten App
app.autodiscover_tasks()
