import pytest
from rest_framework.test import APIClient
from tests.factories import UserFactory, LeadFactory


@pytest.mark.django_db
class TestAnalyticsAPI:
    """Tests für Phase 2 — Analytics & Reporting Endpoints."""

    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)
        # Testdaten mit verschiedenen Branchen und Städten
        LeadFactory.create_batch(5, erfasst_von=self.user, branche='IT', ort='München')
        LeadFactory.create_batch(3, erfasst_von=self.user, branche='Handwerk', ort='Berlin')
        LeadFactory.create_batch(2, erfasst_von=self.user, branche='Gastronomie', ort='Hamburg')

    def test_score_verteilung(self):
        resp = self.client.get('/api/v1/leads/analytics/score-verteilung/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 4
        assert all('range' in d and 'count' in d for d in data)
        total = sum(d['count'] for d in data)
        assert total == 10

    def test_trends(self):
        resp = self.client.get('/api/v1/leads/analytics/trends/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) <= 12
        assert all('monat' in d and 'count' in d for d in data)

    def test_branchen_analyse(self):
        resp = self.client.get('/api/v1/leads/analytics/branchen/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 3
        for item in data:
            assert 'branche' in item
            assert 'count' in item
            assert 'avg_score' in item
            assert 'potenzial' in item

    def test_regional(self):
        resp = self.client.get('/api/v1/leads/analytics/regional/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 3
        for item in data:
            assert 'ort' in item
            assert 'count' in item
            assert 'avg_score' in item

    def test_conversion_funnel(self):
        resp = self.client.get('/api/v1/leads/analytics/conversion/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        for item in data:
            assert 'stage' in item
            assert 'count' in item
            assert 'prozent' in item

    def test_export_pdf(self):
        resp = self.client.get('/api/v1/leads/export-pdf/')
        assert resp.status_code == 200
        assert resp['Content-Type'] == 'application/pdf'
        assert 'attachment' in resp['Content-Disposition']

    def test_analytics_unauthenticated(self):
        client = APIClient()
        endpoints = [
            '/api/v1/leads/analytics/score-verteilung/',
            '/api/v1/leads/analytics/trends/',
            '/api/v1/leads/analytics/branchen/',
            '/api/v1/leads/analytics/regional/',
            '/api/v1/leads/analytics/conversion/',
            '/api/v1/leads/export-pdf/',
        ]
        for url in endpoints:
            resp = client.get(url)
            assert resp.status_code == 401, f'{url} should require auth'


@pytest.mark.django_db
class TestGespeicherterFilterAPI:
    """Tests für Gespeicherte Filter CRUD."""

    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_create_filter(self):
        resp = self.client.post('/api/v1/gespeicherte-filter/', {
            'name': 'Meine IT-Leads',
            'filter_config': {'branche': 'IT', 'potenzial': 'HOCH'},
        }, format='json')
        assert resp.status_code == 201
        assert resp.json()['name'] == 'Meine IT-Leads'

    def test_list_own_filters(self):
        self.client.post('/api/v1/gespeicherte-filter/', {
            'name': 'Filter A', 'filter_config': {},
        }, format='json')
        self.client.post('/api/v1/gespeicherte-filter/', {
            'name': 'Filter B', 'filter_config': {'ort': 'Berlin'},
        }, format='json')
        resp = self.client.get('/api/v1/gespeicherte-filter/')
        assert resp.status_code == 200
        assert resp.json()['count'] == 2

    def test_filter_isolation(self):
        """Filter eines Users dürfen nicht von anderem User gesehen werden."""
        self.client.post('/api/v1/gespeicherte-filter/', {
            'name': 'Private', 'filter_config': {},
        }, format='json')

        other = UserFactory()
        other_client = APIClient()
        other_client.force_authenticate(user=other)
        resp = other_client.get('/api/v1/gespeicherte-filter/')
        assert resp.json()['count'] == 0

    def test_delete_filter(self):
        resp = self.client.post('/api/v1/gespeicherte-filter/', {
            'name': 'Zum Löschen', 'filter_config': {},
        }, format='json')
        fid = resp.json()['id']
        resp = self.client.delete(f'/api/v1/gespeicherte-filter/{fid}/')
        assert resp.status_code == 204

    def test_update_filter(self):
        resp = self.client.post('/api/v1/gespeicherte-filter/', {
            'name': 'Alt', 'filter_config': {},
        }, format='json')
        fid = resp.json()['id']
        resp = self.client.patch(f'/api/v1/gespeicherte-filter/{fid}/', {
            'name': 'Neu',
        }, format='json')
        assert resp.status_code == 200
        assert resp.json()['name'] == 'Neu'


@pytest.mark.django_db
class TestScheduledReportTask:
    """Tests für den wöchentlichen Report-Task."""

    def test_send_weekly_report(self):
        from apps.leads.tasks import send_weekly_report
        UserFactory(rolle='ADMIN', email='admin@test.de')
        LeadFactory.create_batch(3)
        result = send_weekly_report()
        assert isinstance(result, int)
        assert result >= 1
