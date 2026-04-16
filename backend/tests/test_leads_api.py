import pytest
from rest_framework.test import APIClient
from tests.factories import UserFactory, LeadFactory


@pytest.mark.django_db
class TestLeadsAPI:
    """Tests für CRUD und Export der Leads-API."""

    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_list_leads(self):
        LeadFactory.create_batch(3, erfasst_von=self.user)
        resp = self.client.get('/api/v1/leads/')
        assert resp.status_code == 200
        assert resp.json()['count'] == 3

    def test_create_lead(self):
        resp = self.client.post('/api/v1/leads/', {
            'firmenname': 'Neue Firma GmbH',
            'branche': 'IT',
            'ort': 'München',
            'website': 'https://neue-firma.de',
            'ansprechpartner': 'Hans Meier',
            'email_kontakt': 'hans@neue-firma.de',
            'website_modern': 2,
            'mobil_optimiert': 3,
            'klar_verstaendlich': 1,
            'social_media': False,
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data['firmenname'] == 'Neue Firma GmbH'
        assert data['erfasst_von'] == self.user.id
        assert float(data['gesamt_score']) == 2.0  # (2+3+1)/3

    def test_create_lead_setzt_erfasst_von_automatisch(self):
        resp = self.client.post('/api/v1/leads/', {
            'firmenname': 'Auto-Zuordnung Test',
            'branche': 'Handwerk',
            'ort': 'Berlin',
            'website_modern': 3,
            'mobil_optimiert': 3,
            'klar_verstaendlich': 3,
        })
        assert resp.status_code == 201
        assert resp.json()['erfasst_von'] == self.user.id

    def test_update_lead(self):
        lead = LeadFactory(erfasst_von=self.user)
        resp = self.client.patch(f'/api/v1/leads/{lead.id}/', {
            'firmenname': 'Umbenannt AG',
        })
        assert resp.status_code == 200
        assert resp.json()['firmenname'] == 'Umbenannt AG'

    def test_delete_lead(self):
        lead = LeadFactory(erfasst_von=self.user)
        resp = self.client.delete(f'/api/v1/leads/{lead.id}/')
        assert resp.status_code == 204

    def test_ohne_auth_abgelehnt(self):
        client = APIClient()  # Nicht authentifiziert
        resp = client.get('/api/v1/leads/')
        assert resp.status_code == 401

    def test_search_filter(self):
        LeadFactory(firmenname='Alpha GmbH', branche='IT', erfasst_von=self.user)
        LeadFactory(firmenname='Beta AG', branche='Handwerk', erfasst_von=self.user)
        resp = self.client.get('/api/v1/leads/?search=Alpha')
        assert resp.status_code == 200
        assert resp.json()['count'] == 1
        assert resp.json()['results'][0]['firmenname'] == 'Alpha GmbH'

    def test_potenzial_filter(self):
        LeadFactory(website_modern=1, mobil_optimiert=1, klar_verstaendlich=1,
                    potenzial='', erfasst_von=self.user)  # → HOCH
        LeadFactory(website_modern=5, mobil_optimiert=5, klar_verstaendlich=5,
                    potenzial='', erfasst_von=self.user)  # → NIEDRIG
        resp = self.client.get('/api/v1/leads/?potenzial=HOCH')
        assert resp.status_code == 200
        assert resp.json()['count'] == 1

    def test_stats_endpoint(self):
        LeadFactory(website_modern=1, mobil_optimiert=1, klar_verstaendlich=1,
                    potenzial='', erfasst_von=self.user)
        LeadFactory(website_modern=5, mobil_optimiert=5, klar_verstaendlich=5,
                    potenzial='', erfasst_von=self.user)
        resp = self.client.get('/api/v1/leads/stats/')
        assert resp.status_code == 200
        data = resp.json()
        assert data['total'] == 2
        assert data['potenzial_hoch'] == 1
        assert data['potenzial_niedrig'] == 1

    def test_csv_export(self):
        LeadFactory(firmenname='Export Test', erfasst_von=self.user)
        resp = self.client.get('/api/v1/leads/export/')
        assert resp.status_code == 200
        assert 'text/csv' in resp['Content-Type']
        content = resp.content.decode('utf-8-sig')
        assert 'FIRMENNAME' in content  # UPPERCASE Header
        assert 'Export Test' in content

    def test_csv_export_semikolon_separator(self):
        LeadFactory(erfasst_von=self.user)
        resp = self.client.get('/api/v1/leads/export/')
        content = resp.content.decode('utf-8-sig')
        lines = content.strip().split('\n')
        header_line = lines[0]
        assert ';' in header_line  # Semikolon-Trenner

    # --- Phase 1: Duplikat-Erkennung ---
    def test_check_duplicates_by_firmenname(self):
        LeadFactory(firmenname='Müller IT GmbH', erfasst_von=self.user)
        resp = self.client.post('/api/v1/leads/check-duplicates/', {
            'firmenname': 'Müller IT',
        })
        assert resp.status_code == 200
        assert len(resp.json()['duplicates']) == 1

    def test_check_duplicates_by_website(self):
        LeadFactory(website='https://www.example.com', erfasst_von=self.user)
        resp = self.client.post('/api/v1/leads/check-duplicates/', {
            'firmenname': '',
            'website': 'https://example.com',
        })
        assert resp.status_code == 200
        assert len(resp.json()['duplicates']) == 1

    def test_check_duplicates_exclude_id(self):
        lead = LeadFactory(firmenname='Selbst GmbH', erfasst_von=self.user)
        resp = self.client.post('/api/v1/leads/check-duplicates/', {
            'firmenname': 'Selbst',
            'exclude_id': lead.id,
        })
        assert resp.status_code == 200
        assert len(resp.json()['duplicates']) == 0

    def test_check_duplicates_empty(self):
        resp = self.client.post('/api/v1/leads/check-duplicates/', {})
        assert resp.status_code == 200
        assert resp.json()['duplicates'] == []

    # --- Phase 1: Bulk-Aktionen ---
    def test_bulk_delete(self):
        leads = LeadFactory.create_batch(3, erfasst_von=self.user)
        ids = [l.id for l in leads[:2]]
        resp = self.client.post('/api/v1/leads/bulk-delete/', {'ids': ids}, format='json')
        assert resp.status_code == 200
        assert resp.json()['deleted'] == 2
        # 1 Lead bleibt
        resp2 = self.client.get('/api/v1/leads/')
        assert resp2.json()['count'] == 1

    def test_bulk_delete_no_ids(self):
        resp = self.client.post('/api/v1/leads/bulk-delete/', {'ids': []}, format='json')
        assert resp.status_code == 400

    def test_bulk_update_potenzial(self):
        leads = LeadFactory.create_batch(2, erfasst_von=self.user)
        ids = [l.id for l in leads]
        resp = self.client.post('/api/v1/leads/bulk-update/', {
            'ids': ids,
            'updates': {'potenzial': 'HOCH'},
        }, format='json')
        assert resp.status_code == 200
        assert resp.json()['updated'] == 2

    def test_bulk_update_disallowed_field(self):
        lead = LeadFactory(erfasst_von=self.user)
        resp = self.client.post('/api/v1/leads/bulk-update/', {
            'ids': [lead.id],
            'updates': {'firmenname': 'Hack'},  # Nicht erlaubt
        }, format='json')
        assert resp.status_code == 400

    # --- Phase 1: CSV-Import ---
    def test_csv_import(self):
        from io import BytesIO
        csv_content = 'FIRMENNAME;BRANCHE;ORT;WEBSITE MODERN? (1-5);MOBIL OPTIMIERT? (1-5);KLAR VERSTÄNDLICH? (1-5)\nTest GmbH;IT;Berlin;3;4;2\n'
        buf = BytesIO(csv_content.encode('utf-8-sig'))
        buf.name = 'import.csv'
        resp = self.client.post('/api/v1/leads/import-csv/', {'file': buf}, format='multipart')
        assert resp.status_code == 201
        assert resp.json()['created'] == 1

    def test_csv_import_no_file(self):
        resp = self.client.post('/api/v1/leads/import-csv/', {}, format='multipart')
        assert resp.status_code == 400

    def test_csv_import_wrong_format(self):
        from io import BytesIO
        buf = BytesIO(b'invalid')
        buf.name = 'test.txt'
        resp = self.client.post('/api/v1/leads/import-csv/', {'file': buf}, format='multipart')
        assert resp.status_code == 400


@pytest.mark.django_db
class TestKommentarAPI:
    """Tests für die Kommentar-Funktion."""

    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)
        self.lead = LeadFactory(erfasst_von=self.user)

    def test_create_kommentar(self):
        resp = self.client.post('/api/v1/kommentare/', {
            'lead': self.lead.id,
            'text': 'Erster Kommentar',
        })
        assert resp.status_code == 201
        assert resp.json()['text'] == 'Erster Kommentar'
        assert resp.json()['autor'] == self.user.id

    def test_list_kommentare_by_lead(self):
        self.client.post('/api/v1/kommentare/', {'lead': self.lead.id, 'text': 'Kommentar 1'})
        self.client.post('/api/v1/kommentare/', {'lead': self.lead.id, 'text': 'Kommentar 2'})

        other_lead = LeadFactory(erfasst_von=self.user)
        self.client.post('/api/v1/kommentare/', {'lead': other_lead.id, 'text': 'Anderer Lead'})

        resp = self.client.get(f'/api/v1/kommentare/?lead={self.lead.id}')
        assert resp.status_code == 200
        results = resp.json()['results'] if 'results' in resp.json() else resp.json()
        assert len(results) == 2

    def test_delete_kommentar(self):
        create_resp = self.client.post('/api/v1/kommentare/', {
            'lead': self.lead.id,
            'text': 'Wird gelöscht',
        })
        k_id = create_resp.json()['id']
        resp = self.client.delete(f'/api/v1/kommentare/{k_id}/')
        assert resp.status_code == 204

    def test_kommentar_autor_name(self):
        self.user.first_name = 'Max'
        self.user.last_name = 'Mustermann'
        self.user.save()
        resp = self.client.post('/api/v1/kommentare/', {
            'lead': self.lead.id,
            'text': 'Test',
        })
        assert 'Max' in resp.json()['autor_name']
