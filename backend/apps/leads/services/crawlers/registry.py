"""
Crawler-Registry — Mappt Quellennamen auf Crawler-Implementierungen.

Neue Crawler-Quellen hier registrieren.
"""
from .base import BaseCrawler
from .gelbeseiten import GelbeSeitenCrawler
from .osm import OsmCrawler

# Alle verfügbaren Crawler-Quellen
_REGISTRY: dict[str, type[BaseCrawler]] = {
    'OSM': OsmCrawler,
    'GELBE_SEITEN': GelbeSeitenCrawler,
}

# Standard-Quelle für neue Crawl-Jobs
DEFAULT_QUELLE = 'GELBE_SEITEN'


def get_crawler(quelle: str) -> BaseCrawler:
    """
    Gibt eine Crawler-Instanz für die angegebene Quelle zurück.

    Args:
        quelle: Name der Quelle (z.B. 'OSM', 'GELBE_SEITEN')

    Raises:
        ValueError: Wenn die Quelle nicht registriert ist.
    """
    cls = _REGISTRY.get(quelle.upper())
    if cls is None:
        verfuegbar = ', '.join(sorted(_REGISTRY.keys()))
        raise ValueError(
            f'Unbekannte Crawler-Quelle: "{quelle}". '
            f'Verfügbar: {verfuegbar}'
        )
    return cls()


def get_verfuegbare_quellen() -> list[dict[str, str]]:
    """Gibt alle registrierten Quellen zurück."""
    return [
        {'key': key, 'label': key.replace('_', ' ').title()}
        for key in sorted(_REGISTRY.keys())
    ]
