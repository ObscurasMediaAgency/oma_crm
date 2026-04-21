from django.conf import settings
from django.core.cache import cache
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Lead(models.Model):
    """Firmen-Lead mit Bewertungs-Scores aus der Recherche."""

    class Potenzial(models.TextChoices):
        HOCH = 'HOCH', 'Hoch'
        MITTEL = 'MITTEL', 'Mittel'
        NIEDRIG = 'NIEDRIG', 'Niedrig'

    class PipelineStage(models.TextChoices):
        RECHERCHIERT = 'RECHERCHIERT', 'Recherchiert'
        KONTAKTIERT = 'KONTAKTIERT', 'Kontaktiert'
        TERMIN = 'TERMIN', 'Termin'
        ANGEBOT = 'ANGEBOT', 'Angebot'
        GEWONNEN = 'GEWONNEN', 'Gewonnen'
        VERLOREN = 'VERLOREN', 'Verloren'

    class OptInStatus(models.TextChoices):
        KEINER = 'KEINER', 'Kein Opt-In'
        PENDING = 'PENDING', 'Ausstehend'
        CONFIRMED = 'CONFIRMED', 'Bestätigt'
        DENIED = 'DENIED', 'Abgelehnt'
        EXPIRED = 'EXPIRED', 'Abgelaufen'

    # --- Stammdaten ---
    firmenname = models.CharField(
        max_length=255, verbose_name='FIRMENNAME',
    )
    website = models.URLField(
        blank=True, default='', verbose_name='WEBSITE',
    )
    branche = models.CharField(
        max_length=255, verbose_name='BRANCHE',
    )
    ort = models.CharField(
        max_length=255, verbose_name='ORT',
    )
    plz = models.CharField(
        max_length=10, blank=True, default='', verbose_name='PLZ',
    )
    strasse = models.CharField(
        max_length=255, blank=True, default='', verbose_name='STRASSE',
    )
    hausnummer = models.CharField(
        max_length=20, blank=True, default='', verbose_name='HAUSNUMMER',
    )
    telefon = models.CharField(
        max_length=50, blank=True, default='', verbose_name='TELEFON',
    )
    ansprechpartner = models.CharField(
        max_length=255, blank=True, default='', verbose_name='ANSPRECHPARTNER',
    )
    email_kontakt = models.CharField(
        max_length=255, blank=True, default='', verbose_name='E-MAIL / KONTAKT',
    )

    # --- Bewertung (1-5) ---
    website_modern = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='WEBSITE MODERN? (1-5)',
    )
    mobil_optimiert = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='MOBIL OPTIMIERT? (1-5)',
    )
    klar_verstaendlich = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='KLAR VERSTÄNDLICH? (1-5)',
    )

    # --- Auswertung ---
    social_media = models.BooleanField(
        default=False, verbose_name='SOCIAL MEDIA',
    )
    gesamt_score = models.DecimalField(
        max_digits=4, decimal_places=2, editable=False,
        verbose_name='GESAMT-SCORE',
    )
    potenzial = models.CharField(
        max_length=10, choices=Potenzial.choices,
        blank=True, default='', verbose_name='POTENZIAL',
    )

    # --- Meta ---
    datum = models.DateField(
        auto_now_add=True, verbose_name='DATUM',
    )
    erfasst_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='leads',
        verbose_name='ERFASST VON',
    )
    zugewiesen_an = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='zugewiesene_leads',
        verbose_name='ZUGEWIESEN AN',
    )
    pipeline_stage = models.CharField(
        max_length=20,
        choices=PipelineStage.choices,
        default=PipelineStage.RECHERCHIERT,
        verbose_name='PIPELINE-STAGE',
    )

    # --- Opt-In (Phase 7: Lead Machine) ---
    opt_in_status = models.CharField(
        max_length=10,
        choices=OptInStatus.choices,
        default=OptInStatus.KEINER,
        verbose_name='OPT-IN STATUS',
    )
    opt_in_token = models.CharField(
        max_length=64, blank=True, null=True,
        unique=True, default=None,
        verbose_name='OPT-IN TOKEN',
    )
    opt_in_gesendet_am = models.DateTimeField(
        null=True, blank=True,
        verbose_name='OPT-IN GESENDET AM',
    )
    opt_in_bestaetigt_am = models.DateTimeField(
        null=True, blank=True,
        verbose_name='OPT-IN BESTÄTIGT AM',
    )
    crawl_job = models.ForeignKey(
        'CrawlJob', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='leads',
        verbose_name='CRAWL-JOB',
    )
    crawl_quelle = models.CharField(
        max_length=50, blank=True, default='',
        verbose_name='QUELLE (z.B. OSM, manuell)',
    )

    erstellt_am = models.DateTimeField(auto_now_add=True)
    aktualisiert_am = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-datum', '-id']
        verbose_name = 'Lead'
        verbose_name_plural = 'Leads'

    def __str__(self):
        return f'{self.firmenname} ({self.ort})'

    @staticmethod
    def _invalidate_stats_cache() -> None:
        cache.delete_many(['lead_stats', 'team_stats', 'lead_machine_stats'])

    def save(self, *args, **kwargs):
        self._berechne_score()
        super().save(*args, **kwargs)
        self._invalidate_stats_cache()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        self._invalidate_stats_cache()

    def _berechne_score(self):
        """Berechnet den Gesamt-Score als Durchschnitt der drei Bewertungen."""
        scores = [self.website_modern, self.mobil_optimiert, self.klar_verstaendlich]
        if all(s is not None for s in scores):
            avg = sum(scores) / len(scores)
            self.gesamt_score = round(avg, 2)
            # Potenzial immer basierend auf Score aktualisieren
            if avg <= 2.5:
                self.potenzial = self.Potenzial.HOCH
            elif avg <= 3.5:
                self.potenzial = self.Potenzial.MITTEL
            else:
                self.potenzial = self.Potenzial.NIEDRIG

    # --- Export-Feldnamen (UPPERCASE) ---
    EXPORT_HEADERS = [
        'NR',
        'FIRMENNAME',
        'WEBSITE',
        'BRANCHE',
        'ORT',
        'ANSPRECHPARTNER',
        'E-MAIL / KONTAKT',
        'WEBSITE MODERN? (1-5)',
        'MOBIL OPTIMIERT? (1-5)',
        'KLAR VERSTÄNDLICH? (1-5)',
        'SOCIAL MEDIA',
        'GESAMT-SCORE',
        'POTENZIAL',
        'DATUM',
        'ERFASST VON',
    ]

    def to_export_row(self, nr: int) -> list:
        """Gibt eine Zeile für den CSV/Excel-Export zurück."""
        return [
            nr,
            self.firmenname,
            self.website,
            self.branche,
            self.ort,
            self.ansprechpartner,
            self.email_kontakt,
            self.website_modern,
            self.mobil_optimiert,
            self.klar_verstaendlich,
            'JA' if self.social_media else 'NEIN',
            str(self.gesamt_score),
            self.potenzial,
            self.datum.strftime('%d.%m.%Y') if self.datum else '',
            str(self.erfasst_von) if self.erfasst_von else '',
        ]


