"""Tests für Phase 7 — Lead Machine (Crawler, Opt-In, CrawlJob API)."""
import pytest
from datetime import timedelta
from unittest.mock import patch, MagicMock
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.leads.models import CrawlJob, CrawlSchedule, Lead, Aktivitaet
from apps.leads.services.opt_in import (
    generate_opt_in_token,
    confirm_opt_in,
    deny_opt_in,
    send_opt_in_email,
    OPT_IN_EXPIRY_DAYS,
)
from apps.leads.services.crawler import (
    get_verfuegbare_branchen,
    crawl_osm,
    BRANCHEN_MAPPING,
)
from apps.leads.services.email_extractor import extract_email
from tests.factories import UserFactory, LeadFactory


# ═══════════════════════════════════════════════════
# Crawler Service
# ═══════════════════════════════════════════════════

class TestCrawlerService:
    """Tests für den OSM Overpass Crawler."""

    def test_branchen_mapping_has_entries(self):
        assert len(BRANCHEN_MAPPING) >= 30

    def test_get_verfuegbare_branchen(self):
        branchen = get_verfuegbare_branchen()
        assert isinstance(branchen, list)
        assert len(branchen) >= 30
        for b in branchen:
            assert 'key' in b
            assert 'label' in b
            assert 'tags' in b

    @patch('apps.leads.services.crawler.requests.post')
    def test_crawl_osm_success(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'elements': [
                {
                    'type': 'node',
                    'id': 123456,
                    'tags': {
                        'name': 'Test Restaurant',
                        'website': 'https://test-restaurant.de',
                        'phone': '+49 89 1234567',
                        'addr:street': 'Teststraße',
                        'addr:housenumber': '42',
                        'addr:postcode': '80331',
                        'addr:city': 'München',
                    },
                },
                {
                    'type': 'node',
                    'id': 789012,
                    'tags': {
                        'name': 'Café Muster',
                    },
                },
            ],
        }
        mock_post.return_value = mock_response

        results = crawl_osm('gastronomie', 'München', 10)
        assert len(results) == 2
        assert results[0]['firmenname'] == 'Test Restaurant'
        assert results[0]['website'] == 'https://test-restaurant.de'
        assert results[0]['telefon'] == '+49 89 1234567'
        assert results[0]['osm_id'] == 'node/123456'
        assert results[1]['firmenname'] == 'Café Muster'

    @patch('apps.leads.services.crawler.requests.post')
    def test_crawl_osm_unknown_branche_falls_back(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'elements': []}
        mock_post.return_value = mock_response

        results = crawl_osm('nichtexistent', 'Berlin', 5)
        assert results == []
        mock_post.assert_called_once()  # Fallback query is still sent

    @patch('apps.leads.services.crawler.requests.post')
    def test_crawl_osm_api_error(self, mock_post):
        import requests as req
        mock_post.side_effect = req.RequestException('Timeout')
        with pytest.raises(req.RequestException):
            crawl_osm('gastronomie', 'München', 10)


# ═══════════════════════════════════════════════════
# Email Extractor Service
# ═══════════════════════════════════════════════════

