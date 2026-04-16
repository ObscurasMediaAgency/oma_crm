from django.conf import settings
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
    erstellt_am = models.DateTimeField(auto_now_add=True)
    aktualisiert_am = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-datum', '-id']
        verbose_name = 'Lead'
        verbose_name_plural = 'Leads'

    def __str__(self):
        return f'{self.firmenname} ({self.ort})'

    def save(self, *args, **kwargs):
        self._berechne_score()
        super().save(*args, **kwargs)

    def _berechne_score(self):
        """Berechnet den Gesamt-Score als Durchschnitt der drei Bewertungen."""
        scores = [self.website_modern, self.mobil_optimiert, self.klar_verstaendlich]
        if all(s is not None for s in scores):
            avg = sum(scores) / len(scores)
            self.gesamt_score = round(avg, 2)
            # Auto-Potenzial basierend auf Score
            if not self.potenzial:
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
