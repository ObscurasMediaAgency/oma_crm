"""Tests für Phase 5 – Integrationen: Website-Scanner, E-Mail, Webhooks, API-Keys, OpenAPI."""
import pytest
from unittest.mock import patch, MagicMock
import requests as req_lib
from rest_framework.test import APIClient
from apps.leads.models import (
    WebsiteAnalyse, EmailNachricht, Webhook, WebhookLog, ApiKey, Aktivitaet,
)
from tests.factories import UserFactory, LeadFactory, AdminFactory


# ---------------------------------------------------------------------------
# Website-Scanner
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestWebsiteAnalyseAPI:
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_list_analysen_leer(self):
        resp = self.client.get('/api/v1/website-analysen/')
        assert resp.status_code == 200
        assert resp.json()['results'] == []

    def test_scan_ohne_lead_id(self):
        resp = self.client.post('/api/v1/website-analysen/scan/', {})
        assert resp.status_code == 400

    def test_scan_lead_nicht_gefunden(self):
        resp = self.client.post('/api/v1/website-analysen/scan/', {'lead_id': 9999})
        assert resp.status_code == 404

    def test_scan_ohne_url(self):
        lead = LeadFactory(erfasst_von=self.user, website='')
        resp = self.client.post('/api/v1/website-analysen/scan/', {'lead_id': lead.pk})
        assert resp.status_code == 400

    @patch('apps.leads.services.scan_website')
    def test_scan_erfolgreich(self, mock_scan):
        mock_scan.return_value = {
            'url': 'https://example.com',
            'ssl_gueltig': True,
            'mobil_optimiert': True,
            'ladezeit_ms': 450,
            'hat_viewport_meta': True,
            'hat_impressum': True,
            'hat_datenschutz': True,
            'seo_titel': 'Test Firma',
            'seo_description': 'Beschreibung',
            'fehler': '',
        }
        lead = LeadFactory(erfasst_von=self.user, website='https://example.com')
        resp = self.client.post('/api/v1/website-analysen/scan/', {'lead_id': lead.pk})
        assert resp.status_code == 201
        assert resp.json()['ssl_gueltig'] is True
        assert WebsiteAnalyse.objects.count() == 1
        assert Aktivitaet.objects.filter(typ='WEBSITE_SCAN').count() == 1

    @patch('apps.leads.services.scan_website')
    def test_scan_mit_custom_url(self, mock_scan):
        mock_scan.return_value = {
            'url': 'https://custom.de',
            'ssl_gueltig': False,
            'mobil_optimiert': False,
            'ladezeit_ms': 0,
            'hat_viewport_meta': False,
            'hat_impressum': False,
            'hat_datenschutz': False,
            'seo_titel': '',
            'seo_description': '',
            'fehler': 'Timeout',
        }
        lead = LeadFactory(erfasst_von=self.user)
        resp = self.client.post('/api/v1/website-analysen/scan/', {
            'lead_id': lead.pk,
            'url': 'https://custom.de',
        })
        assert resp.status_code == 201
        mock_scan.assert_called_once_with('https://custom.de')

    def test_filter_nach_lead(self):
        lead1 = LeadFactory(erfasst_von=self.user)
        lead2 = LeadFactory(erfasst_von=self.user)
        WebsiteAnalyse.objects.create(
            lead=lead1, erstellt_von=self.user, url='https://a.de',
        )
        WebsiteAnalyse.objects.create(
            lead=lead2, erstellt_von=self.user, url='https://b.de',
        )
        resp = self.client.get(f'/api/v1/website-analysen/?lead={lead1.pk}')
        assert resp.status_code == 200
        assert resp.json()['count'] == 1


# ---------------------------------------------------------------------------
# E-Mail-Nachrichten
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestEmailNachrichtAPI:
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_list_emails_leer(self):
        resp = self.client.get('/api/v1/emails/')
        assert resp.status_code == 200

    def test_create_email(self):
        lead = LeadFactory(erfasst_von=self.user)
        resp = self.client.post('/api/v1/emails/', {
            'lead': lead.pk,
            'an': 'test@example.com',
            'betreff': 'Hallo',
            'text': 'Testinhalt',
        })
        assert resp.status_code == 201
        assert EmailNachricht.objects.count() == 1
        assert Aktivitaet.objects.filter(typ='EMAIL').count() == 1

    def test_filter_nach_lead(self):
        lead = LeadFactory(erfasst_von=self.user)
        EmailNachricht.objects.create(
            lead=lead, an='a@b.de', betreff='S1', text='T', gesendet_von=self.user,
        )
        resp = self.client.get(f'/api/v1/emails/?lead={lead.pk}')
        assert resp.json()['count'] == 1

    def test_delete_nicht_erlaubt(self):
        lead = LeadFactory(erfasst_von=self.user)
        email = EmailNachricht.objects.create(
            lead=lead, an='a@b.de', betreff='S', text='T', gesendet_von=self.user,
        )
        resp = self.client.delete(f'/api/v1/emails/{email.pk}/')
        assert resp.status_code == 405

    def test_put_nicht_erlaubt(self):
        lead = LeadFactory(erfasst_von=self.user)
        email = EmailNachricht.objects.create(
            lead=lead, an='a@b.de', betreff='S', text='T', gesendet_von=self.user,
        )
        resp = self.client.put(f'/api/v1/emails/{email.pk}/', {
            'lead': lead.pk, 'an': 'c@d.de', 'betreff': 'X', 'text': 'Y',
        })
        assert resp.status_code == 405