class Kommentar(models.Model):
    """Kommentar / Notiz zu einem Lead."""
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='kommentare',
    )
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='kommentare',
    )
    text = models.TextField()
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Kommentar'
        verbose_name_plural = 'Kommentare'


class Aufgabe(models.Model):
    """Todo / Aufgabe pro Lead mit Deadline und Zuweisung."""

    class Status(models.TextChoices):
        OFFEN = 'OFFEN', 'Offen'
        IN_ARBEIT = 'IN_ARBEIT', 'In Arbeit'
        ERLEDIGT = 'ERLEDIGT', 'Erledigt'

    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='aufgaben',
    )
    titel = models.CharField(max_length=255)
    beschreibung = models.TextField(blank=True, default='')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OFFEN,
    )
    deadline = models.DateField(null=True, blank=True)
    zugewiesen_an = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='aufgaben',
    )
    erstellt_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='erstellte_aufgaben',
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)
    aktualisiert_am = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['deadline', '-erstellt_am']
        verbose_name = 'Aufgabe'
        verbose_name_plural = 'Aufgaben'

    def __str__(self):
        return f'{self.titel} ({self.get_status_display()})'


class EmailVorlage(models.Model):
    """E-Mail-Template mit Platzhaltern für Erst-Kontakt."""
    name = models.CharField(max_length=255, unique=True)
    betreff = models.CharField(max_length=255)
    text = models.TextField(
        help_text='Platzhalter: {firmenname}, {ansprechpartner}, {branche}, {ort}',
    )
    erstellt_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='email_vorlagen',
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)
    aktualisiert_am = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'E-Mail-Vorlage'
        verbose_name_plural = 'E-Mail-Vorlagen'

    def __str__(self):
        return self.name

    def render(self, lead: Lead) -> dict:
        """Ersetzt Platzhalter mit Lead-Daten."""
        context = {
            'firmenname': lead.firmenname,
            'ansprechpartner': lead.ansprechpartner or lead.firmenname,
            'branche': lead.branche,
            'ort': lead.ort,
        }
        return {
            'betreff': self.betreff.format(**context),
            'text': self.text.format(**context),
        }


