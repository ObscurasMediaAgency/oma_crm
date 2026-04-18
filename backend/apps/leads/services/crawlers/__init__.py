"""
Modulares Crawler-System für verschiedene Datenquellen.

Jede Quelle implementiert BaseCrawler und wird über get_crawler() geladen.
"""
from .base import BaseCrawler, CrawlResult
from .registry import get_crawler, get_verfuegbare_quellen

__all__ = [
    'BaseCrawler',
    'CrawlResult',
    'get_crawler',
    'get_verfuegbare_quellen',
]
