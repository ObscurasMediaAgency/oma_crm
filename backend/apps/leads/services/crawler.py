"""
OSM Overpass API Crawler — Findet Unternehmen nach Branche + Region.

Verwendet die kostenlose Overpass API (OpenStreetMap) um Firmen mit
Name, Adresse, Website, Telefon und Branche zu extrahieren.
"""
import logging
from typing import TypedDict

import requests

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


class CrawlResult(TypedDict):
    firmenname: str
    website: str
    telefon: str
    email: str
    strasse: str
    hausnummer: str
    plz: str
    ort: str
    branche: str
    osm_id: str


def _build_overpass_query(branche: str, region: str, radius_km: int) -> str:
    """Baut eine Overpass-QL-Query basierend auf Branche + Region."""
    # OSM-Tags für die Branche ermitteln
    branche_lower = branche.lower().strip()
    osm_tags = BRANCHEN_MAPPING.get(branche_lower)

    if not osm_tags:
        # Fallback: Suche nach Name-Tag mit Branchenbegriff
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

    # Tag-Filter aufbauen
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


def _parse_element(element: dict, branche: str) -> CrawlResult | None:
    """Parst ein OSM-Element in ein CrawlResult."""
    tags = element.get('tags', {})
    name = tags.get('name', '').strip()

    if not name:
        return None

    # Adress-Tags
    strasse = tags.get('addr:street', '')
    hausnummer = tags.get('addr:housenumber', '')
    plz = tags.get('addr:postcode', '')
    ort = tags.get('addr:city', '')

    return CrawlResult(
        firmenname=name,
        website=tags.get('website', tags.get('contact:website', '')),
        telefon=tags.get('phone', tags.get('contact:phone', '')),
        email=tags.get('email', tags.get('contact:email', '')),
        strasse=strasse,
        hausnummer=hausnummer,
        plz=plz,
        ort=ort or tags.get('addr:suburb', ''),
        branche=branche,
        osm_id=f"{element.get('type', 'node')}/{element.get('id', '')}",
    )


def crawl_osm(branche: str, region: str, radius_km: int = 10) -> list[CrawlResult]:
    """
    Crawlt die Overpass API nach Unternehmen.

    Args:
        branche: Deutsche Branchenbezeichnung (z.B. "Gastronomie", "Friseur")
        region: Stadt oder Region (z.B. "München", "Berlin")
        radius_km: Suchradius in km (wird für area-basierte Suche nicht direkt genutzt)

    Returns:
        Liste von CrawlResult-Dicts
    """
    query = _build_overpass_query(branche, region, radius_km)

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
        parsed = _parse_element(element, branche)
        if parsed:
            results.append(parsed)

    logger.info(
        'OSM Crawl: %d Elemente gefunden, %d mit Namen — Branche=%s Region=%s',
        len(elements), len(results), branche, region,
    )
    return results


def get_verfuegbare_branchen() -> list[dict[str, str]]:
    """Gibt die verfügbaren Branchen-Kategorien zurück."""
    return [
        {'key': key, 'label': key.capitalize(), 'tags': ', '.join(tags)}
        for key, tags in sorted(BRANCHEN_MAPPING.items())
    ]
