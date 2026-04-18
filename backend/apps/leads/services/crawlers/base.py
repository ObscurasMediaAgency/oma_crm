"""Abstrakte Basis für alle Crawler-Implementierungen."""
import abc
import logging
from typing import TypedDict

logger = logging.getLogger('apps.leads')


class CrawlResult(TypedDict):
    """Einheitliches Ergebnis-Format aller Crawler."""
    firmenname: str
    website: str
    telefon: str
    email: str
    strasse: str
    hausnummer: str
    plz: str
    ort: str
    branche: str
    quelle_id: str  # Eindeutige ID der Quelle (z.B. OSM-ID, Gelbe-Seiten-URL)


class BaseCrawler(abc.ABC):
    """
    Abstrakte Basis-Klasse für Crawler.

    Jede Datenquelle (OSM, Gelbe Seiten, Google Places, ...)
    implementiert diese Schnittstelle.
    """

    # Eindeutiger Name der Quelle (wird in Lead.crawl_quelle gespeichert)
    QUELLE: str = ''

    @abc.abstractmethod
    def crawl(self, branche: str, region: str, radius_km: int = 10) -> list[CrawlResult]:
        """
        Sucht Unternehmen nach Branche und Region.

        Args:
            branche: Branchenbezeichnung (z.B. "Friseur", "Gastronomie")
            region: Stadt oder Region (z.B. "München", "Berlin")
            radius_km: Suchradius in km

        Returns:
            Liste von CrawlResult-Dicts mit den gefundenen Daten.
        """

    @abc.abstractmethod
    def get_verfuegbare_branchen(self) -> list[dict[str, str]]:
        """
        Gibt die verfügbaren Branchen-Kategorien dieser Quelle zurück.

        Returns:
            Liste von Dicts mit 'key' und 'label'.
        """
