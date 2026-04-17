"""
OMA CRM — Celery Tasks für die Leads-App.

Async: Webhook-Dispatch, CSV-Export, Website-Scan
Scheduled: Wiedervorlagen prüfen, Cache aufwärmen
"""
import logging

from celery import shared_task

logger = logging.getLogger(__name__)


# ===== Async Tasks =====

@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def dispatch_webhook_async(self, event: str, payload: dict):
    """Webhook-Dispatch als asynchroner Task (Retry bei Netzwerk-Fehlern)."""
    from apps.leads.services.webhooks import dispatch_webhook
    try:
        dispatch_webhook(event, payload)
    except Exception as exc:
        logger.warning('Webhook-Dispatch fehlgeschlagen (Retry %d): %s', self.request.retries, exc)
        raise self.retry(exc=exc)


@shared_task
def scan_website_async(lead_id: int, url: str, user_id: int):
    """Website-Scan als asynchroner Task."""
    from apps.leads.models import Aktivitaet, Lead, WebsiteAnalyse
    from apps.leads.services import scan_website

    try:
        lead = Lead.objects.get(pk=lead_id)
    except Lead.DoesNotExist:
        logger.error('scan_website_async: Lead %d nicht gefunden', lead_id)
        return

    result = scan_website(url)
    from apps.accounts.models import User
    user = User.objects.filter(pk=user_id).first()

    WebsiteAnalyse.objects.create(
        lead=lead, erstellt_von=user, **result,
    )
    Aktivitaet.objects.create(
        lead=lead, typ=Aktivitaet.Typ.WEBSITE_SCAN,
        beschreibung=f'Website-Analyse durchgeführt: {url}',
        benutzer=user,
    )
    logger.info('Async Website-Scan abgeschlossen: lead=%d url=%s', lead_id, url)


@shared_task
def export_leads_csv_async(user_id: int, filter_params: dict):
    """Asynchroner CSV-Export (für große Datenmengen)."""
    import csv
    import io

    from apps.leads.models import Lead

    qs = Lead.objects.select_related('erfasst_von').all()

    if filter_params.get('potenzial'):
        qs = qs.filter(potenzial=filter_params['potenzial'])
    if filter_params.get('branche'):
        qs = qs.filter(branche__icontains=filter_params['branche'])

    output = io.StringIO()
    output.write('\ufeff')
    writer = csv.writer(output, delimiter=';')
    writer.writerow(Lead.EXPORT_HEADERS)

    for nr, lead in enumerate(qs.iterator(), start=1):
        writer.writerow(lead.to_export_row(nr))

    logger.info('Async CSV-Export: %d Leads für User %d', nr, user_id)
    return output.getvalue()


# ===== Scheduled Tasks =====

@shared_task
def check_wiedervorlagen():
    """Prüft fällige Wiedervorlagen und erstellt Benachrichtigungen."""
    from datetime import date

    from apps.leads.models import Benachrichtigung, Wiedervorlage

    heute = date.today()
    faellige = Wiedervorlage.objects.filter(
        datum__lte=heute, erledigt=False,
    ).select_related('lead', 'erstellt_von')

    count = 0
    for wv in faellige:
        if wv.erstellt_von:
            Benachrichtigung.objects.get_or_create(
                empfaenger=wv.erstellt_von,
                typ=Benachrichtigung.Typ.WIEDERVORLAGE,
                lead=wv.lead,
                titel=f'Wiedervorlage fällig: {wv.lead.firmenname}',
                defaults={
                    'nachricht': f'Wiedervorlage vom {wv.datum:%d.%m.%Y}: {wv.notiz[:100]}',
                },
            )
            count += 1

    logger.info('Wiedervorlagen geprüft: %d fällige Benachrichtigungen erstellt', count)
    return count


@shared_task
def warm_stats_cache():
    """Wärmt den Dashboard-Stats-Cache auf."""
    from django.core.cache import cache
    from django.db.models import Count, Q

    from apps.leads.models import Lead

    # Lead Stats
    qs = Lead.objects.all()
    lead_stats = {
        'total': qs.count(),
        'potenzial_hoch': qs.filter(potenzial=Lead.Potenzial.HOCH).count(),
        'potenzial_mittel': qs.filter(potenzial=Lead.Potenzial.MITTEL).count(),
        'potenzial_niedrig': qs.filter(potenzial=Lead.Potenzial.NIEDRIG).count(),
    }
    cache.set('lead_stats', lead_stats, 300)

    # Team Stats
    from apps.accounts.models import User
    users = User.objects.filter(is_active=True).annotate(
        erfasste_leads=Count('leads'),
        zugewiesene_leads_count=Count('zugewiesene_leads'),
        gewonnene_leads=Count(
            'leads', filter=Q(leads__pipeline_stage=Lead.PipelineStage.GEWONNEN)
        ),
    ).values(
        'id', 'username', 'first_name', 'last_name', 'rolle',
        'erfasste_leads', 'zugewiesene_leads_count', 'gewonnene_leads',
    )
    cache.set('team_stats', list(users), 300)

    logger.info('Stats-Cache aufgewärmt')


@shared_task
def run_db_backup():
    """Führt ein automatisches Datenbank-Backup via Management-Command aus."""
    from django.core.management import call_command

    call_command('db_backup', '--retention', '7')
    logger.info('Automatisches DB-Backup durchgeführt')


@shared_task
def send_weekly_report():
    """Versendet wöchentlichen Lead-Report per E-Mail an alle aktiven Manager/Admins."""
    from datetime import timedelta

    from django.core.mail import send_mail
    from django.conf import settings
    from django.db.models import Count, Avg
    from django.utils import timezone

    from apps.accounts.models import User
    from apps.leads.models import Lead

    eine_woche = timezone.now() - timedelta(days=7)

    total = Lead.objects.count()
    neue = Lead.objects.filter(erstellt_am__gte=eine_woche).count()
    gewonnen = Lead.objects.filter(
        pipeline_stage=Lead.PipelineStage.GEWONNEN,
        aktualisiert_am__gte=eine_woche,
    ).count()
    avg_score = Lead.objects.aggregate(avg=Avg('gesamt_score'))['avg'] or 0

    top_branchen = (
        Lead.objects.values('branche')
        .annotate(cnt=Count('id'))
        .order_by('-cnt')[:5]
    )
    branchen_text = '\n'.join(
        f"  - {b['branche'] or 'Unbekannt'}: {b['cnt']} Leads"
        for b in top_branchen
    )

    body = (
        f"OMA CRM — Wöchentlicher Lead-Report\n"
        f"{'=' * 40}\n\n"
        f"Gesamte Leads: {total}\n"
        f"Neue Leads (7 Tage): {neue}\n"
        f"Gewonnene Leads (7 Tage): {gewonnen}\n"
        f"Durchschnitt-Score: {avg_score:.1f}\n\n"
        f"Top-Branchen:\n{branchen_text}\n"
    )

    empfaenger = list(
        User.objects.filter(
            is_active=True,
            rolle__in=[User.Rolle.ADMIN, User.Rolle.MANAGER],
        ).values_list('email', flat=True)
    )
    empfaenger = [e for e in empfaenger if e]

    if empfaenger:
        send_mail(
            subject='OMA CRM — Wöchentlicher Lead-Report',
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=empfaenger,
            fail_silently=True,
        )

    logger.info('Wöchentlicher Report an %d Empfänger gesendet', len(empfaenger))
    return len(empfaenger)
