"""
Opt-In Service — Double Opt-In Verwaltung für DSGVO-konforme Lead-Kontaktierung.

Generiert Tokens, versendet Bestätigungs-Mails und verarbeitet Bestätigungen.
"""
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

logger = logging.getLogger('apps.leads')

OPT_IN_TOKEN_LENGTH = 48
OPT_IN_EXPIRY_DAYS = 7


def generate_opt_in_token() -> str:
    """Generiert einen kryptografisch sicheren Opt-In-Token."""
    return secrets.token_urlsafe(OPT_IN_TOKEN_LENGTH)


def send_opt_in_email(lead, email_vorlage=None) -> bool:
    """
    Versendet eine Opt-In-Mail an den Lead.

    Args:
        lead: Lead-Instanz mit email_kontakt
        email_vorlage: Optionale EmailVorlage-Instanz

    Returns:
        True bei Erfolg, False bei Fehler
    """
    from apps.leads.models import Lead

    if not lead.email_kontakt:
        logger.warning('Opt-In: Keine E-Mail für Lead %d (%s)', lead.id, lead.firmenname)
        return False

    # Token generieren
    token = generate_opt_in_token()
    lead.opt_in_token = token
    lead.opt_in_status = Lead.OptInStatus.PENDING
    lead.opt_in_gesendet_am = timezone.now()
    lead.save(update_fields=['opt_in_token', 'opt_in_status', 'opt_in_gesendet_am'])

    # Bestätigungs-URL bauen
    base_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:4200')
    confirm_url = f'{base_url}/opt-in/bestaetigen/{token}'
    deny_url = f'{base_url}/opt-in/ablehnen/{token}'

    # E-Mail-Text
    if email_vorlage:
        rendered = email_vorlage.render(lead)
        betreff = rendered['betreff']
        text = rendered['text']
        # Opt-In-Links anhängen
        text += (
            f'\n\n---\n'
            f'Um unsere E-Mails zu erhalten, bestätigen Sie bitte:\n'
            f'{confirm_url}\n\n'
            f'Falls Sie keine weiteren E-Mails wünschen:\n'
            f'{deny_url}\n\n'
            f'Dieser Link ist {OPT_IN_EXPIRY_DAYS} Tage gültig.\n'
        )
    else:
        betreff = f'Kontaktanfrage von OMA CRM — Bestätigung erforderlich'
        text = (
            f'Sehr geehrte Damen und Herren bei {lead.firmenname},\n\n'
            f'wir möchten Sie gerne über unsere Dienstleistungen informieren.\n\n'
            f'Um unsere E-Mails zu erhalten, bestätigen Sie bitte hier:\n'
            f'{confirm_url}\n\n'
            f'Falls Sie keine weiteren E-Mails wünschen:\n'
            f'{deny_url}\n\n'
            f'Dieser Link ist {OPT_IN_EXPIRY_DAYS} Tage gültig.\n\n'
            f'Mit freundlichen Grüßen\n'
            f'Ihr OMA CRM Team\n'
        )

    # E-Mail-Adresse extrahieren (kann "name@domain.de" oder "Max Mustermann <name@domain.de>" sein)
    email_to = lead.email_kontakt.strip()
    if ',' in email_to:
        email_to = email_to.split(',')[0].strip()
    if ';' in email_to:
        email_to = email_to.split(';')[0].strip()

    try:
        send_mail(
            subject=betreff,
            message=text,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email_to],
            fail_silently=False,
        )
        logger.info('Opt-In Mail gesendet: Lead %d → %s', lead.id, email_to)
        return True
    except Exception as e:
        logger.error('Opt-In Mail fehlgeschlagen: Lead %d → %s: %s', lead.id, email_to, e)
        return False


def confirm_opt_in(token: str) -> dict:
    """
    Bestätigt ein Opt-In anhand des Tokens.

    Returns:
        {'success': True/False, 'firmenname': '...', 'error': '...'}
    """
    from apps.leads.models import Aktivitaet, Lead

    try:
        lead = Lead.objects.get(opt_in_token=token)
    except Lead.DoesNotExist:
        return {'success': False, 'firmenname': '', 'error': 'Ungültiger Token'}

    # Ablauf prüfen
    if lead.opt_in_gesendet_am:
        expiry = lead.opt_in_gesendet_am + timedelta(days=OPT_IN_EXPIRY_DAYS)
        if timezone.now() > expiry:
            lead.opt_in_status = Lead.OptInStatus.EXPIRED
            lead.save(update_fields=['opt_in_status'])
            return {'success': False, 'firmenname': lead.firmenname, 'error': 'Link abgelaufen'}

    # Bereits verarbeitet?
    if lead.opt_in_status in (Lead.OptInStatus.CONFIRMED, Lead.OptInStatus.DENIED):
        return {'success': False, 'firmenname': lead.firmenname, 'error': 'Bereits verarbeitet'}

    # Bestätigen
    lead.opt_in_status = Lead.OptInStatus.CONFIRMED
    lead.opt_in_bestaetigt_am = timezone.now()
    lead.pipeline_stage = Lead.PipelineStage.KONTAKTIERT
    lead.save(update_fields=['opt_in_status', 'opt_in_bestaetigt_am', 'pipeline_stage'])

    Aktivitaet.objects.create(
        lead=lead,
        typ=Aktivitaet.Typ.KONTAKTIERT,
        beschreibung='Double Opt-In bestätigt — Lead automatisch auf "Kontaktiert" gesetzt',
        benutzer=None,
    )

    logger.info('Opt-In bestätigt: Lead %d (%s)', lead.id, lead.firmenname)
    return {'success': True, 'firmenname': lead.firmenname, 'error': ''}


def deny_opt_in(token: str) -> dict:
    """
    Lehnt ein Opt-In ab.

    Returns:
        {'success': True/False, 'firmenname': '...', 'error': '...'}
    """
    from apps.leads.models import Lead

    try:
        lead = Lead.objects.get(opt_in_token=token)
    except Lead.DoesNotExist:
        return {'success': False, 'firmenname': '', 'error': 'Ungültiger Token'}

    lead.opt_in_status = Lead.OptInStatus.DENIED
    lead.pipeline_stage = Lead.PipelineStage.VERLOREN
    lead.save(update_fields=['opt_in_status', 'pipeline_stage'])

    logger.info('Opt-In abgelehnt: Lead %d (%s)', lead.id, lead.firmenname)
    return {'success': True, 'firmenname': lead.firmenname, 'error': ''}
