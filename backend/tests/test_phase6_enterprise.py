"""Tests für Phase 6 – Enterprise: Caching, Celery Tasks, File Upload, Health Check, Backup."""
import io

import pytest
from django.core.cache import cache
from django.test import RequestFactory
from rest_framework.test import APIClient
from unittest.mock import patch, MagicMock

from apps.leads.models import Lead, LeadDatei, Wiedervorlage, Benachrichtigung
from tests.factories import UserFactory, LeadFactory


# ---------------------------------------------------------------------------
# Redis Caching
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestCaching:
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)
        cache.clear()

    def test_stats_werden_gecached(self):
        LeadFactory(erfasst_von=self.user)
        resp1 = self.client.get('/api/v1/leads/stats/')
        assert resp1.status_code == 200
        assert cache.get('lead_stats') is not None

    def test_cache_invalidation_bei_create(self):
        cache.set('lead_stats', {'cached': True}, 60)
        self.client.post('/api/v1/leads/', {
            'firmenname': 'Test GmbH',
            'branche': 'IT',
            'ort': 'Berlin',
            'pipeline_stage': Lead.PipelineStage.RECHERCHIERT,
            'potenzial': Lead.Potenzial.MITTEL,
            'website_modern': 3,
            'mobil_optimiert': 3,
            'klar_verstaendlich': 3,
        })
        assert cache.get('lead_stats') is None

    def test_team_stats_gecached(self):
        resp = self.client.get('/api/v1/leads/team-stats/')
        assert resp.status_code == 200
        assert cache.get('team_stats') is not None


# ---------------------------------------------------------------------------
# Celery Tasks (EAGER mode in tests)
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestCeleryTasks:
    def test_check_wiedervorlagen_erstellt_benachrichtigung(self):
        from datetime import date, timedelta
        from apps.leads.tasks import check_wiedervorlagen

        user = UserFactory()
        lead = LeadFactory(erfasst_von=user)
        Wiedervorlage.objects.create(
            lead=lead,
            erstellt_von=user,
            datum=date.today() - timedelta(days=1),
            notiz='Test-Wiedervorlage',
        )

        count = check_wiedervorlagen()
        assert count == 1
        assert Benachrichtigung.objects.filter(
            empfaenger=user,
            typ=Benachrichtigung.Typ.WIEDERVORLAGE,
        ).exists()

    def test_warm_stats_cache(self):
        from apps.leads.tasks import warm_stats_cache

        cache.clear()
        UserFactory()
        LeadFactory(erfasst_von=UserFactory())

        warm_stats_cache()
        assert cache.get('lead_stats') is not None
        assert cache.get('team_stats') is not None

    @patch('django.core.management.call_command')
    def test_run_db_backup_task(self, mock_call):
        from apps.leads.tasks import run_db_backup
        run_db_backup()
        mock_call.assert_called_once_with('db_backup', '--retention', '7')


# ---------------------------------------------------------------------------
# File Upload (LeadDatei)
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestLeadDateiAPI:
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)
        self.lead = LeadFactory(erfasst_von=self.user)

    def test_upload_pdf(self):
        f = io.BytesIO(b'%PDF-1.4 fake content')
        f.name = 'test.pdf'
        resp = self.client.post('/api/v1/dateien/', {
            'lead': self.lead.id,
            'datei': f,
            'name': 'Angebot.pdf',
            'kategorie': 'ANGEBOT',
        }, format='multipart')
        assert resp.status_code == 201
        assert LeadDatei.objects.filter(lead=self.lead).exists()

    def test_upload_unerlaubter_mime_type(self):
        f = io.BytesIO(b'\x00\x00\x01\x00')  # .exe-like
        f.name = 'virus.exe'
        resp = self.client.post('/api/v1/dateien/', {
            'lead': self.lead.id,
            'datei': f,
            'name': 'virus.exe',
            'kategorie': 'SONSTIGES',
        }, format='multipart')
        assert resp.status_code == 400

    def test_liste_dateien(self):
        resp = self.client.get('/api/v1/dateien/')
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Health Check
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestHealthCheck:
    def test_health_endpoint_erreichbar(self):
        client = APIClient()
        resp = client.get('/health/')
        assert resp.status_code == 200
        data = resp.json()
        assert data['status'] == 'ok'
        assert 'database' in data['services']