class Aktivitaet(models.Model):
    """Audit-Trail: Wer hat was wann an einem Lead getan."""

    class Typ(models.TextChoices):
        ERSTELLT = 'ERSTELLT', 'Lead erstellt'
        AKTUALISIERT = 'AKTUALISIERT', 'Lead aktualisiert'
        STAGE_GEAENDERT = 'STAGE_GEAENDERT', 'Pipeline-Stage geändert'
        KOMMENTAR = 'KOMMENTAR', 'Kommentar hinzugefügt'
        AUFGABE = 'AUFGABE', 'Aufgabe erstellt'
        ZUGEWIESEN = 'ZUGEWIESEN', 'Lead zugewiesen'
        KONTAKTIERT = 'KONTAKTIERT', 'Kontakt hergestellt'
        WIEDERVORLAGE = 'WIEDERVORLAGE', 'Wiedervorlage erstellt'
        EMAIL = 'EMAIL', 'E-Mail gesendet'
        WEBSITE_SCAN = 'WEBSITE_SCAN', 'Website analysiert'

    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='aktivitaeten',
    )
    typ = models.CharField(max_length=20, choices=Typ.choices)
    beschreibung = models.TextField()
    benutzer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='aktivitaeten',
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Aktivität'
        verbose_name_plural = 'Aktivitäten'

    def __str__(self):
        return f'{self.get_typ_display()} – {self.lead.firmenname}'


class Wiedervorlage(models.Model):
    """Erinnerung für Follow-up zu einem Lead."""
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='wiedervorlagen',
    )
    datum = models.DateField()
    notiz = models.TextField(blank=True, default='')
    erledigt = models.BooleanField(default=False)
    erstellt_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='wiedervorlagen',
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['datum']
        verbose_name = 'Wiedervorlage'
        verbose_name_plural = 'Wiedervorlagen'

    def __str__(self):
        return f'Wiedervorlage {self.datum} – {self.lead.firmenname}'


class Benachrichtigung(models.Model):
    """In-App-Benachrichtigung für Benutzer."""

    class Typ(models.TextChoices):
        LEAD_ZUGEWIESEN = 'LEAD_ZUGEWIESEN', 'Lead zugewiesen'
        KOMMENTAR = 'KOMMENTAR', 'Neuer Kommentar'
        MENTION = 'MENTION', 'Erwähnung in Kommentar'
        STAGE_GEAENDERT = 'STAGE_GEAENDERT', 'Pipeline-Stage geändert'
        AUFGABE = 'AUFGABE', 'Neue Aufgabe'
        WIEDERVORLAGE = 'WIEDERVORLAGE', 'Wiedervorlage fällig'

    empfaenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='benachrichtigungen',
    )
    typ = models.CharField(max_length=20, choices=Typ.choices)
    titel = models.CharField(max_length=255)
    nachricht = models.TextField()
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='benachrichtigungen',
    )
    gelesen = models.BooleanField(default=False)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Benachrichtigung'
        verbose_name_plural = 'Benachrichtigungen'

    def __str__(self):
        return f'{self.get_typ_display()} → {self.empfaenger}'


class ImportExportLog(models.Model):
    """Protokoll aller Import/Export-Vorgänge."""

    class Aktion(models.TextChoices):
        IMPORT = 'IMPORT', 'CSV-Import'
        EXPORT = 'EXPORT', 'CSV-Export'

    benutzer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='import_export_logs',
    )
    aktion = models.CharField(max_length=10, choices=Aktion.choices)
    dateiname = models.CharField(max_length=255, blank=True, default='')
    anzahl_datensaetze = models.PositiveIntegerField(default=0)
    anzahl_fehler = models.PositiveIntegerField(default=0)
    details = models.TextField(blank=True, default='')
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Import/Export-Log'
        verbose_name_plural = 'Import/Export-Logs'

    def __str__(self):
        return f'{self.get_aktion_display()} von {self.benutzer} ({self.erstellt_am:%d.%m.%Y %H:%M})'


