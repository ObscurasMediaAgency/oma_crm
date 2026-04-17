"""
E-Mail-Extraktor — Extrahiert E-Mail-Adressen aus Website-Impressum.

Crawlt die Website eines Unternehmens und sucht nach E-Mail-Adressen
im Impressum oder auf der Hauptseite.
"""
import logging
import re

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger('apps.leads')

TIMEOUT = 10
USER_AGENT = 'OMA-CRM-Enricher/1.0'

# E-Mail-Regex (vereinfacht, aber robust)
EMAIL_REGEX = re.compile(
    r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}',
)

# Ausschluss-Patterns für generische/unwichtige E-Mails
EXCLUDE_PATTERNS = [
    r'@example\.',
    r'@sentry\.',
    r'@wixpress\.',
    r'noreply@',
    r'no-reply@',
    r'mailer-daemon@',
    r'postmaster@',
    r'webmaster@',
    r'\.png$',
    r'\.jpg$',
    r'\.gif$',
]


def _normalize_url(url: str) -> str:
    """Normalisiert eine URL (fügt https:// hinzu falls nötig)."""
    if not url:
        return ''
    url = url.strip()
    if not url.startswith(('http://', 'https://')):
        url = f'https://{url}'
    return url


def _find_impressum_link(soup: BeautifulSoup, base_url: str) -> str | None:
    """Sucht den Impressum-Link auf einer Seite."""
    keywords = ['impressum', 'imprint', 'legal', 'kontakt', 'contact']

    for link in soup.find_all('a', href=True):
        link_text = (link.get_text() or '').lower().strip()
        href = (link.get('href') or '').lower()

        for kw in keywords:
            if kw in link_text or kw in href:
                raw_href = link['href']
                if raw_href.startswith('http'):
                    return raw_href
                elif raw_href.startswith('/'):
                    from urllib.parse import urljoin
                    return urljoin(base_url, raw_href)
                else:
                    from urllib.parse import urljoin
                    return urljoin(base_url, raw_href)

    return None


def _extract_emails_from_html(html: str) -> list[str]:
    """Extrahiert E-Mail-Adressen aus HTML-Text."""
    # Auch mailto:-Links berücksichtigen
    emails = set()

    # Standard E-Mail-Regex
    for match in EMAIL_REGEX.findall(html):
        email = match.lower().strip()
        # Ausschluss-Patterns prüfen
        if not any(re.search(pat, email) for pat in EXCLUDE_PATTERNS):
            emails.add(email)

    return sorted(emails)


def extract_email(url: str) -> dict:
    """
    Extrahiert E-Mail-Adressen von einer Website.

    Strategie:
    1. Hauptseite laden → E-Mails suchen
    2. Impressum-Link finden → Impressum laden → E-Mails suchen
    3. /impressum und /kontakt direkt probieren

    Returns:
        {
            'emails': ['info@firma.de', ...],
            'quelle': 'impressum' | 'hauptseite' | 'kontakt',
            'fehler': '' | 'Fehlermeldung',
        }
    """
    result: dict = {'emails': [], 'quelle': '', 'fehler': ''}

    url = _normalize_url(url)
    if not url:
        result['fehler'] = 'Keine URL angegeben'
        return result

    headers = {'User-Agent': USER_AGENT}

    try:
        # 1. Hauptseite
        resp = requests.get(url, timeout=TIMEOUT, headers=headers, allow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')

        emails = _extract_emails_from_html(resp.text)
        if emails:
            result['emails'] = emails
            result['quelle'] = 'hauptseite'

        # 2. Impressum-Link suchen
        impressum_url = _find_impressum_link(soup, url)
        if impressum_url:
            try:
                resp2 = requests.get(
                    impressum_url, timeout=TIMEOUT,
                    headers=headers, allow_redirects=True,
                )
                resp2.raise_for_status()
                imp_emails = _extract_emails_from_html(resp2.text)
                if imp_emails:
                    # Impressum-E-Mails bevorzugen
                    all_emails = list(set(result['emails'] + imp_emails))
                    result['emails'] = sorted(all_emails)
                    result['quelle'] = 'impressum'
            except requests.RequestException:
                pass  # Impressum nicht erreichbar, weiter

        # 3. Fallback: /impressum und /kontakt direkt probieren
        if not result['emails']:
            from urllib.parse import urljoin
            for path in ['/impressum', '/kontakt', '/contact', '/imprint']:
                try:
                    fallback_url = urljoin(url, path)
                    resp3 = requests.get(
                        fallback_url, timeout=TIMEOUT,
                        headers=headers, allow_redirects=True,
                    )
                    if resp3.status_code == 200:
                        fb_emails = _extract_emails_from_html(resp3.text)
                        if fb_emails:
                            result['emails'] = fb_emails
                            result['quelle'] = path.strip('/')
                            break
                except requests.RequestException:
                    continue

    except requests.RequestException as e:
        result['fehler'] = str(e)[:500]
        logger.warning('E-Mail-Extraktion fehlgeschlagen: %s — %s', url, e)

    return result
