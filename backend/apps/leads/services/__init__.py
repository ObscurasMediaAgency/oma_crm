"""Website-Scanner: Analyse von Websites auf SSL, Mobile-Optimierung, SEO-Basics."""
import logging
import ssl
import socket
import time
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger('apps.leads')

TIMEOUT = 10
USER_AGENT = 'OMA-CRM-Scanner/1.0'


def scan_website(url: str) -> dict:
    """Analysiert eine Website und gibt ein Dict mit Ergebnissen zurück."""
    result = {
        'url': url,
        'ssl_gueltig': False,
        'mobil_optimiert': False,
        'ladezeit_ms': None,
        'hat_viewport_meta': False,
        'hat_impressum': False,
        'hat_datenschutz': False,
        'seo_titel': '',
        'seo_description': '',
        'fehler': '',
    }

    if not url:
        result['fehler'] = 'Keine URL angegeben'
        return result

    # URL normalisieren
    if not url.startswith(('http://', 'https://')):
        url = f'https://{url}'
    result['url'] = url

    # SSL-Check
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        if hostname:
            ctx = ssl.create_default_context()
            with socket.create_connection((hostname, 443), timeout=TIMEOUT) as sock:
                with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    result['ssl_gueltig'] = cert is not None
    except Exception:
        result['ssl_gueltig'] = False

    # HTTP-Request + HTML-Analyse
    try:
        start = time.monotonic()
        resp = requests.get(
            url,
            timeout=TIMEOUT,
            headers={'User-Agent': USER_AGENT},
            allow_redirects=True,
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)
        result['ladezeit_ms'] = elapsed_ms
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, 'html.parser')

        # Viewport-Meta (Mobile-Optimierung)
        viewport = soup.find('meta', attrs={'name': 'viewport'})
        result['hat_viewport_meta'] = viewport is not None
        result['mobil_optimiert'] = viewport is not None

        # SEO-Titel
        title_tag = soup.find('title')
        if title_tag and title_tag.string:
            result['seo_titel'] = title_tag.string.strip()[:500]

        # SEO-Description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            result['seo_description'] = meta_desc['content'].strip()[:1000]

        # Impressum + Datenschutz (Links prüfen)
        text_lower = resp.text.lower()
        result['hat_impressum'] = 'impressum' in text_lower
        result['hat_datenschutz'] = any(
            kw in text_lower for kw in ['datenschutz', 'privacy', 'datenschutzerklärung']
        )

    except requests.RequestException as e:
        result['fehler'] = str(e)[:500]
        logger.warning(f'Website-Scan fehlgeschlagen: {url} – {e}')

    return result