class WebsiteAnalyse(models.Model):
    """Ergebnis einer automatischen Website-Analyse."""
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='website_analysen',
    )
    url = models.URLField()
    ssl_gueltig = models.BooleanField(default=False)
    mobil_optimiert = models.BooleanField(default=False)
    ladezeit_ms = models.PositiveIntegerField(null=True, blank=True)
    hat_viewport_meta = models.BooleanField(default=False)
    hat_impressum = models.BooleanField(default=False)
    hat_datenschutz = models.BooleanField(default=False)
    seo_titel = models.CharField(max_length=500, blank=True, default='')
    seo_description = models.CharField(max_length=1000, blank=True, default='')
    fehler = models.TextField(blank=True, default='')
    erstellt_am = models.DateTimeField(auto_now_add=True)
    erstellt_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Website-Analyse'
        verbose_name_plural = 'Website-Analysen'

    def __str__(self):
        return f'Analyse {self.url} ({self.erstellt_am:%d.%m.%Y})'


class EmailNachricht(models.Model):
    """Gesendete E-Mail, zugeordnet zu einem Lead."""
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='emails',
    )
    an = models.EmailField()
    betreff = models.CharField(max_length=500)
    text = models.TextField()
    gesendet_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    gesendet_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-gesendet_am']
        verbose_name = 'E-Mail-Nachricht'
        verbose_name_plural = 'E-Mail-Nachrichten'

    def __str__(self):
        return f'E-Mail an {self.an}: {self.betreff[:50]}'


class Webhook(models.Model):
    """Webhook-Registrierung für externe Systeme."""

    class Event(models.TextChoices):
        LEAD_ERSTELLT = 'lead.erstellt', 'Lead erstellt'
        LEAD_AKTUALISIERT = 'lead.aktualisiert', 'Lead aktualisiert'
        LEAD_GELOESCHT = 'lead.geloescht', 'Lead gelöscht'
        STAGE_GEAENDERT = 'stage.geaendert', 'Pipeline-Stage geändert'
        KOMMENTAR_ERSTELLT = 'kommentar.erstellt', 'Kommentar erstellt'

    url = models.URLField()
    event = models.CharField(max_length=30, choices=Event.choices)
    secret = models.CharField(max_length=255, blank=True, default='')
    aktiv = models.BooleanField(default=True)
    erstellt_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Webhook'
        verbose_name_plural = 'Webhooks'
        unique_together = ['url', 'event']

    def __str__(self):
        return f'Webhook {self.get_event_display()} → {self.url}'


class WebhookLog(models.Model):
    """Log eines Webhook-Aufrufs."""
    webhook = models.ForeignKey(
        Webhook, on_delete=models.CASCADE,
        related_name='logs',
    )
    event = models.CharField(max_length=30)
    payload = models.JSONField()
    status_code = models.PositiveIntegerField(null=True, blank=True)
    response_body = models.TextField(blank=True, default='')
    erfolg = models.BooleanField(default=False)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Webhook-Log'
        verbose_name_plural = 'Webhook-Logs'

    def __str__(self):
        return f'Webhook-Log {self.event} ({self.status_code})'


class ApiKey(models.Model):
    """API-Key für externen Zugriff (REST API v2)."""
    name = models.CharField(max_length=255)
    key = models.CharField(max_length=64, unique=True, db_index=True)
    benutzer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='api_keys',
    )
    aktiv = models.BooleanField(default=True)
    letzter_zugriff = models.DateTimeField(null=True, blank=True)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'API-Key'
        verbose_name_plural = 'API-Keys'

    def __str__(self):
        return f'API-Key "{self.name}" ({self.benutzer})'


def lead_datei_upload_path(instance, filename):
    """Upload-Pfad: lead_dateien/<lead_id>/<filename>."""
    return f'lead_dateien/{instance.lead_id}/{filename}'


class LeadDatei(models.Model):
    """Datei-Anhang (Angebote, Verträge, etc.) pro Lead."""

    class Kategorie(models.TextChoices):
        ANGEBOT = 'ANGEBOT', 'Angebot'
        VERTRAG = 'VERTRAG', 'Vertrag'
        RECHNUNG = 'RECHNUNG', 'Rechnung'
        KORRESPONDENZ = 'KORRESPONDENZ', 'Korrespondenz'
        SONSTIGES = 'SONSTIGES', 'Sonstiges'

    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='dateien',
    )
    datei = models.FileField(upload_to=lead_datei_upload_path)
    name = models.CharField(max_length=255)
    kategorie = models.CharField(
        max_length=20, choices=Kategorie.choices,
        default=Kategorie.SONSTIGES,
    )
    groesse = models.PositiveIntegerField(
        help_text='Dateigröße in Bytes',
    )
    mime_type = models.CharField(max_length=100, blank=True, default='')
    hochgeladen_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='hochgeladene_dateien',
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Lead-Datei'
        verbose_name_plural = 'Lead-Dateien'

    def __str__(self):
        return f'{self.name} ({self.get_kategorie_display()})'


