"""
OMA CRM — Celery Tasks für die Leads-App.

Async: Webhook-Dispatch, CSV-Export, Website-Scan, Crawl, Enrich, Opt-In
Scheduled: Wiedervorlagen prüfen, Cache aufwärmen, Crawl-Scheduler, Opt-In-Ablauf
"""
import logging
from datetime import timedelta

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


# ===== Phase 7: Lead Machine Tasks =====


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def run_crawl_job(self, crawl_job_id: int):
    """
    Führt einen Crawl-Job aus:
    1. Quelle auswählen (OSM, Gelbe Seiten, ...)
    2. Crawl durchführen
    3. Duplikate filtern
    4. Neue Leads erstellen
    5. Optional: Auto-Anreicherung starten
    6. Optional: Opt-In-Mails senden
    """
    from django.utils import timezone

    from apps.leads.models import Aktivitaet, CrawlJob, Lead
    from apps.leads.services.crawlers import get_crawler

    try:
        job = CrawlJob.objects.get(pk=crawl_job_id)
    except CrawlJob.DoesNotExist:
        logger.error('CrawlJob %d nicht gefunden', crawl_job_id)
        return

    job.status = CrawlJob.Status.LAEUFT
    job.gestartet_am = timezone.now()
    job.save(update_fields=['status', 'gestartet_am'])

    neue_leads = 0
    duplikate = 0

    try:
        # 1. Crawler für die gewählte Quelle laden
        crawler = get_crawler(job.quelle)
        quelle_label = job.get_quelle_display()

        # 2. Crawl durchführen
        results = crawler.crawl(job.branche, job.region, job.radius_km)
        job.gefundene_firmen = len(results)

        for index, result in enumerate(results, start=1):
            try:
                firmenname = result['firmenname']
                ort = result.get('ort', '') or job.region

                # Duplikat-Check (Firmenname + Ort)
                exists = Lead.objects.filter(
                    firmenname__iexact=firmenname,
                    ort__iexact=ort,
                ).exists()

                if exists:
                    duplikate += 1
                else:
                    # Neuen Lead erstellen
                    website = result.get('website', '')
                    if website and not website.startswith(('http://', 'https://')):
                        website = f'https://{website}'

                    lead = Lead(
                        firmenname=firmenname,
                        website=website,
                        branche=job.branche,
                        ort=ort,
                        plz=result.get('plz', ''),
                        strasse=result.get('strasse', ''),
                        hausnummer=result.get('hausnummer', ''),
                        telefon=result.get('telefon', ''),
                        ansprechpartner='',
                        email_kontakt=result.get('email', ''),
                        website_modern=3,  # Neutral-Wert
                        mobil_optimiert=3,
                        klar_verstaendlich=3,
                        pipeline_stage=Lead.PipelineStage.RECHERCHIERT,
                        erfasst_von=job.erstellt_von,
                        crawl_job=job,
                        crawl_quelle=job.quelle,
                    )
                    lead.save()
                    neue_leads += 1

                    Aktivitaet.objects.create(
                        lead=lead,
                        typ=Aktivitaet.Typ.ERSTELLT,
                        beschreibung=(
                            f'Lead automatisch erstellt via Crawl-Job #{job.id} '
                            f'({quelle_label})'
                        ),
                        benutzer=job.erstellt_von,
                    )

                    # Auto-Anreicherung starten
                    if job.auto_enrich and lead.website:
                        enrich_lead.delay(lead.id, job.erstellt_von_id)

                    # Auto-Outreach starten (nur wenn E-Mail vorhanden)
                    if job.auto_outreach and lead.email_kontakt:
                        send_opt_in_mail.delay(lead.id, job.email_vorlage_id)

                # Fortschritt regelmäßig persistieren, damit UI live Werte sieht.
                if index % 10 == 0:
                    job.neue_leads = neue_leads
                    job.duplikate = duplikate
                    job.save(update_fields=['neue_leads', 'duplikate'])

            except Exception as entry_exc:
                logger.warning(
                    'CrawlJob %d: Eintrag übersprungen (%d/%d): %s',
                    crawl_job_id,
                    index,
                    len(results),
                    entry_exc,
                )
                duplikate += 1
                continue

        job.neue_leads = neue_leads
        job.duplikate = duplikate
        job.status = CrawlJob.Status.ABGESCHLOSSEN
        job.abgeschlossen_am = timezone.now()
        job.save(update_fields=[
            'gefundene_firmen', 'neue_leads', 'duplikate',
            'status', 'abgeschlossen_am',
        ])

        logger.info(
            'CrawlJob %d abgeschlossen: %d gefunden, %d neu, %d Duplikate (Quelle: %s)',
            crawl_job_id, len(results), neue_leads, duplikate, quelle_label,
        )

    except Exception as exc:
        job.status = CrawlJob.Status.FEHLGESCHLAGEN
        job.fehler_details = str(exc)[:1000]
        job.abgeschlossen_am = timezone.now()
        job.save(update_fields=['status', 'fehler_details', 'abgeschlossen_am'])
        logger.error('CrawlJob %d fehlgeschlagen: %s', crawl_job_id, exc)
        # Retry nur sinnvoll, wenn noch keine Ergebnisse verarbeitet wurden.
        if neue_leads == 0 and duplikate == 0 and self.request.retries < self.max_retries:
            raise self.retry(exc=exc)