# ---------------------------------------------------------------------------
# Webhooks (nur Admin/Manager)
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestWebhookAPI:
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminFactory()
        self.client.force_authenticate(user=self.admin)

    def test_create_webhook(self):
        resp = self.client.post('/api/v1/webhooks/', {
            'url': 'https://hooks.example.com/test',
            'event': 'lead.erstellt',
        })
        assert resp.status_code == 201
        assert Webhook.objects.count() == 1

    def test_list_webhooks(self):
        Webhook.objects.create(
            url='https://a.com', event='lead.erstellt', erstellt_von=self.admin,
        )
        resp = self.client.get('/api/v1/webhooks/')
        assert resp.status_code == 200
        assert resp.json()['count'] == 1

    def test_webhook_nur_eigene(self):
        other = AdminFactory()
        Webhook.objects.create(
            url='https://a.com', event='lead.erstellt', erstellt_von=other,
        )
        resp = self.client.get('/api/v1/webhooks/')
        assert resp.json()['count'] == 0

    def test_webhook_mitarbeiter_verboten(self):
        user = UserFactory()
        self.client.force_authenticate(user=user)
        resp = self.client.post('/api/v1/webhooks/', {
            'url': 'https://hooks.example.com/test',
            'event': 'lead.erstellt',
        })
        assert resp.status_code == 403

    @patch('apps.leads.services.webhooks._send_webhook')
    def test_webhook_test_action(self, mock_send):
        wh = Webhook.objects.create(
            url='https://a.com', event='lead.erstellt', erstellt_von=self.admin,
        )
        # Erstelle ein Log, damit die Response etwas zurückgibt
        WebhookLog.objects.create(
            webhook=wh, event='test',
            payload={'message': 'Test'}, status_code=200,
            response_body='OK', erfolg=True,
        )
        resp = self.client.post(f'/api/v1/webhooks/{wh.pk}/test/')
        assert resp.status_code == 200
        mock_send.assert_called_once()

    def test_webhook_logs_action(self):
        wh = Webhook.objects.create(
            url='https://a.com', event='lead.erstellt', erstellt_von=self.admin,
        )
        WebhookLog.objects.create(
            webhook=wh, event='lead.erstellt',
            payload={}, status_code=200, response_body='OK', erfolg=True,
        )
        resp = self.client.get(f'/api/v1/webhooks/{wh.pk}/logs/')
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    def test_secret_write_only(self):
        wh = Webhook.objects.create(
            url='https://a.com', event='lead.erstellt',
            secret='geheim', erstellt_von=self.admin,
        )
        resp = self.client.get(f'/api/v1/webhooks/{wh.pk}/')
        assert 'secret' not in resp.json()


# ---------------------------------------------------------------------------
# API-Keys
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestApiKeyAPI:
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_create_api_key(self):
        resp = self.client.post('/api/v1/api-keys/', {'name': 'Mein Key'})
        assert resp.status_code == 201
        data = resp.json()
        assert 'key' in data
        assert len(data['key']) == 64  # hex(32)
        assert ApiKey.objects.count() == 1

    def test_list_nur_eigene_keys(self):
        other = UserFactory()
        ApiKey.objects.create(name='Other Key', key='a' * 64, benutzer=other)
        ApiKey.objects.create(name='My Key', key='b' * 64, benutzer=self.user)
        resp = self.client.get('/api/v1/api-keys/')
        assert resp.json()['count'] == 1

    def test_regenerate(self):
        key = ApiKey.objects.create(name='Key1', key='x' * 64, benutzer=self.user)
        old_key = key.key
        resp = self.client.post(f'/api/v1/api-keys/{key.pk}/regenerate/')
        assert resp.status_code == 200
        assert resp.json()['key'] != old_key

    def test_delete_key(self):
        key = ApiKey.objects.create(name='Key1', key='x' * 64, benutzer=self.user)
        resp = self.client.delete(f'/api/v1/api-keys/{key.pk}/')
        assert resp.status_code == 204
        assert ApiKey.objects.count() == 0