class GespeicherterFilter(models.Model):
    """Gespeicherte Filter-Presets pro User."""

    name = models.CharField(max_length=100)
    benutzer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='gespeicherte_filter',
    )
    filter_config = models.JSONField(
        help_text='JSON mit Filter-Parametern (z.B. {"potenzial": "HOCH", "branche": "IT"})',
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)
    aktualisiert_am = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Gespeicherter Filter'
        verbose_name_plural = 'Gespeicherte Filter'
        unique_together = ['benutzer', 'name']

    def __str__(self):
        return f'{self.name} ({self.benutzer})'


# ===== Phase 7: Lead Machine =====


class CrawlJob(models.Model):
    """Crawl-Job für automatische Lead-Generierung über verschiedene Quellen."""

    class Status(models.TextChoices):
        AUSSTEHEND = 'AUSSTEHEND', 'Ausstehend'
        LAEUFT = 'LAEUFT', 'Läuft'
        ABGESCHLOSSEN = 'ABGESCHLOSSEN', 'Abgeschlossen'
        FEHLGESCHLAGEN = 'FEHLGESCHLAGEN', 'Fehlgeschlagen'

    class Quelle(models.TextChoices):
        OSM = 'OSM', 'OpenStreetMap'
        GELBE_SEITEN = 'GELBE_SEITEN', 'Gelbe Seiten'

    branche = models.CharField(max_length=255, verbose_name='Branche')
    region = models.CharField(
        max_length=255, verbose_name='Region (Stadt/PLZ)',
    )
    radius_km = models.PositiveIntegerField(
        default=10, verbose_name='Radius in km',
    )
    quelle = models.CharField(
        max_length=30,
        choices=Quelle.choices,
        default=Quelle.GELBE_SEITEN,
        verbose_name='Datenquelle',
    )
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.AUSSTEHEND,
    )
    gefundene_firmen = models.PositiveIntegerField(default=0)
    neue_leads = models.PositiveIntegerField(default=0)
    duplikate = models.PositiveIntegerField(default=0)
    fehler_details = models.TextField(blank=True, default='')
    auto_enrich = models.BooleanField(
        default=True,
        verbose_name='Auto-Anreicherung (Website-Scan + E-Mail)',
    )
    auto_outreach = models.BooleanField(
        default=False,
        verbose_name='Automatisch Opt-In-Mail senden',
    )
    email_vorlage = models.ForeignKey(
        'EmailVorlage', on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='E-Mail-Vorlage für Opt-In',
    )
    erstellt_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='crawl_jobs',
    )
    gestartet_am = models.DateTimeField(null=True, blank=True)
    abgeschlossen_am = models.DateTimeField(null=True, blank=True)
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-erstellt_am']
        verbose_name = 'Crawl-Job'
        verbose_name_plural = 'Crawl-Jobs'

    def __str__(self):
        return f'Crawl: {self.branche} in {self.region} ({self.get_status_display()})'

    @staticmethod
    def _invalidate_stats_cache() -> None:
        cache.delete('lead_machine_stats')

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self._invalidate_stats_cache()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        self._invalidate_stats_cache()


class CrawlSchedule(models.Model):
    """Wiederkehrender Crawl-Job (z.B. "Jeden Montag: Gastronomie in München")."""

    class Intervall(models.TextChoices):
        TAEGLICH = 'TAEGLICH', 'Täglich'
        WOECHENTLICH = 'WOECHENTLICH', 'Wöchentlich'
        MONATLICH = 'MONATLICH', 'Monatlich'

    name = models.CharField(max_length=255)
    branche = models.CharField(max_length=255)
    region = models.CharField(max_length=255)
    radius_km = models.PositiveIntegerField(default=10)
    intervall = models.CharField(
        max_length=20, choices=Intervall.choices,
        default=Intervall.WOECHENTLICH,
    )
    auto_enrich = models.BooleanField(default=True)
    auto_outreach = models.BooleanField(default=False)
    email_vorlage = models.ForeignKey(
        'EmailVorlage', on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    aktiv = models.BooleanField(default=True)
    letzter_lauf = models.DateTimeField(null=True, blank=True)
    naechster_lauf = models.DateTimeField(null=True, blank=True)
    erstellt_von = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='crawl_schedules',
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Crawl-Schedule'
        verbose_name_plural = 'Crawl-Schedules'

    def __str__(self):
        return f'{self.name} ({self.get_intervall_display()})'
