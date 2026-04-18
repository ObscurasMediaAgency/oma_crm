"""
Gelbe Seiten Crawler — Headless-Browser-basiert via Playwright.

Extrahiert Firmenname, Telefon, E-Mail und Website-URL von gelbeseiten.de.
E-Mail und Website sind hinter Buttons versteckt und erfordern Klick-Interaktion.
"""
import logging
import re
import time
from urllib.parse import quote_plus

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
# Pause zwischen Seitenaufrufen (Rate-Limiting)
PAGE_DELAY_SECONDS = 2
# Timeout für Seitenlade-Vorgänge
PAGE_TIMEOUT_MS = 30000


class GelbeSeitenCrawler(BaseCrawler):
    """
    Crawler für gelbeseiten.de via Playwright Headless-Browser.

    E-Mail- und Website-URLs sind hinter JavaScript-Buttons versteckt
    und werden per Klick-Interaktion aufgelöst.
    """

    QUELLE = 'GELBE_SEITEN'

    def crawl(self, branche: str, region: str, radius_km: int = 10) -> list[CrawlResult]:
        from playwright.sync_api import sync_playwright

        suchbegriff = self._resolve_suchbegriff(branche)
        results: list[CrawlResult] = []

        logger.info(
            'Gelbe Seiten Crawl gestartet: "%s" in "%s"',
            suchbegriff, region,
        )

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36'
                ),
                viewport={'width': 1920, 'height': 1080},
                locale='de-DE',
            )
            page = context.new_page()

            try:
                for page_num in range(1, MAX_PAGES + 1):
                    url = self._build_search_url(suchbegriff, region, page_num)
                    logger.debug('Gelbe Seiten: Lade Seite %d — %s', page_num, url)

                    page.goto(url, timeout=PAGE_TIMEOUT_MS, wait_until='domcontentloaded')
                    # Cookie-Banner akzeptieren (nur beim ersten Aufruf)
                    if page_num == 1:
                        self._dismiss_cookie_banner(page)

                    # Warten bis Ergebnisse geladen sind
                    page.wait_for_selector(
                        '#gs_treffer article, .mod-Treffer, [data-wipe-name="Ergebnis"]',
                        timeout=10000,
                    )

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

                    time.sleep(PAGE_DELAY_SECONDS)

            except Exception as e:
                logger.error('Gelbe Seiten Crawl Fehler: %s', e)
                # Teilresultate trotzdem zurückgeben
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
        """Klickt den Cookie-Banner weg, falls vorhanden."""
        try:
            selectors = [
                'button[id*="accept"]',
                'button[class*="accept"]',
                '[data-testid="uc-accept-all-button"]',
                '#cmpbntyestxt',
                '.cmpboxbtn.cmpboxbtnyes',
                'button:has-text("Alle akzeptieren")',
                'button:has-text("Akzeptieren")',
                'button:has-text("Zustimmen")',
            ]
            for selector in selectors:
                btn = page.query_selector(selector)
                if btn and btn.is_visible():
                    btn.click()
                    page.wait_for_timeout(1000)
                    return
        except Exception:
            pass  # Kein Cookie-Banner vorhanden

    def _parse_search_results(self, page, branche: str, region: str) -> list[CrawlResult]:
        """Parst alle Firmeneinträge auf der aktuellen Suchergebnisseite."""
        results: list[CrawlResult] = []

        # Gelbe Seiten Treffer-Container identifizieren
        articles = page.query_selector_all(
            '#gs_treffer article, .mod-Treffer, [data-wipe-name="Ergebnis"]'
        )

        for article in articles:
            try:
                result = self._parse_single_entry(page, article, branche, region)
                if result:
                    results.append(result)
            except Exception as e:
                logger.debug('Gelbe Seiten: Eintrag-Parse-Fehler: %s', e)
                continue

        return results

    def _parse_single_entry(self, page, article, branche: str, region: str) -> CrawlResult | None:
        """Parst einen einzelnen Firmeneintrag und klickt versteckte Daten frei."""
        # Firmenname extrahieren
        name_el = article.query_selector(
            'h2 a, [data-wipe-name="Titel"] a, .mod-Treffer--name a'
        )
        firmenname = name_el.inner_text().strip() if name_el else ''
        if not firmenname:
            return None

        # Detail-URL für Quellen-ID
        detail_href = name_el.get_attribute('href') if name_el else ''
        quelle_id = detail_href or ''

        # Adresse extrahieren
        adresse = self._extract_address(article)

        # Telefon (direkt sichtbar im Klartext)
        telefon = self._extract_phone(article)

        # E-Mail und Website sind hinter Buttons versteckt
        email = self._click_and_extract_email(page, article)
        website = self._click_and_extract_website(page, article)

        return CrawlResult(
            firmenname=firmenname,
            website=website,
            telefon=telefon,
            email=email,
            strasse=adresse.get('strasse', ''),
            hausnummer=adresse.get('hausnummer', ''),
            plz=adresse.get('plz', ''),
            ort=adresse.get('ort', '') or region,
            branche=branche,
            quelle_id=quelle_id,
        )

    @staticmethod
    def _extract_address(article) -> dict[str, str]:
        """Extrahiert Adressdaten aus dem Eintrag."""
        result = {'strasse': '', 'hausnummer': '', 'plz': '', 'ort': ''}

        addr_el = article.query_selector(
            '[data-wipe-name="Adresse"], .mod-Treffer--adresse, address, .mod-AdresseKompworakt'
        )
        if not addr_el:
            return result

        text = addr_el.inner_text().strip()
        if not text:
            return result

        # Typisches Format: "Musterstr. 12, 80331 München"
        # oder mehrzeilig: "Musterstr. 12\n80331 München"
        lines = [l.strip() for l in re.split(r'[,\n]', text) if l.strip()]

        if len(lines) >= 2:
            # Erste Zeile: Straße + Hausnummer
            street_match = re.match(r'^(.+?)\s+(\d+\s*[a-zA-Z]?)$', lines[0])
            if street_match:
                result['strasse'] = street_match.group(1).strip()
                result['hausnummer'] = street_match.group(2).strip()
            else:
                result['strasse'] = lines[0]

            # Zweite Zeile: PLZ + Ort
            plz_match = re.match(r'^(\d{5})\s+(.+)$', lines[-1])
            if plz_match:
                result['plz'] = plz_match.group(1)
                result['ort'] = plz_match.group(2).strip()
            else:
                result['ort'] = lines[-1]
        elif lines:
            # Alles in einer Zeile
            full_match = re.match(r'^(.+?),?\s*(\d{5})\s+(.+)$', lines[0])
            if full_match:
                result['strasse'] = full_match.group(1).strip()
                result['plz'] = full_match.group(2)
                result['ort'] = full_match.group(3).strip()

        return result

    @staticmethod
    def _extract_phone(article) -> str:
        """Extrahiert die Telefonnummer (direkt sichtbar)."""
        phone_el = article.query_selector(
            '[data-wipe-name="Telefonnummer"], .mod-Treffer--telefon, '
            'a[href^="tel:"], [class*="telefon"], [class*="phone"]'
        )
        if phone_el:
            href = phone_el.get_attribute('href') or ''
            if href.startswith('tel:'):
                return href[4:].strip()
            text = phone_el.inner_text().strip()
            # Telefonnummer bereinigen
            cleaned = re.sub(r'[^\d+\-/\s()]', '', text)
            if cleaned and len(cleaned) >= 6:
                return cleaned.strip()
        return ''

    @staticmethod
    def _click_and_extract_email(page, article) -> str:
        """Klickt den E-Mail-Button und extrahiert die Adresse."""
        try:
            # Verschiedene Selektoren für den E-Mail-Button
            email_btn = article.query_selector(
                'button[data-wipe-name="E-Mail"], '
                '[data-wipe-name="E-Mail"] button, '
                'a[data-wipe-name="E-Mail"], '
                'button:has-text("E-Mail"), '
                '[class*="email"] button, '
                '[class*="mail"] button, '
                '[data-email], '
                '.mod-Treffer--ctaEmail'
            )
            if not email_btn:
                return ''

            # Button klicken um E-Mail sichtbar zu machen
            email_btn.scroll_into_view_if_needed()
            email_btn.click()
            page.wait_for_timeout(800)

            # Nach dem Klick: E-Mail aus verschiedenen Stellen extrahieren
            # 1. Prüfe ob ein mailto:-Link erschienen ist
            mailto_el = article.query_selector('a[href^="mailto:"]')
            if mailto_el:
                href = mailto_el.get_attribute('href') or ''
                email = href.replace('mailto:', '').split('?')[0].strip()
                if '@' in email:
                    return email

            # 2. Prüfe data-Attribute
            data_email = email_btn.get_attribute('data-email') or ''
            if '@' in data_email:
                return data_email

            # 3. Regex im umgebenden HTML
            parent = article.inner_html()
            emails = re.findall(
                r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}',
                parent,
            )
            # Filtere offensichtlichen Müll
            valid_emails = [
                e for e in emails
                if not any(x in e.lower() for x in ['noreply', 'example', 'sentry', 'wix', '.png', '.jpg'])
            ]
            if valid_emails:
                return valid_emails[0]

        except Exception as e:
            logger.debug('Gelbe Seiten: E-Mail-Extraktion fehlgeschlagen: %s', e)

        return ''

    @staticmethod
    def _click_and_extract_website(page, article) -> str:
        """Klickt den Website-Button und extrahiert die URL."""
        try:
            # Verschiedene Selektoren für den Website-Button
            web_btn = article.query_selector(
                'button[data-wipe-name="Website"], '
                '[data-wipe-name="Website"] button, '
                'a[data-wipe-name="Website"], '
                'button:has-text("Website"), '
                'button:has-text("Webseite"), '
                '[class*="website"] button, '
                '[class*="homepage"] button, '
                '.mod-Treffer--ctaWebseite, '
                'a[data-webseite]'
            )
            if not web_btn:
                return ''

            # Prüfe ob es bereits ein Link ist
            href = web_btn.get_attribute('href') or ''
            if href and href.startswith('http') and 'gelbeseiten.de' not in href:
                return href

            # Button klicken
            web_btn.scroll_into_view_if_needed()
            web_btn.click()
            page.wait_for_timeout(800)

            # Nach dem Klick: URL extrahieren
            # 1. Prüfe data-Attribute
            data_url = web_btn.get_attribute('data-webseite') or web_btn.get_attribute('data-url') or ''
            if data_url and data_url.startswith('http'):
                return data_url

            # 2. Suche nach neu erschienenen externen Links
            links = article.query_selector_all('a[href^="http"]')
            for link in links:
                link_href = link.get_attribute('href') or ''
                if link_href and 'gelbeseiten.de' not in link_href:
                    return link_href

            # 3. Prüfe ob ein neues Fenster/Tab geöffnet wurde
            # (Playwright fängt das im gleichen Kontext ab)

        except Exception as e:
            logger.debug('Gelbe Seiten: Website-Extraktion fehlgeschlagen: %s', e)

        return ''

    @staticmethod
    def _has_next_page(page) -> bool:
        """Prüft ob eine nächste Ergebnisseite existiert."""
        next_btn = page.query_selector(
            'a[data-wipe-name="Weiter"], '
            '.mod-LoadMore a, '
            'a:has-text("Weiter"), '
            'a:has-text("nächste"), '
            '[class*="pagination"] a:last-child'
        )
        return next_btn is not None and next_btn.is_visible()
