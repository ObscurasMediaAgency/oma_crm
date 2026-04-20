"""
Gelbe Seiten Crawler — Headless-Browser-basiert via Playwright.

Extrahiert Firmenname, Telefon, Website-URL und Adresse von gelbeseiten.de.
Daten sind teilweise base64-kodiert in data-Attributen versteckt:
  - Telefon: data-prg auf .mod-TelefonnummerKompakt__phoneNumber
  - Website: data-webseitelink auf span innerhalb .mod-WebseiteKompakt
  - E-Mail: Nicht direkt auf Listing-Seite verfügbar (nur Detail-Seite)

Anti-Bot-Maßnahmen:
  - Playwright Stealth-Mode (entfernt Bot-Fingerprints)
  - Menschliches Scroll-/Maus-Verhalten
  - Optionale Proxy-Rotation via Webshare API
"""
import base64
import logging
import os
import random
import re
import time
from urllib.parse import quote_plus

import requests

from .base import BaseCrawler, CrawlResult

logger = logging.getLogger('apps.leads')

BASE_URL = 'https://www.gelbeseiten.de'
SEARCH_URL = f'{BASE_URL}/Suche'

# Gelbe Seiten nutzt eigene Branchenkategorien
BRANCHEN_MAPPING: dict[str, str] = {
    'gastronomie': 'Restaurants',
    'restaurant': 'Restaurants',
    'cafe': 'Cafés',
    'bar': 'Bars',
    'hotel': 'Hotels',
    'einzelhandel': 'Einzelhandel',
    'supermarkt': 'Supermärkte',
    'bäckerei': 'Bäckereien',
    'friseur': 'Friseure',
    'apotheke': 'Apotheken',
    'arzt': 'Ärzte',
    'zahnarzt': 'Zahnärzte',
    'werkstatt': 'Autowerkstätten',
    'autohaus': 'Autohäuser',
    'fitness': 'Fitnessstudios',
    'handwerk': 'Handwerker',
    'immobilien': 'Immobilienmakler',
    'hausverwaltung': 'Haus-, Immobilien- und Gebäudeverwaltung',
    'versicherung': 'Versicherungen',
    'bank': 'Banken',
    'rechtsanwalt': 'Rechtsanwälte',
    'steuerberater': 'Steuerberater',
    'architekt': 'Architekten',
    'it': 'IT-Dienstleistungen',
    'büro': 'Büroservice',
    'bildung': 'Bildungseinrichtungen',
    'kindergarten': 'Kindergärten',
    'tankstelle': 'Tankstellen',
    'optiker': 'Optiker',
    'blumen': 'Blumenläden',
    'mode': 'Modegeschäfte',
    'möbel': 'Möbelgeschäfte',
    'elektronik': 'Elektronikfachgeschäfte',
    'buchhandlung': 'Buchhandlungen',
    'tierarzt': 'Tierärzte',
    'maler': 'Maler',
    'elektriker': 'Elektriker',
    'dachdecker': 'Dachdecker',
    'schlüsseldienst': 'Schlüsseldienste',
    'reinigung': 'Reinigungsdienste',
    'umzug': 'Umzugsunternehmen',
    'fotograf': 'Fotografen',
}

# Maximale Seiten pro Crawl (Schutz vor endlosen Requests)
MAX_PAGES = 5
# Timeout für Seitenlade-Vorgänge
PAGE_TIMEOUT_MS = 30000

# Webshare Proxy API
WEBSHARE_API_URL = 'https://proxy.webshare.io/api/v2/proxy/list/'
WEBSHARE_API_KEY = os.environ.get('WEBSHARE_API_KEY', '')

# Realistische User-Agents für Rotation
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:134.0) Gecko/20100101 Firefox/134.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15',
]


