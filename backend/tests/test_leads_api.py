import pytest
from django.core.cache import cache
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
        ids = [lead.id for lead in leads[:2]]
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
        ids = [lead.id for lead in leads]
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


@pytest.mark.django_db
class TestPhase3API:
    """Tests für Phase 3: Pipeline, Aufgaben, E-Mail-Vorlagen, Aktivitäten, Wiedervorlagen, Zuweisung."""

    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)
        self.lead = LeadFactory(erfasst_von=self.user)

    # --- Pipeline-Stages ---
    def test_lead_has_default_pipeline_stage(self):
        resp = self.client.get(f'/api/v1/leads/{self.lead.id}/')
        assert resp.json()['pipeline_stage'] == 'RECHERCHIERT'

    def test_set_stage(self):
        resp = self.client.post(f'/api/v1/leads/{self.lead.id}/set-stage/', {'stage': 'KONTAKTIERT'})
        assert resp.status_code == 200
        assert resp.json()['pipeline_stage'] == 'KONTAKTIERT'

    def test_set_stage_invalid(self):
        resp = self.client.post(f'/api/v1/leads/{self.lead.id}/set-stage/', {'stage': 'UNGUELTIG'})
        assert resp.status_code == 400

    def test_pipeline_summary(self):
        resp = self.client.get('/api/v1/leads/pipeline-summary/')
        assert resp.status_code == 200
        assert 'RECHERCHIERT' in resp.json()
        assert 'GEWONNEN' in resp.json()

    # --- Lead-Zuweisung ---
    def test_assign_lead(self):
        other = UserFactory()
        resp = self.client.post(f'/api/v1/leads/{self.lead.id}/assign/', {'user_id': other.id})
        assert resp.status_code == 200
        assert resp.json()['zugewiesen_an'] == other.id

    def test_unassign_lead(self):
        self.lead.zugewiesen_an = self.user
        self.lead.save()
        resp = self.client.post(f'/api/v1/leads/{self.lead.id}/assign/', {})
        assert resp.status_code == 200
        assert resp.json()['zugewiesen_an'] is None

    def test_assign_invalid_user(self):
        resp = self.client.post(f'/api/v1/leads/{self.lead.id}/assign/', {'user_id': 99999})
        assert resp.status_code == 404

    # --- Aufgaben ---
    def test_create_aufgabe(self):
        resp = self.client.post('/api/v1/aufgaben/', {
            'lead': self.lead.id,
            'titel': 'Rückruf planen',
            'deadline': '2026-05-01',
        })
        assert resp.status_code == 201
        assert resp.json()['titel'] == 'Rückruf planen'
        assert resp.json()['status'] == 'OFFEN'

    def test_list_aufgaben_by_lead(self):
        self.client.post('/api/v1/aufgaben/', {'lead': self.lead.id, 'titel': 'A1'})
        self.client.post('/api/v1/aufgaben/', {'lead': self.lead.id, 'titel': 'A2'})
        resp = self.client.get(f'/api/v1/aufgaben/?lead={self.lead.id}')
        assert resp.status_code == 200
        assert resp.json()['count'] == 2

    def test_update_aufgabe_status(self):
        create = self.client.post('/api/v1/aufgaben/', {'lead': self.lead.id, 'titel': 'Test'})
        aufgabe_id = create.json()['id']
        resp = self.client.patch(f'/api/v1/aufgaben/{aufgabe_id}/', {'status': 'ERLEDIGT'})
        assert resp.status_code == 200
        assert resp.json()['status'] == 'ERLEDIGT'

    # --- E-Mail-Vorlagen ---
    def test_create_email_vorlage(self):
        resp = self.client.post('/api/v1/email-vorlagen/', {
            'name': 'Erst-Kontakt',
            'betreff': 'Anfrage an {firmenname}',
            'text': 'Sehr geehrte(r) {ansprechpartner},\n\nwir möchten Ihnen ein Angebot machen.',
        })
        assert resp.status_code == 201
        assert resp.json()['name'] == 'Erst-Kontakt'

    def test_render_email(self):
        vorlage = self.client.post('/api/v1/email-vorlagen/', {
            'name': 'Test-Vorlage',
            'betreff': 'Angebot für {firmenname}',
            'text': 'Hallo {ansprechpartner}, Branche: {branche}.',
        })
        v_id = vorlage.json()['id']
        resp = self.client.post(f'/api/v1/leads/{self.lead.id}/render-email/', {'vorlage_id': v_id})
        assert resp.status_code == 200
        assert self.lead.firmenname in resp.json()['betreff']

    def test_render_email_no_vorlage(self):
        resp = self.client.post(f'/api/v1/leads/{self.lead.id}/render-email/', {})
        assert resp.status_code == 400

    # --- Aktivitäten-Log ---
    def test_aktivitaeten_created_on_lead_create(self):
        # A new lead should auto-create an ERSTELLT activity
        LeadFactory(erfasst_von=self.user)
        # Creating via API triggers aktivitaet
        new_lead = self.client.post('/api/v1/leads/', {
            'firmenname': 'Audit Test GmbH', 'branche': 'IT', 'ort': 'Berlin',
            'website_modern': 3, 'mobil_optimiert': 3, 'klar_verstaendlich': 3,
        })
        lead_id = new_lead.json()['id']
        resp = self.client.get(f'/api/v1/leads/{lead_id}/aktivitaeten/')
        assert resp.status_code == 200
        assert len(resp.json()) >= 1
        assert resp.json()[0]['typ'] == 'ERSTELLT'

    def test_aktivitaeten_on_stage_change(self):
        self.client.post(f'/api/v1/leads/{self.lead.id}/set-stage/', {'stage': 'TERMIN'})
        resp = self.client.get(f'/api/v1/aktivitaeten/?lead={self.lead.id}')
        types = [a['typ'] for a in resp.json()['results']]
        assert 'STAGE_GEAENDERT' in types

    def test_list_all_aktivitaeten(self):
        resp = self.client.get('/api/v1/aktivitaeten/')
        assert resp.status_code == 200

    # --- Wiedervorlagen ---
    def test_create_wiedervorlage(self):
        resp = self.client.post('/api/v1/wiedervorlagen/', {
            'lead': self.lead.id,
            'datum': '2026-05-15',
            'notiz': 'Nochmal anrufen',
        })
        assert resp.status_code == 201
        assert resp.json()['erledigt'] is False

    def test_list_wiedervorlagen_by_lead(self):
        self.client.post('/api/v1/wiedervorlagen/', {'lead': self.lead.id, 'datum': '2026-05-15'})
        resp = self.client.get(f'/api/v1/wiedervorlagen/?lead={self.lead.id}')
        assert resp.status_code == 200
        assert resp.json()['count'] == 1

    def test_mark_wiedervorlage_erledigt(self):
        create = self.client.post('/api/v1/wiedervorlagen/', {'lead': self.lead.id, 'datum': '2026-05-15'})
        wv_id = create.json()['id']
        resp = self.client.patch(f'/api/v1/wiedervorlagen/{wv_id}/', {'erledigt': True})
        assert resp.status_code == 200
        assert resp.json()['erledigt'] is True

    def test_wiedervorlage_creates_aktivitaet(self):
        self.client.post('/api/v1/wiedervorlagen/', {'lead': self.lead.id, 'datum': '2026-06-01', 'notiz': 'Follow-up'})
        resp = self.client.get(f'/api/v1/aktivitaeten/?lead={self.lead.id}')
        types = [a['typ'] for a in resp.json()['results']]
        assert 'WIEDERVORLAGE' in types