@shared_task
def enrich_lead(lead_id: int, user_id: int | None = None):
    """
    Reichert einen Lead automatisch an:
    1. Website scannen (SSL, Mobile, SEO)
    2. E-Mail aus Impressum extrahieren
    3. Score aktualisieren
    """
    from apps.leads.models import Aktivitaet, Lead, WebsiteAnalyse
    from apps.leads.services import scan_website
    from apps.leads.services.email_extractor import extract_email

    try:
        lead = Lead.objects.get(pk=lead_id)
    except Lead.DoesNotExist:
        logger.error('enrich_lead: Lead %d nicht gefunden', lead_id)
        return

    from apps.accounts.models import User
    user = User.objects.filter(pk=user_id).first() if user_id else None

    # 1. Website scannen
    if lead.website:
        scan_result = scan_website(lead.website)

        WebsiteAnalyse.objects.create(
            lead=lead, erstellt_von=user, **scan_result,
        )

        # Score basierend auf Scan-Ergebnissen aktualisieren
        score_modern = 4 if scan_result.get('ssl_gueltig') else 2
        score_mobil = 4 if scan_result.get('mobil_optimiert') else 2
        ladezeit = scan_result.get('ladezeit_ms')
        score_klar = 4 if (ladezeit and ladezeit < 3000) else 2

        lead.website_modern = score_modern
        lead.mobil_optimiert = score_mobil
        lead.klar_verstaendlich = score_klar
        lead.potenzial = ''  # Reset für Auto-Berechnung
        lead.save()

        # 2. E-Mail extrahieren (falls noch keine vorhanden)
        if not lead.email_kontakt:
            email_result = extract_email(lead.website)
            if email_result['emails']:
                lead.email_kontakt = email_result['emails'][0]
                lead.save(update_fields=['email_kontakt'])

        Aktivitaet.objects.create(
            lead=lead,
            typ=Aktivitaet.Typ.WEBSITE_SCAN,
            beschreibung='Auto-Anreicherung: Website gescannt, Score aktualisiert',
            benutzer=user,
        )

    logger.info('Lead %d angereichert: score=%s potenzial=%s', lead.id, lead.gesamt_score, lead.potenzial)


@shared_task
def send_opt_in_mail(lead_id: int, vorlage_id: int | None = None):
    """Sendet eine Opt-In-Mail an einen Lead."""
    from apps.leads.models import EmailVorlage, Lead
    from apps.leads.services.opt_in import send_opt_in_email

    try:
        lead = Lead.objects.get(pk=lead_id)
    except Lead.DoesNotExist:
        logger.error('send_opt_in_mail: Lead %d nicht gefunden', lead_id)
        return

    vorlage = None
    if vorlage_id:
        vorlage = EmailVorlage.objects.filter(pk=vorlage_id).first()

    success = send_opt_in_email(lead, vorlage)
    if success:
        logger.info('Opt-In Mail gesendet: Lead %d', lead_id)
    else:
        logger.warning('Opt-In Mail fehlgeschlagen: Lead %d', lead_id)

    return success


@shared_task
def check_expired_opt_ins():
    """Prüft und markiert abgelaufene Opt-In-Tokens."""
    from datetime import timedelta

    from django.utils import timezone

    from apps.leads.models import Lead
    from apps.leads.services.opt_in import OPT_IN_EXPIRY_DAYS

    cutoff = timezone.now() - timedelta(days=OPT_IN_EXPIRY_DAYS)
    expired = Lead.objects.filter(
        opt_in_status=Lead.OptInStatus.PENDING,
        opt_in_gesendet_am__lt=cutoff,
    )
    count = expired.update(opt_in_status=Lead.OptInStatus.EXPIRED)
    logger.info('Abgelaufene Opt-Ins: %d markiert', count)
    return count


@shared_task
def run_scheduled_crawls():
    """Prüft und startet fällige geplante Crawl-Jobs."""
    from django.utils import timezone

    from apps.leads.models import CrawlJob, CrawlSchedule

    now = timezone.now()
    faellige = CrawlSchedule.objects.filter(
        aktiv=True,
        naechster_lauf__lte=now,
    )

    count = 0
    for schedule in faellige:
        # Neuen CrawlJob erstellen
        job = CrawlJob.objects.create(
            branche=schedule.branche,
            region=schedule.region,
            radius_km=schedule.radius_km,
            auto_enrich=schedule.auto_enrich,
            auto_outreach=schedule.auto_outreach,
            email_vorlage=schedule.email_vorlage,
            erstellt_von=schedule.erstellt_von,
        )

        # Job starten
        run_crawl_job.delay(job.id)

        # Nächsten Lauf berechnen
        schedule.letzter_lauf = now
        if schedule.intervall == CrawlSchedule.Intervall.TAEGLICH:
            schedule.naechster_lauf = now + timedelta(days=1)
        elif schedule.intervall == CrawlSchedule.Intervall.WOECHENTLICH:
            schedule.naechster_lauf = now + timedelta(weeks=1)
        else:  # MONATLICH
            schedule.naechster_lauf = now + timedelta(days=30)
        schedule.save(update_fields=['letzter_lauf', 'naechster_lauf'])

        count += 1

    logger.info('Scheduled Crawls: %d Jobs gestartet', count)
    return count