def _fetch_webshare_proxies() -> list[dict]:
    """Holt die Proxy-Liste von der Webshare API."""
    if not WEBSHARE_API_KEY:
        return []
    try:
        resp = requests.get(
            WEBSHARE_API_URL,
            headers={'Authorization': f'Token {WEBSHARE_API_KEY}'},
            params={'mode': 'direct', 'page_size': 25},
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get('results', [])
        logger.info('Webshare: %d Proxies geladen', len(results))
        return results
    except requests.RequestException as e:
        logger.warning('Webshare API Fehler: %s — Crawl ohne Proxy', e)
        return []


def _pick_random_proxy(proxies: list[dict]) -> dict | None:
    """Wählt einen zufälligen Proxy aus der Liste."""
    if not proxies:
        return None
    proxy = random.choice(proxies)
    return {
        'server': f"http://{proxy['proxy_address']}:{proxy['port']}",
        'username': proxy.get('username', ''),
        'password': proxy.get('password', ''),
    }


class GelbeSeitenCrawler(BaseCrawler):
    """
    Crawler für gelbeseiten.de via Playwright Headless-Browser.

    Daten werden direkt aus dem DOM extrahiert — Telefon und Website sind
    als base64-Strings in data-Attributen kodiert (data-prg, data-webseitelink).
    E-Mail-Adressen sind nur auf Detail-Seiten verfügbar und werden daher
    vom enrich_lead-Task über die Website/Impressum nachgeholt.
    """

    QUELLE = 'GELBE_SEITEN'

    def crawl(self, branche: str, region: str, radius_km: int = 10) -> list[CrawlResult]:
        from playwright.sync_api import sync_playwright
        from playwright_stealth import Stealth

        suchbegriff = self._resolve_suchbegriff(branche)
        results: list[CrawlResult] = []

        logger.info(
            'Gelbe Seiten Crawl gestartet: "%s" in "%s"',
            suchbegriff, region,
        )

        # Proxy-Liste vorab laden
        proxies = _fetch_webshare_proxies()
        proxy_config = _pick_random_proxy(proxies)
        if proxy_config:
            logger.info('Crawl nutzt Proxy: %s', proxy_config['server'])

        with sync_playwright() as p:
            launch_args = {'headless': True}
            if proxy_config:
                launch_args['proxy'] = proxy_config

            browser = p.chromium.launch(**launch_args)
            context = browser.new_context(
                user_agent=random.choice(USER_AGENTS),
                viewport={
                    'width': random.randint(1280, 1920),
                    'height': random.randint(800, 1080),
                },
                locale='de-DE',
                timezone_id='Europe/Berlin',
                extra_http_headers={'Accept-Language': 'de-DE,de;q=0.9,en;q=0.5'},
            )
            page = context.new_page()

            # Stealth-Mode: Bot-Fingerprints entfernen
            Stealth().apply_stealth_sync(page)

            try:
                for page_num in range(1, MAX_PAGES + 1):
                    url = self._build_search_url(suchbegriff, region, page_num)
                    logger.debug('Gelbe Seiten: Lade Seite %d — %s', page_num, url)

                    page.goto(url, timeout=PAGE_TIMEOUT_MS, wait_until='domcontentloaded')

                    # Menschliche Wartezeit nach Seitenaufruf
                    self._human_delay(page)

                    # Cookie-Banner akzeptieren (nur beim ersten Aufruf)
                    if page_num == 1:
                        self._dismiss_cookie_banner(page)

                    # Menschliches Scrollverhalten simulieren
                    self._human_scroll(page)

                    # Warten bis Ergebnisse geladen sind
                    try:
                        page.wait_for_selector('.mod-Treffer', timeout=10000)
                    except Exception:
                        logger.debug('Gelbe Seiten: Keine Treffer auf Seite %d', page_num)
                        break

                    # Einträge auf der aktuellen Seite parsen
                    page_results = self._parse_search_results(page, branche, region)

                    if not page_results:
                        logger.debug('Gelbe Seiten: Keine Ergebnisse auf Seite %d, beende.', page_num)
                        break

                    results.extend(page_results)
                    logger.debug('Gelbe Seiten: %d Ergebnisse auf Seite %d', len(page_results), page_num)

                    # Prüfen ob weitere Seiten existieren
                    if not self._has_next_page(page):
                        break

                    # Zufällige Pause zwischen Seiten (2-5 Sekunden)
                    time.sleep(random.uniform(2.0, 5.0))

            except Exception as e:
                logger.error('Gelbe Seiten Crawl Fehler: %s', e)
                if not results:
                    raise
            finally:
                context.close()
                browser.close()

        logger.info(
            'Gelbe Seiten Crawl abgeschlossen: %d Ergebnisse — "%s" in "%s"',
            len(results), suchbegriff, region,
        )
        return results

    def get_verfuegbare_branchen(self) -> list[dict[str, str]]:
        return [
            {'key': key, 'label': label}
            for key, label in sorted(BRANCHEN_MAPPING.items())
        ]

    # ── Private Hilfsmethoden ──

    @staticmethod
    def _resolve_suchbegriff(branche: str) -> str:
        """Mappt interne Branchennamen auf Gelbe-Seiten-Suchbegriffe."""
        branche_lower = branche.lower().strip()
        return BRANCHEN_MAPPING.get(branche_lower, branche)

    @staticmethod
    def _build_search_url(suchbegriff: str, region: str, page: int = 1) -> str:
        was = quote_plus(suchbegriff)
        wo = quote_plus(region)
        url = f'{SEARCH_URL}/{was}/{wo}'
        if page > 1:
            url += f'/seite-{page}'
        return url

    @staticmethod
    def _dismiss_cookie_banner(page) -> None:
        """Klickt den consentmanager.net Cookie-Banner weg."""
        try:
            # consentmanager.net CMP — Gelbe Seiten Standard
            for selector in ['#cmpbntyestxt', '.cmpboxbtnyes']:
                btn = page.query_selector(selector)
                if btn and btn.is_visible():
                    btn.click()
                    page.wait_for_timeout(random.randint(1000, 2000))
                    return
        except Exception:
            pass

    @staticmethod
    def _human_delay(page) -> None:
        """Wartet eine zufällige, menschliche Zeitspanne."""
        page.wait_for_timeout(random.randint(1500, 3500))

    @staticmethod
    def _human_scroll(page) -> None:
        """Simuliert menschliches Scroll- und Maus-Verhalten."""
        try:
            # Maus an eine zufällige Position bewegen
            page.mouse.move(
                random.randint(200, 800),
                random.randint(150, 400),
            )
            page.wait_for_timeout(random.randint(300, 800))

            # 2-4 Scroll-Schritte nach unten
            for _ in range(random.randint(2, 4)):
                scroll_amount = random.randint(200, 500)
                page.evaluate(f'window.scrollBy(0, {scroll_amount})')
                page.wait_for_timeout(random.randint(400, 1200))

            # Gelegentlich kurz nach oben scrollen (menschliches Muster)
            if random.random() < 0.3:
                page.evaluate(f'window.scrollBy(0, -{random.randint(50, 150)})')
                page.wait_for_timeout(random.randint(300, 600))

            # Nochmal Maus bewegen
            page.mouse.move(
                random.randint(300, 900),
                random.randint(200, 600),
            )
        except Exception:
            pass  # Scroll-Fehler sind nicht kritisch

    @staticmethod
    def _decode_base64(encoded: str) -> str:
        """Dekodiert einen base64-String (wie in data-prg / data-webseitelink)."""
        if not encoded:
            return ''
        try:
            return base64.b64decode(encoded).decode('utf-8')
        except Exception:
            return ''

    def _parse_search_results(self, page, branche: str, region: str) -> list[CrawlResult]:
        """Parst alle .mod-Treffer-Einträge auf der aktuellen Seite."""
        results: list[CrawlResult] = []
        articles = page.query_selector_all('.mod-Treffer')

        for article in articles:
            try:
                result = self._parse_single_entry(article, branche, region)
                if result:
                    results.append(result)
            except Exception as e:
                logger.debug('Gelbe Seiten: Eintrag-Parse-Fehler: %s', e)
                continue

        return results

    def _parse_single_entry(self, article, branche: str, region: str) -> CrawlResult | None:
        """Parst einen einzelnen .mod-Treffer Firmeneintrag."""
        # ── Firmenname: h2.mod-Treffer__name ──
        name_el = article.query_selector('h2.mod-Treffer__name')
        firmenname = name_el.inner_text().strip() if name_el else ''
        if not firmenname:
            return None

        # ── Detail-URL als Quellen-ID ──
        link_el = article.query_selector('a[href*="/gsbiz/"]')
        quelle_id = link_el.get_attribute('href') if link_el else ''

        # ── Telefon: base64 in data-prg ──
        telefon = self._extract_phone(article)

        # ── Website: base64 in data-webseitelink ──
        website = self._extract_website(article)

        # ── Adresse ──
        adresse = self._extract_address(article)

        return CrawlResult(
            firmenname=firmenname,
            website=website,
            telefon=telefon,
            email='',  # Nicht auf Listing-Seite verfügbar
            strasse=adresse.get('strasse', ''),
            hausnummer=adresse.get('hausnummer', ''),
            plz=adresse.get('plz', ''),
            ort=adresse.get('ort', '') or region,
            branche=branche,
            quelle_id=quelle_id or '',
        )

    def _extract_phone(self, article) -> str:
        """Extrahiert Telefonnummer aus base64-kodiertem data-prg."""
        phone_el = article.query_selector(
            '.mod-TelefonnummerKompakt__phoneNumber'
        )
        if not phone_el:
            return ''
        prg = phone_el.get_attribute('data-prg') or ''
        decoded = self._decode_base64(prg)
        if decoded:
            return decoded.strip()
        # Fallback: sichtbarer Text
        return phone_el.inner_text().strip()

    def _extract_website(self, article) -> str:
        """Extrahiert Website-URL aus base64-kodiertem data-webseitelink."""
        # data-webseitelink liegt auf einem span innerhalb .mod-WebseiteKompakt
        web_el = article.query_selector('span[data-webseitelink]')
        if not web_el:
            return ''
        encoded = web_el.get_attribute('data-webseitelink') or ''
        url = self._decode_base64(encoded)
        if url and url.startswith('http'):
            return url
        return ''

    @staticmethod
    def _extract_address(article) -> dict[str, str]:
        """Extrahiert Adressdaten aus .mod-AdresseKompakt."""
        result = {'strasse': '', 'hausnummer': '', 'plz': '', 'ort': ''}

        # PLZ + Ort aus dem separaten Span
        ort_el = article.query_selector('.mod-AdresseKompakt__adress__ort')
        if ort_el:
            ort_text = ort_el.inner_text().strip()
            plz_match = re.match(r'^(\d{5})\s+(.+)$', ort_text)
            if plz_match:
                result['plz'] = plz_match.group(1)
                result['ort'] = plz_match.group(2).strip()

        # Volle Adresse parsen für Straße + Hausnummer
        addr_el = article.query_selector('.mod-AdresseKompakt__adress-text')
        if not addr_el:
            return result

        full_text = addr_el.inner_text().strip()
        # Format: "Dienerstr. 14 -15, 80331 München (Altstadt) 166 m"
        # Alles vor dem Komma ist Straße + Hausnummer
        comma_parts = full_text.split(',', 1)
        if comma_parts:
            strasse_teil = comma_parts[0].strip()
            # Hausnummer am Ende der Straße (Ziffern, ggf. mit Bindestrich/Buchstabe)
            street_match = re.match(
                r'^(.+?)\s+(\d[\d\s\-/a-zA-Z]*)$', strasse_teil,
            )
            if street_match:
                result['strasse'] = street_match.group(1).strip()
                result['hausnummer'] = street_match.group(2).strip()
            else:
                result['strasse'] = strasse_teil

        return result

    @staticmethod
    def _has_next_page(page) -> bool:
        """Prüft ob eine nächste Ergebnisseite existiert."""
        # Gelbe Seiten zeigt "Mehr Anzeigen (+10)" oder hat Seitenzahlen
        # Auch: "1 - 50 von 1873 Einträgen" Text
        next_link = page.query_selector(
            'a[href*="/seite-"], a:has-text("Mehr Anzeigen")'
        )
        return next_link is not None