class TestEmailExtractor:
    """Tests für den E-Mail-Extraktor."""

    @patch('apps.leads.services.email_extractor.requests.get')
    def test_extract_email_from_main_page(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '<html><body>Kontakt: info@testfirma.de</body></html>'
        mock_response.url = 'https://testfirma.de'
        mock_get.return_value = mock_response

        result = extract_email('https://testfirma.de')
        assert 'info@testfirma.de' in result['emails']

    @patch('apps.leads.services.email_extractor.requests.get')
    def test_extract_email_no_email_found(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '<html><body>Willkommen</body></html>'
        mock_response.url = 'https://testfirma.de'
        mock_get.return_value = mock_response

        result = extract_email('https://testfirma.de')
        assert result['emails'] == []

    @patch('apps.leads.services.email_extractor.requests.get')
    def test_extract_email_network_error(self, mock_get):
        import requests as req
        mock_get.side_effect = req.RequestException('Connection refused')

        result = extract_email('https://testfirma.de')
        assert result['emails'] == []
        assert result['fehler'] != ''

    def test_extract_email_empty_url(self):
        result = extract_email('')
        assert result['emails'] == []


# ═══════════════════════════════════════════════════
# Opt-In Service
# ═══════════════════════════════════════════════════

@pytest.mark.django_db
class TestOptInService:
    """Tests für den Opt-In Service."""

    def test_generate_opt_in_token(self):
        token1 = generate_opt_in_token()
        token2 = generate_opt_in_token()
        assert isinstance(token1, str)
        assert len(token1) >= 32
        assert token1 != token2

    def test_confirm_opt_in_success(self):
        lead = LeadFactory(
            opt_in_status=Lead.OptInStatus.PENDING,
            opt_in_token='test-confirm-token-123',
            opt_in_gesendet_am=timezone.now(),
        )
        result = confirm_opt_in('test-confirm-token-123')
        assert result['success'] is True
        assert result['firmenname'] == lead.firmenname

        lead.refresh_from_db()
        assert lead.opt_in_status == Lead.OptInStatus.CONFIRMED
        assert lead.opt_in_bestaetigt_am is not None
        assert lead.pipeline_stage == Lead.PipelineStage.KONTAKTIERT

        # Aktivität wurde erstellt
        akt = Aktivitaet.objects.filter(lead=lead, typ=Aktivitaet.Typ.KONTAKTIERT).first()
        assert akt is not None

    def test_confirm_opt_in_invalid_token(self):
        result = confirm_opt_in('invalid-token-xyz')
        assert result['success'] is False
        assert result['error'] == 'Ungültiger Token'

    def test_confirm_opt_in_expired(self):
        lead = LeadFactory(
            opt_in_status=Lead.OptInStatus.PENDING,
            opt_in_token='expired-token-456',
            opt_in_gesendet_am=timezone.now() - timedelta(days=OPT_IN_EXPIRY_DAYS + 1),
        )
        result = confirm_opt_in('expired-token-456')
        assert result['success'] is False
        assert 'abgelaufen' in result['error']

        lead.refresh_from_db()
        assert lead.opt_in_status == Lead.OptInStatus.EXPIRED

    def test_confirm_opt_in_already_confirmed(self):
        LeadFactory(
            opt_in_status=Lead.OptInStatus.CONFIRMED,
            opt_in_token='already-confirmed-789',
            opt_in_gesendet_am=timezone.now(),
        )
        result = confirm_opt_in('already-confirmed-789')
        assert result['success'] is False
        assert 'Bereits verarbeitet' in result['error']

    def test_deny_opt_in_success(self):
        lead = LeadFactory(
            opt_in_status=Lead.OptInStatus.PENDING,
            opt_in_token='deny-token-101',
            opt_in_gesendet_am=timezone.now(),
        )
        result = deny_opt_in('deny-token-101')
        assert result['success'] is True

        lead.refresh_from_db()
        assert lead.opt_in_status == Lead.OptInStatus.DENIED
        assert lead.pipeline_stage == Lead.PipelineStage.VERLOREN

    def test_deny_opt_in_invalid_token(self):
        result = deny_opt_in('no-such-token')
        assert result['success'] is False

    @patch('apps.leads.services.opt_in.send_mail')
    def test_send_opt_in_email_success(self, mock_send):
        lead = LeadFactory(email_kontakt='firma@example.com')
        result = send_opt_in_email(lead)
        assert result is True
        mock_send.assert_called_once()

        lead.refresh_from_db()
        assert lead.opt_in_status == Lead.OptInStatus.PENDING
        assert lead.opt_in_token is not None

    def test_send_opt_in_email_no_email(self):
        lead = LeadFactory(email_kontakt='')
        result = send_opt_in_email(lead)
        assert result is False


# ═══════════════════════════════════════════════════
# CrawlJob API
# ═══════════════════════════════════════════════════

@pytest.mark.django_db
class TestCrawlJobAPI:
    """Tests für die CrawlJob-Endpoints."""

    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_list_crawl_jobs(self):
        CrawlJob.objects.create(
            branche='gastronomie', region='München', radius_km=10,
            erstellt_von=self.user,
        )
        resp = self.client.get('/api/v1/crawl-jobs/')
        assert resp.status_code == 200
        data = resp.json()
        results = data.get('results', data) if isinstance(data, dict) else data
        assert len(results) == 1

    def test_create_crawl_job(self):
        resp = self.client.post('/api/v1/crawl-jobs/', {
            'branche': 'friseur',
            'region': 'Berlin',
            'radius_km': 15,
        })
        assert resp.status_code == 201
        assert resp.json()['branche'] == 'friseur'
        assert resp.json()['status'] == 'AUSSTEHEND'

    @patch('apps.leads.tasks.run_crawl_job')
    def test_starten_crawl_job(self, mock_task):
        mock_task.delay = MagicMock()
        job = CrawlJob.objects.create(
            branche='gastronomie', region='München', radius_km=10,
            erstellt_von=self.user,
        )
        resp = self.client.post(f'/api/v1/crawl-jobs/{job.id}/starten/')
        assert resp.status_code == 200
        assert resp.json()['status'] == 'gestartet'
        job.refresh_from_db()
        assert job.status == CrawlJob.Status.LAEUFT
        assert job.gestartet_am is not None

    @patch('apps.leads.tasks.run_crawl_job')
    def test_schnell_crawl(self, mock_task):
        mock_task.delay = MagicMock()
        resp = self.client.post('/api/v1/crawl-jobs/schnell-crawl/', {
            'branche': 'hotel',
            'region': 'Hamburg',
            'radius_km': 20,
        })
        assert resp.status_code == 201
        assert CrawlJob.objects.count() == 1
        job = CrawlJob.objects.first()
        assert job is not None
        assert job.status == CrawlJob.Status.LAEUFT
        assert job.gestartet_am is not None

    def test_verfuegbare_branchen(self):
        resp = self.client.get('/api/v1/crawl-jobs/branchen/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 30

    def test_statistik(self):
        resp = self.client.get('/api/v1/crawl-jobs/statistik/')
        assert resp.status_code == 200
        data = resp.json()
        assert 'jobs_gesamt' in data
        assert 'opt_in_rate' in data

    def test_statistik_cache_invalidation_bei_crawljob_update(self):
        job = CrawlJob.objects.create(
            branche='gastronomie', region='München', radius_km=10,
            erstellt_von=self.user,
        )
        cache.set('lead_machine_stats', {'cached': True}, 60)

        job.status = CrawlJob.Status.LAEUFT
        job.save(update_fields=['status'])

        assert cache.get('lead_machine_stats') is None

    def test_starten_already_running(self):
        job = CrawlJob.objects.create(
            branche='gastronomie', region='München', radius_km=10,
            erstellt_von=self.user, status=CrawlJob.Status.LAEUFT,
        )
        resp = self.client.post(f'/api/v1/crawl-jobs/{job.id}/starten/')
        assert resp.status_code == 400

    def test_delete_crawl_job(self):
        job = CrawlJob.objects.create(
            branche='gastronomie', region='München', radius_km=10,
            erstellt_von=self.user,
        )
        resp = self.client.delete(f'/api/v1/crawl-jobs/{job.id}/')
        assert resp.status_code == 204

    def test_unauthenticated(self):
        client = APIClient()
        resp = client.get('/api/v1/crawl-jobs/')
        assert resp.status_code == 401


# ═══════════════════════════════════════════════════
# CrawlSchedule API
# ═══════════════════════════════════════════════════

@pytest.mark.django_db
class TestCrawlScheduleAPI:
    """Tests für die CrawlSchedule-Endpoints."""

    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_list_schedules(self):
        resp = self.client.get('/api/v1/crawl-schedules/')
        assert resp.status_code == 200

    def test_create_schedule(self):
        resp = self.client.post('/api/v1/crawl-schedules/', {
            'name': 'Wöchentlich Friseure München',
            'branche': 'friseur',
            'region': 'München',
            'radius_km': 10,
            'intervall': 'WOECHENTLICH',
            'aktiv': True,
        })
        assert resp.status_code == 201
        assert resp.json()['naechster_lauf'] is not None

    def test_toggle_schedule(self):
        schedule = CrawlSchedule.objects.create(
            name='Test', branche='hotel', region='Berlin',
            radius_km=5, intervall=CrawlSchedule.Intervall.TAEGLICH,
            erstellt_von=self.user, aktiv=True,
        )
        resp = self.client.post(f'/api/v1/crawl-schedules/{schedule.id}/toggle/')
        assert resp.status_code == 200
        assert resp.json()['aktiv'] is False

    def test_delete_schedule(self):
        schedule = CrawlSchedule.objects.create(
            name='Test', branche='hotel', region='Berlin',
            radius_km=5, intervall=CrawlSchedule.Intervall.TAEGLICH,
            erstellt_von=self.user,
        )
        resp = self.client.delete(f'/api/v1/crawl-schedules/{schedule.id}/')
        assert resp.status_code == 204


# ═══════════════════════════════════════════════════
# Public Opt-In Endpoints
# ═══════════════════════════════════════════════════

@pytest.mark.django_db
class TestOptInPublicEndpoints:
    """Tests für die öffentlichen Opt-In-Bestätigungs-Endpoints."""

    def test_opt_in_bestaetigen(self):
        LeadFactory(
            opt_in_status=Lead.OptInStatus.PENDING,
            opt_in_token='public-confirm-token',
            opt_in_gesendet_am=timezone.now(),
        )
        client = APIClient()  # Kein Auth!
        resp = client.get('/api/v1/opt-in/bestaetigen/public-confirm-token/')
        assert resp.status_code == 200
        assert resp.json()['success'] is True

    def test_opt_in_ablehnen(self):
        LeadFactory(
            opt_in_status=Lead.OptInStatus.PENDING,
            opt_in_token='public-deny-token',
            opt_in_gesendet_am=timezone.now(),
        )
        client = APIClient()
        resp = client.get('/api/v1/opt-in/ablehnen/public-deny-token/')
        assert resp.status_code == 200
        assert resp.json()['success'] is True

    def test_opt_in_invalid_token(self):
        client = APIClient()
        resp = client.get('/api/v1/opt-in/bestaetigen/nonexistent/')
        assert resp.status_code == 200
        assert resp.json()['success'] is False


# ═══════════════════════════════════════════════════
# Celery Tasks (Unit Tests mit Mocks)
# ═══════════════════════════════════════════════════

@pytest.mark.django_db
class TestCeleryTasks:
    """Tests für die Phase 7 Celery Tasks."""

    @patch('apps.leads.services.crawlers.get_crawler')
    def test_run_crawl_job_success(self, mock_get_crawler):
        user = UserFactory()
        mock_crawler = MagicMock()
        mock_crawler.crawl.return_value = [
            {
                'firmenname': 'Testfirma GmbH',
                'website': 'https://testfirma.de',
                'telefon': '+49 89 123',
                'email': 'info@testfirma.de',
                'strasse': 'Musterstr.',
                'hausnummer': '1',
                'plz': '80331',
                'ort': 'München',
                'branche': 'gastronomie',
                'quelle_id': 'gs/111',
            },
        ]
        mock_get_crawler.return_value = mock_crawler

        job = CrawlJob.objects.create(
            branche='gastronomie', region='München', radius_km=10,
            erstellt_von=user,
        )

        from apps.leads.tasks import run_crawl_job
        run_crawl_job(job.id)

        job.refresh_from_db()
        assert job.status == CrawlJob.Status.ABGESCHLOSSEN
        assert job.gefundene_firmen == 1
        assert job.neue_leads == 1
        assert Lead.objects.filter(crawl_job=job).count() == 1

    @patch('apps.leads.services.crawlers.get_crawler')
    def test_run_crawl_job_duplikat(self, mock_get_crawler):
        user = UserFactory()
        LeadFactory(firmenname='Duplikat GmbH', ort='München', erfasst_von=user)

        mock_crawler = MagicMock()
        mock_crawler.crawl.return_value = [
            {
                'firmenname': 'Duplikat GmbH',
                'website': '',
                'telefon': '',
                'email': '',
                'strasse': '',
                'hausnummer': '',
                'plz': '',
                'ort': 'München',
                'branche': 'gastronomie',
                'quelle_id': 'gs/222',
            },
        ]
        mock_get_crawler.return_value = mock_crawler

        job = CrawlJob.objects.create(
            branche='gastronomie', region='München', radius_km=10,
            erstellt_von=user,
        )

        from apps.leads.tasks import run_crawl_job
        run_crawl_job(job.id)

        job.refresh_from_db()
        assert job.duplikate == 1
        assert job.neue_leads == 0

    def test_check_expired_opt_ins(self):
        lead = LeadFactory(
            opt_in_status=Lead.OptInStatus.PENDING,
            opt_in_token='expire-test-token',
            opt_in_gesendet_am=timezone.now() - timedelta(days=OPT_IN_EXPIRY_DAYS + 1),
        )

        from apps.leads.tasks import check_expired_opt_ins
        check_expired_opt_ins()

        lead.refresh_from_db()
        assert lead.opt_in_status == Lead.OptInStatus.EXPIRED

    def test_run_scheduled_crawls(self):
        user = UserFactory()
        schedule = CrawlSchedule.objects.create(
            name='Test Schedule', branche='hotel', region='Berlin',
            radius_km=5, intervall=CrawlSchedule.Intervall.TAEGLICH,
            erstellt_von=user, aktiv=True,
            naechster_lauf=timezone.now() - timedelta(hours=1),
        )

        with patch('apps.leads.tasks.run_crawl_job') as mock_task:
            mock_task.delay = MagicMock()
            from apps.leads.tasks import run_scheduled_crawls
            run_scheduled_crawls()

        # Schedule wurde aktualisiert
        schedule.refresh_from_db()
        assert schedule.letzter_lauf is not None
        # CrawlJob wurde erstellt
        assert CrawlJob.objects.filter(branche='hotel', region='Berlin').count() == 1


# ═══════════════════════════════════════════════════
# Model Tests
# ═══════════════════════════════════════════════════

@pytest.mark.django_db
class TestPhase7Models:
    """Tests für die Phase 7 Models."""

    def test_crawl_job_creation(self):
        user = UserFactory()
        job = CrawlJob.objects.create(
            branche='friseur', region='Berlin', radius_km=15,
            erstellt_von=user,
        )
        assert job.status == CrawlJob.Status.AUSSTEHEND
        assert str(job) == 'Crawl: friseur in Berlin (Ausstehend)'

    def test_crawl_schedule_creation(self):
        user = UserFactory()
        schedule = CrawlSchedule.objects.create(
            name='Weekly Friseur',
            branche='friseur', region='Berlin', radius_km=15,
            intervall=CrawlSchedule.Intervall.WOECHENTLICH,
            erstellt_von=user,
        )
        assert schedule.aktiv is True
        assert str(schedule) == 'Weekly Friseur (Wöchentlich)'

    def test_lead_opt_in_fields(self):
        lead = LeadFactory()
        assert lead.opt_in_status == Lead.OptInStatus.KEINER
        assert lead.crawl_quelle == ''
