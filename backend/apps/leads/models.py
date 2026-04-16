from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Lead(models.Model):
    """Firmen-Lead mit Bewertungs-Scores aus der Recherche."""

    class Potenzial(models.TextChoices):
        HOCH = 'HOCH', 'Hoch'
        MITTEL = 'MITTEL', 'Mittel'
        NIEDRIG = 'NIEDRIG', 'Niedrig'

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

    def __str__(self):
        return f'Kommentar von {self.autor} zu {self.lead} ({self.erstellt_am:%d.%m.%Y})'