@pytest.mark.django_db
class TestPhase4API:
    """Tests für Phase 4: Team & Zusammenarbeit."""

    def setup_method(self):
        self.client = APIClient()
        self.admin = UserFactory(rolle='ADMIN')
        self.mitarbeiter = UserFactory(rolle='MITARBEITER', first_name='Max', last_name='Müller')
        self.rechercheur = UserFactory(rolle='RECHERCHEUR', first_name='Lisa', last_name='Schmidt')
        self.manager = UserFactory(rolle='MANAGER', first_name='Anna', last_name='Weber')
        self.client.force_authenticate(user=self.admin)
        self.lead = LeadFactory(erfasst_von=self.admin)

    # --- Rollen-Erweiterung ---
    def test_neue_rollen_existieren(self):
        from apps.accounts.models import User
        assert 'RECHERCHEUR' in [c[0] for c in User.Rolle.choices]
        assert 'MANAGER' in [c[0] for c in User.Rolle.choices]

    def test_rechercheur_kann_leads_lesen(self):
        self.client.force_authenticate(user=self.rechercheur)
        resp = self.client.get('/api/v1/leads/')
        assert resp.status_code == 200

    def test_rechercheur_kann_lead_erstellen(self):
        self.client.force_authenticate(user=self.rechercheur)
        resp = self.client.post('/api/v1/leads/', {
            'firmenname': 'Recherche GmbH', 'branche': 'IT', 'ort': 'Berlin',
            'website_modern': 3, 'mobil_optimiert': 3, 'klar_verstaendlich': 3,
        })
        assert resp.status_code == 201

    def test_rechercheur_kann_nicht_aendern(self):
        self.client.force_authenticate(user=self.rechercheur)
        resp = self.client.patch(f'/api/v1/leads/{self.lead.id}/', {'firmenname': 'Geändert'})
        assert resp.status_code == 403

    def test_rechercheur_kann_nicht_loeschen(self):
        self.client.force_authenticate(user=self.rechercheur)
        resp = self.client.delete(f'/api/v1/leads/{self.lead.id}/')
        assert resp.status_code == 403

    def test_manager_hat_vollen_zugriff(self):
        self.client.force_authenticate(user=self.manager)
        resp = self.client.patch(f'/api/v1/leads/{self.lead.id}/', {'firmenname': 'Manager Edit'})
        assert resp.status_code == 200

    def test_ist_manager_property(self):
        assert self.admin.ist_manager is True
        assert self.manager.ist_manager is True
        assert self.mitarbeiter.ist_manager is False
        assert self.rechercheur.ist_manager is False

    # --- Team-Dashboard ---
    def test_team_stats(self):
        LeadFactory(erfasst_von=self.mitarbeiter, pipeline_stage='GEWONNEN')
        LeadFactory(erfasst_von=self.mitarbeiter, pipeline_stage='KONTAKTIERT')
        LeadFactory(erfasst_von=self.admin, pipeline_stage='RECHERCHIERT')
        resp = self.client.get('/api/v1/leads/team-stats/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        # Finde den Mitarbeiter
        ma = next(u for u in data if u['id'] == self.mitarbeiter.id)
        assert ma['erfasste_leads'] == 2
        assert ma['gewonnene_leads'] == 1

    # --- Benachrichtigungen ---
    def test_benachrichtigung_bei_lead_zuweisung(self):
        self.client.post(f'/api/v1/leads/{self.lead.id}/assign/', {'user_id': self.mitarbeiter.id})
        self.client.force_authenticate(user=self.mitarbeiter)
        resp = self.client.get('/api/v1/benachrichtigungen/')
        assert resp.status_code == 200
        assert resp.json()['count'] >= 1
        typen = [n['typ'] for n in resp.json()['results']]
        assert 'LEAD_ZUGEWIESEN' in typen

    def test_ungelesen_count(self):
        self.client.post(f'/api/v1/leads/{self.lead.id}/assign/', {'user_id': self.mitarbeiter.id})
        self.client.force_authenticate(user=self.mitarbeiter)
        resp = self.client.get('/api/v1/benachrichtigungen/ungelesen/')
        assert resp.status_code == 200
        assert resp.json()['count'] >= 1

    def test_alle_gelesen_markieren(self):
        self.client.post(f'/api/v1/leads/{self.lead.id}/assign/', {'user_id': self.mitarbeiter.id})
        self.client.force_authenticate(user=self.mitarbeiter)
        resp = self.client.post('/api/v1/benachrichtigungen/alle-gelesen/')
        assert resp.status_code == 200
        assert resp.json()['updated'] >= 1
        # Nochmal prüfen
        resp2 = self.client.get('/api/v1/benachrichtigungen/ungelesen/')
        assert resp2.json()['count'] == 0

    def test_benachrichtigung_als_gelesen_markieren(self):
        self.client.post(f'/api/v1/leads/{self.lead.id}/assign/', {'user_id': self.mitarbeiter.id})
        self.client.force_authenticate(user=self.mitarbeiter)
        notifs = self.client.get('/api/v1/benachrichtigungen/')
        nid = notifs.json()['results'][0]['id']
        resp = self.client.patch(f'/api/v1/benachrichtigungen/{nid}/', {'gelesen': True})
        assert resp.status_code == 200
        assert resp.json()['gelesen'] is True

    def test_keine_selbst_benachrichtigung(self):
        """Admin weist sich selbst zu → keine Benachrichtigung."""
        self.client.post(f'/api/v1/leads/{self.lead.id}/assign/', {'user_id': self.admin.id})
        resp = self.client.get('/api/v1/benachrichtigungen/')
        assert resp.json()['count'] == 0

    # --- Kommentar-Mentions ---
    def test_mention_erzeugt_benachrichtigung(self):
        self.client.post('/api/v1/kommentare/', {
            'lead': self.lead.id,
            'text': f'Hey @{self.mitarbeiter.username}, schau dir das an!',
        })
        self.client.force_authenticate(user=self.mitarbeiter)
        resp = self.client.get('/api/v1/benachrichtigungen/')
        typen = [n['typ'] for n in resp.json()['results']]
        assert 'MENTION' in typen

    def test_mention_keine_selbst_benachrichtigung(self):
        self.client.post('/api/v1/kommentare/', {
            'lead': self.lead.id,
            'text': f'Notiz für mich @{self.admin.username}',
        })
        resp = self.client.get('/api/v1/benachrichtigungen/')
        # Admin erwähnt sich selbst → keine MENTION-Benachrichtigung
        typen = [n['typ'] for n in resp.json()['results']]
        assert 'MENTION' not in typen

    def test_kommentar_benachrichtigung_an_zugewiesenen(self):
        """Kommentar an einem Lead → Benachrichtigung an zugewiesenen Mitarbeiter."""
        self.lead.zugewiesen_an = self.mitarbeiter
        self.lead.save(update_fields=['zugewiesen_an'])
        self.client.post('/api/v1/kommentare/', {
            'lead': self.lead.id,
            'text': 'Neuer Fortschritt',
        })
        self.client.force_authenticate(user=self.mitarbeiter)
        resp = self.client.get('/api/v1/benachrichtigungen/')
        typen = [n['typ'] for n in resp.json()['results']]
        assert 'KOMMENTAR' in typen

    # --- Import/Export-Historie ---
    def test_export_erstellt_log(self):
        resp = self.client.get('/api/v1/leads/export/')
        assert resp.status_code == 200
        logs = self.client.get('/api/v1/import-export-logs/')
        assert logs.json()['count'] >= 1
        log = logs.json()['results'][0]
        assert log['aktion'] == 'EXPORT'

    def test_import_erstellt_log(self):
        import io
        csv_content = 'FIRMENNAME;BRANCHE;ORT;WEBSITE MODERN? (1-5);MOBIL OPTIMIERT? (1-5);KLAR VERSTÄNDLICH? (1-5)\nTest GmbH;IT;Berlin;3;3;3'
        f = io.BytesIO(csv_content.encode('utf-8'))
        f.name = 'test.csv'
        from django.core.files.uploadedfile import SimpleUploadedFile
        upload = SimpleUploadedFile('test.csv', csv_content.encode('utf-8'), content_type='text/csv')
        resp = self.client.post('/api/v1/leads/import-csv/', {'file': upload}, format='multipart')
        assert resp.status_code == 201
        logs = self.client.get('/api/v1/import-export-logs/')
        log_entry = next(entry for entry in logs.json()['results'] if entry['aktion'] == 'IMPORT')
        assert log_entry['dateiname'] == 'test.csv'
        assert log_entry['anzahl_datensaetze'] == 1

    def test_import_export_log_filter(self):
        self.client.get('/api/v1/leads/export/')
        resp = self.client.get('/api/v1/import-export-logs/?aktion=EXPORT')
        assert resp.json()['count'] >= 1
        resp2 = self.client.get('/api/v1/import-export-logs/?aktion=IMPORT')
        assert resp2.json()['count'] == 0

    # --- User List ---
    def test_user_list(self):
        resp = self.client.get('/api/v1/auth/users/')
        assert resp.status_code == 200
        assert len(resp.json()) >= 4  # admin, mitarbeiter, rechercheur, manager

    # --- Aufgabe-Benachrichtigung ---
    def test_aufgabe_benachrichtigung(self):
        self.client.post('/api/v1/aufgaben/', {
            'lead': self.lead.id,
            'titel': 'Bitte erledigen',
            'zugewiesen_an': self.mitarbeiter.id,
        })
        self.client.force_authenticate(user=self.mitarbeiter)
        resp = self.client.get('/api/v1/benachrichtigungen/')
        typen = [n['typ'] for n in resp.json()['results']]
        assert 'AUFGABE' in typen