# ---------------------------------------------------------------------------
# Webhook Dispatch Service
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestWebhookDispatch:
    @patch('apps.leads.services.webhooks.requests.post')
    def test_dispatch_sendet_an_aktive_webhooks(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = 'OK'
        mock_post.return_value = mock_response

        user = UserFactory()
        wh = Webhook.objects.create(
            url='https://hooks.example.com/test',
            event='lead.erstellt',
            aktiv=True,
            erstellt_von=user,
        )

        from apps.leads.services.webhooks import dispatch_webhook
        dispatch_webhook('lead.erstellt', {'id': 1, 'firmenname': 'Test'})

        assert mock_post.called
        assert WebhookLog.objects.filter(webhook=wh, erfolg=True).count() == 1

    @patch('apps.leads.services.webhooks.requests.post')
    def test_dispatch_ignoriert_inaktive_webhooks(self, mock_post):
        user = UserFactory()
        Webhook.objects.create(
            url='https://hooks.example.com/test',
            event='lead.erstellt',
            aktiv=False,
            erstellt_von=user,
        )

        from apps.leads.services.webhooks import dispatch_webhook
        dispatch_webhook('lead.erstellt', {'id': 1})

        assert not mock_post.called

    @patch('apps.leads.services.webhooks.requests.post')
    def test_dispatch_loggt_fehler(self, mock_post):
        mock_post.side_effect = req_lib.exceptions.ConnectionError('Connection timeout')

        user = UserFactory()
        Webhook.objects.create(
            url='https://hooks.example.com/test',
            event='lead.erstellt',
            aktiv=True,
            erstellt_von=user,
        )

        from apps.leads.services.webhooks import dispatch_webhook
        dispatch_webhook('lead.erstellt', {'id': 1})

        log = WebhookLog.objects.first()
        assert log is not None
        assert log.erfolg is False


# ---------------------------------------------------------------------------
# Website-Scanner Service
# ---------------------------------------------------------------------------
class TestWebsiteScanner:
    @patch('apps.leads.services.requests.get')
    @patch('apps.leads.services.socket.create_connection')
    @patch('apps.leads.services.ssl.create_default_context')
    def test_scan_website_success(self, mock_ssl_ctx, mock_conn, mock_get):
        # Mock SSL context + socket
        mock_ctx = MagicMock()
        mock_ssl_ctx.return_value = mock_ctx
        mock_ssock = MagicMock()
        mock_ssock.getpeercert.return_value = {'subject': 'test'}
        mock_ctx.wrap_socket.return_value.__enter__ = MagicMock(return_value=mock_ssock)
        mock_ctx.wrap_socket.return_value.__exit__ = MagicMock(return_value=False)
        mock_sock = MagicMock()
        mock_conn.return_value.__enter__ = MagicMock(return_value=mock_sock)
        mock_conn.return_value.__exit__ = MagicMock(return_value=False)

        # Mock HTTP response
        mock_response = MagicMock()
        mock_response.text = '''<html><head>
            <meta name="viewport" content="width=device-width">
            <title>Test Firma</title>
            <meta name="description" content="Beschreibung hier">
        </head><body><a href="/impressum">Impressum</a>
        <a href="/datenschutz">Datenschutz</a></body></html>'''
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        from apps.leads.services import scan_website
        result = scan_website('https://example.com')

        assert result['url'] == 'https://example.com'
        assert result['hat_viewport_meta'] is True
        assert result['seo_titel'] == 'Test Firma'
        assert result['hat_impressum'] is True
        assert result['hat_datenschutz'] is True
        assert result['ladezeit_ms'] is not None
        assert result['ssl_gueltig'] is True

    @patch('apps.leads.services.requests.get')
    @patch('apps.leads.services.socket.create_connection')
    @patch('apps.leads.services.ssl.create_default_context')
    def test_scan_website_fehler(self, mock_ssl_ctx, mock_conn, mock_get):
        mock_get.side_effect = req_lib.exceptions.ConnectionError('DNS error')
        mock_conn.side_effect = OSError('Connection refused')
        mock_ssl_ctx.return_value = MagicMock()

        from apps.leads.services import scan_website
        result = scan_website('https://ungueltig.invalid')

        assert result['url'] == 'https://ungueltig.invalid'
        assert result['fehler'] != ''
        assert result['ssl_gueltig'] is False


# ---------------------------------------------------------------------------
# OpenAPI Schema
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestOpenAPISchema:
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_schema_erreichbar(self):
        resp = self.client.get('/api/schema/', HTTP_ACCEPT='application/json')
        assert resp.status_code == 200

    def test_swagger_ui_erreichbar(self):
        resp = self.client.get('/api/docs/')
        assert resp.status_code == 200

    def test_redoc_erreichbar(self):
        resp = self.client.get('/api/redoc/')
        assert resp.status_code == 200
