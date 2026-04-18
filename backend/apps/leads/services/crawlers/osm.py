"""
OSM Overpass API Crawler — Findet Unternehmen nach Branche + Region.

Verwendet die kostenlose Overpass API (OpenStreetMap) um Firmen mit
Name, Adresse, Website, Telefon und Branche zu extrahieren.

Hinweis: OSM enthält nur selten Website/E-Mail-Daten (~5-15% der Einträge).
Für bessere Kontaktdaten ggf. Gelbe Seiten oder Google Places verwenden.
"""
import logging

import requests

from .base import BaseCrawler, CrawlResult

logger = logging.getLogger('apps.leads')

OVERPASS_URL = 'https://overpass-api.de/api/interpreter'
TIMEOUT = 60

# Mapping deutscher Branchennamen → OSM-Tags
BRANCHEN_MAPPING: dict[str, list[str]] = {
    'gastronomie': ['amenity=restaurant', 'amenity=cafe', 'amenity=bar', 'amenity=fast_food'],
    'restaurant': ['amenity=restaurant'],
    'cafe': ['amenity=cafe'],
    'bar': ['amenity=bar'],
    'hotel': ['tourism=hotel', 'tourism=guest_house'],
    'einzelhandel': ['shop=*'],
    'supermarkt': ['shop=supermarket', 'shop=convenience'],
    'bäckerei': ['shop=bakery'],
    'friseur': ['shop=hairdresser'],
    'apotheke': ['amenity=pharmacy'],
    'arzt': ['amenity=doctors', 'amenity=clinic'],
    'zahnarzt': ['amenity=dentist'],
    'werkstatt': ['shop=car_repair'],
    'autohaus': ['shop=car'],
    'fitness': ['leisure=fitness_centre'],
    'handwerk': ['craft=*'],
    'immobilien': ['office=estate_agent'],
    'versicherung': ['office=insurance'],
    'bank': ['amenity=bank'],
    'rechtsanwalt': ['office=lawyer'],
    'steuerberater': ['office=accountant'],
    'architekt': ['office=architect'],
    'it': ['office=it', 'office=company'],
    'büro': ['office=*'],
    'bildung': ['amenity=school', 'amenity=college', 'amenity=university'],
    'kindergarten': ['amenity=kindergarten'],
    'tankstelle': ['amenity=fuel'],
    'optiker': ['shop=optician'],
    'blumen': ['shop=florist'],
    'mode': ['shop=clothes', 'shop=boutique', 'shop=fashion'],
    'möbel': ['shop=furniture'],
    'elektronik': ['shop=electronics', 'shop=computer'],
    'buchhandlung': ['shop=books'],
    'tierarzt': ['amenity=veterinary'],
}


class OsmCrawler(BaseCrawler):
    """Crawler für die kostenlose OSM Overpass API."""

    QUELLE = 'OSM'

    def crawl(self, branche: str, region: str, radius_km: int = 10) -> list[CrawlResult]:
        query = self._build_query(branche, region, radius_km)

        try:
            resp = requests.post(
                OVERPASS_URL,
                data={'data': query},
                timeout=TIMEOUT + 10,
                headers={'User-Agent': 'OMA-CRM-Crawler/1.0'},
            )
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            logger.error('Overpass API Fehler: %s', e)
            raise

        elements = data.get('elements', [])
        results: list[CrawlResult] = []

        for element in elements:
            parsed = self._parse_element(element, branche)
            if parsed:
                results.append(parsed)

        logger.info(
            'OSM Crawl: %d Elemente gefunden, %d mit Namen — Branche=%s Region=%s',
            len(elements), len(results), branche, region,
        )
        return results

    def get_verfuegbare_branchen(self) -> list[dict[str, str]]:
        return [
            {'key': key, 'label': key.capitalize(), 'tags': ', '.join(tags)}
            for key, tags in sorted(BRANCHEN_MAPPING.items())
        ]

    @staticmethod
    def _build_query(branche: str, region: str, radius_km: int) -> str:
        branche_lower = branche.lower().strip()
        osm_tags = BRANCHEN_MAPPING.get(branche_lower)

        if not osm_tags:
            return f"""
            [out:json][timeout:{TIMEOUT}];
            area["name"="{region}"]["admin_level"~"^[4-8]$"]->.a;
            (
              nwr["name"~".",i]["shop"](area.a);
              nwr["name"~".",i]["amenity"](area.a);
              nwr["name"~".",i]["office"](area.a);
              nwr["name"~".",i]["craft"](area.a);
            );
            out center tags;
            """

        filters = []
        for tag in osm_tags:
            key, value = tag.split('=', 1)
            if value == '*':
                filters.append(f'nwr["{key}"](area.a);')
            else:
                filters.append(f'nwr["{key}"="{value}"](area.a);')

        filter_block = '\n          '.join(filters)

        return f"""
        [out:json][timeout:{TIMEOUT}];
        area["name"="{region}"]["admin_level"~"^[4-8]$"]->.a;
        (
          {filter_block}
        );
        out center tags;
        """

    @staticmethod
    def _parse_element(element: dict, branche: str) -> CrawlResult | None:
        tags = element.get('tags', {})
        name = tags.get('name', '').strip()

        if not name:
            return None

        return CrawlResult(
            firmenname=name,
            website=tags.get('website', tags.get('contact:website', '')),
            telefon=tags.get('phone', tags.get('contact:phone', '')),
            email=tags.get('email', tags.get('contact:email', '')),
            strasse=tags.get('addr:street', ''),
            hausnummer=tags.get('addr:housenumber', ''),
            plz=tags.get('addr:postcode', ''),
            ort=tags.get('addr:city', '') or tags.get('addr:suburb', ''),
            branche=branche,
            quelle_id=f"{element.get('type', 'node')}/{element.get('id', '')}",
        )
