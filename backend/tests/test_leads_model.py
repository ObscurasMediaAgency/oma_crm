import pytest
from decimal import Decimal
from apps.leads.models import Lead
from tests.factories import LeadFactory, UserFactory


@pytest.mark.django_db
class TestLeadModel:
    """Tests für das Lead-Datenmodell."""

    def test_create_lead(self):
        lead = LeadFactory(
            firmenname='Test GmbH',
            website_modern=2,
            mobil_optimiert=1,
            klar_verstaendlich=3,
        )
        assert lead.id is not None
        assert lead.firmenname == 'Test GmbH'

    def test_gesamt_score_berechnung(self):
        """Score = Durchschnitt der drei Bewertungen."""
        lead = LeadFactory(
            website_modern=2,
            mobil_optimiert=4,
            klar_verstaendlich=3,
        )
        # (2 + 4 + 3) / 3 = 3.0
        assert lead.gesamt_score == Decimal('3.00')

    def test_potenzial_hoch_bei_niedrigem_score(self):
        """Score ≤ 2.5 → HOCH (schlechte Website = hohes Potenzial)."""
        lead = LeadFactory(
            website_modern=1,
            mobil_optimiert=2,
            klar_verstaendlich=2,
            potenzial='',
        )
        # (1 + 2 + 2) / 3 = 1.67
        assert lead.potenzial == Lead.Potenzial.HOCH

    def test_potenzial_mittel(self):
        """2.5 < Score ≤ 3.5 → MITTEL."""
        lead = LeadFactory(
            website_modern=3,
            mobil_optimiert=3,
            klar_verstaendlich=3,
            potenzial='',
        )
        assert lead.potenzial == Lead.Potenzial.MITTEL

    def test_potenzial_niedrig_bei_hohem_score(self):
        """Score > 3.5 → NIEDRIG (gute Website = wenig Potenzial)."""
        lead = LeadFactory(
            website_modern=5,
            mobil_optimiert=4,
            klar_verstaendlich=5,
            potenzial='',
        )
        assert lead.potenzial == Lead.Potenzial.NIEDRIG

    def test_potenzial_wird_aus_score_berechnet(self):
        """Potenzial wird immer basierend auf dem Score neu berechnet."""
        lead = LeadFactory(
            website_modern=1,
            mobil_optimiert=1,
            klar_verstaendlich=1,
            potenzial='NIEDRIG',
        )
        # Score 1.0 → HOCH (schlechte Website = hohes Potenzial)
        assert lead.potenzial == 'HOCH'

    def test_social_media_default_false(self):
        lead = LeadFactory(social_media=False)
        assert lead.social_media is False

    def test_str_representation(self):
        lead = LeadFactory(firmenname='Müller AG', ort='Berlin')
        assert str(lead) == 'Müller AG (Berlin)'

    def test_export_row(self):
        """to_export_row gibt korrekte UPPERCASE-Daten zurück."""
        lead = LeadFactory(
            firmenname='Export GmbH',
            social_media=True,
            website_modern=3,
            mobil_optimiert=3,
            klar_verstaendlich=3,
        )
        row = lead.to_export_row(nr=1)
        assert row[0] == 1                     # NR
        assert row[1] == 'Export GmbH'         # FIRMENNAME
        assert row[10] == 'JA'                 # SOCIAL MEDIA → "JA"

    def test_export_headers_uppercase(self):
        """Alle Export-Header sind in UPPERCASE."""
        for header in Lead.EXPORT_HEADERS:
            assert header == header.upper(), f'Header "{header}" ist nicht UPPERCASE'

    def test_erfasst_von_zuordnung(self):
        user = UserFactory(username='rechercheur1')
        lead = LeadFactory(erfasst_von=user)
        assert lead.erfasst_von.username == 'rechercheur1'

    def test_ordering_nach_datum_desc(self):
        """Leads werden nach Datum absteigend sortiert."""
        LeadFactory()
        LeadFactory()
        leads = list(Lead.objects.all())
        assert leads[0].id >= leads[-1].id
