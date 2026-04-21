import csv
import io
import logging
import re
from datetime import date, timedelta

from django.db.models import Avg, Count, Q
from django.http import HttpResponse
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Aktivitaet, Aufgabe, Benachrichtigung, EmailVorlage, ImportExportLog, Kommentar, Lead, Wiedervorlage
from .models import WebsiteAnalyse, EmailNachricht, Webhook, WebhookLog, ApiKey
from .models import LeadDatei
from .models import GespeicherterFilter
from .models import CrawlJob, CrawlSchedule
from .serializers import (
    AktivitaetSerializer, AufgabeSerializer, BenachrichtigungSerializer,
    EmailVorlageSerializer, ImportExportLogSerializer,
    KommentarSerializer, LeadListSerializer, LeadSerializer, WiedervorlageSerializer,
    WebsiteAnalyseSerializer, EmailNachrichtSerializer,
    WebhookSerializer, WebhookLogSerializer, ApiKeySerializer,
    LeadDateiSerializer,
    GespeicherterFilterSerializer,
    CrawlJobSerializer, CrawlScheduleSerializer,
)

logger = logging.getLogger('apps.leads')


class IsAdminOrManager(permissions.BasePermission):
    """Nur Admins und Manager haben Zugriff."""
    def has_permission(self, request, view):
        return request.user.ist_manager


class IsNotRechercheur(permissions.BasePermission):
    """Rechercheure dürfen nur lesen und erstellen, nicht ändern/löschen."""
    def has_permission(self, request, view):
        if not request.user.ist_rechercheur:
            return True
        return request.method in ('GET', 'HEAD', 'OPTIONS', 'POST')


def _notify(empfaenger, typ, titel, nachricht, lead=None):
    """Erstellt eine In-App-Benachrichtigung."""
    if empfaenger:
        Benachrichtigung.objects.create(
            empfaenger=empfaenger, typ=typ,
            titel=titel, nachricht=nachricht, lead=lead,
        )


def _extract_mentions(text):
    """Extrahiert @username aus einem Text."""
    return re.findall(r'@(\w+)', text)


@extend_schema(tags=['Leads'])
class LeadViewSet(viewsets.ModelViewSet):
    """
    CRUD + Export für Leads.

    list:   GET    /api/v1/leads/
    create: POST   /api/v1/leads/
    read:   GET    /api/v1/leads/{id}/
    update: PUT    /api/v1/leads/{id}/
    patch:  PATCH  /api/v1/leads/{id}/
    delete: DELETE /api/v1/leads/{id}/
    export: GET    /api/v1/leads/export/
    """
    queryset = Lead.objects.select_related('erfasst_von', 'zugewiesen_an').all()
    permission_classes = [permissions.IsAuthenticated, IsNotRechercheur]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['branche', 'ort', 'potenzial', 'social_media', 'erfasst_von']
    search_fields = ['firmenname', 'branche', 'ort', 'ansprechpartner', 'email_kontakt']
    ordering_fields = ['firmenname', 'gesamt_score', 'potenzial', 'datum', 'ort']
    ordering = ['-datum']

    def get_serializer_class(self):
        if self.action == 'list':
            return LeadListSerializer
        return LeadSerializer

    def _invalidate_stats_cache(self):
        from django.core.cache import cache
        cache.delete_many(['lead_stats', 'team_stats'])

    def perform_create(self, serializer):
        lead = serializer.save(erfasst_von=self.request.user)
        logger.info('Lead erstellt: id=%s firma="%s" von=%s', lead.pk, lead.firmenname, self.request.user)
        self._invalidate_stats_cache()
        Aktivitaet.objects.create(
            lead=lead, typ=Aktivitaet.Typ.ERSTELLT,
            beschreibung=f'Lead "{lead.firmenname}" erstellt.',
            benutzer=self.request.user,
        )
        from .services.webhooks import dispatch_webhook
        dispatch_webhook('lead.erstellt', {
            'lead_id': lead.pk, 'firmenname': lead.firmenname,
            'branche': lead.branche, 'ort': lead.ort,
        })

    def perform_update(self, serializer):
        instance = serializer.instance
        old_stage = instance.pipeline_stage if instance else None
        old_zugewiesen = instance.zugewiesen_an_id if instance else None
        lead = serializer.save()
        logger.info('Lead aktualisiert: id=%s firma="%s" von=%s', lead.pk, lead.firmenname, self.request.user)
        self._invalidate_stats_cache()
        from .services.webhooks import dispatch_webhook
        dispatch_webhook('lead.aktualisiert', {
            'lead_id': lead.pk, 'firmenname': lead.firmenname,
        })
        if lead.pipeline_stage != old_stage:
            Aktivitaet.objects.create(
                lead=lead, typ=Aktivitaet.Typ.STAGE_GEAENDERT,
                beschreibung=f'Pipeline-Stage geändert: {old_stage} → {lead.pipeline_stage}',
                benutzer=self.request.user,
            )
            if lead.zugewiesen_an and lead.zugewiesen_an != self.request.user:
                _notify(
                    lead.zugewiesen_an, Benachrichtigung.Typ.STAGE_GEAENDERT,
                    f'Pipeline-Stage geändert: {lead.firmenname}',
                    f'Stage geändert: {old_stage} → {lead.pipeline_stage}',
                    lead=lead,
                )
        if lead.zugewiesen_an_id != old_zugewiesen:
            Aktivitaet.objects.create(
                lead=lead, typ=Aktivitaet.Typ.ZUGEWIESEN,
                beschreibung=f'Lead zugewiesen an {lead.zugewiesen_an or "niemand"}.',
                benutzer=self.request.user,
            )
            if lead.zugewiesen_an and lead.zugewiesen_an != self.request.user:
                _notify(
                    lead.zugewiesen_an, Benachrichtigung.Typ.LEAD_ZUGEWIESEN,
                    f'Lead zugewiesen: {lead.firmenname}',
                    f'{self.request.user} hat dir den Lead "{lead.firmenname}" zugewiesen.',
                    lead=lead,
                )

    def perform_destroy(self, instance):
        logger.info('Lead gelöscht: id=%s firma="%s" von=%s', instance.pk, instance.firmenname, self.request.user)
        from .services.webhooks import dispatch_webhook
        dispatch_webhook('lead.geloescht', {
            'lead_id': instance.pk, 'firmenname': instance.firmenname,
        })
        super().perform_destroy(instance)
        self._invalidate_stats_cache()

    @action(detail=False, methods=['get'], url_path='export')
    def export_csv(self, request):
        """CSV-Export mit UPPERCASE-Headern."""
        leads = self.filter_queryset(self.get_queryset())

        heute = date.today().strftime('%Y-%m-%d')
        filename = f'leads_export_{heute}.csv'

        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.write('\ufeff')  # BOM für Excel-Kompatibilität

        writer = csv.writer(response, delimiter=';')
        writer.writerow(Lead.EXPORT_HEADERS)

        count = 0
        for nr, lead in enumerate(leads, start=1):
            writer.writerow(lead.to_export_row(nr))
            count = nr

        ImportExportLog.objects.create(
            benutzer=request.user,
            aktion=ImportExportLog.Aktion.EXPORT,
            dateiname=filename,
            anzahl_datensaetze=count,
        )
        logger.info('CSV-Export: %d Leads exportiert von=%s', count, request.user)
        return response

    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        """Statistiken für das Dashboard (cached 60s)."""
        from django.core.cache import cache
        cache_key = 'lead_stats'
        data = cache.get(cache_key)
        if data is None:
            qs = self.get_queryset()
            total = qs.count()
            potenzial_hoch = qs.filter(potenzial=Lead.Potenzial.HOCH).count()
            potenzial_mittel = qs.filter(potenzial=Lead.Potenzial.MITTEL).count()
            potenzial_niedrig = qs.filter(potenzial=Lead.Potenzial.NIEDRIG).count()
            data = {
                'total': total,
                'potenzial_hoch': potenzial_hoch,
                'potenzial_mittel': potenzial_mittel,
                'potenzial_niedrig': potenzial_niedrig,
            }
            cache.set(cache_key, data, 60)
        return Response(data)

    @action(detail=False, methods=['post'], url_path='check-duplicates')
    def check_duplicates(self, request):
        """Prüft ob ähnliche Leads existieren (Firmenname oder Domain)."""
        firmenname = request.data.get('firmenname', '').strip()
        website = request.data.get('website', '').strip()
        exclude_id = request.data.get('exclude_id')

        if not firmenname and not website:
            return Response({'duplicates': []})

        q = Q()
        if firmenname:
            q |= Q(firmenname__icontains=firmenname)
        if website:
            domain = website.lower().replace('https://', '').replace('http://', '').split('/')[0].removeprefix('www.')
            if domain:
                q |= Q(website__icontains=domain)

        qs = Lead.objects.filter(q)
        if exclude_id:
            qs = qs.exclude(pk=exclude_id)

        duplicates = list(qs.values('id', 'firmenname', 'website', 'ort')[:10])
        return Response({'duplicates': duplicates})

    @action(detail=False, methods=['post'], url_path='bulk-delete')
    def bulk_delete(self, request):
        """Mehrere Leads gleichzeitig löschen."""
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'error': 'Keine IDs angegeben.'}, status=status.HTTP_400_BAD_REQUEST)
        deleted_count, _ = Lead.objects.filter(pk__in=ids).delete()
        self._invalidate_stats_cache()
        logger.info('Bulk-Delete: %d Leads gelöscht von=%s', deleted_count, request.user)
        return Response({'deleted': deleted_count})

    @action(detail=False, methods=['post'], url_path='bulk-update')
    def bulk_update_leads(self, request):
        """Mehrere Leads gleichzeitig aktualisieren (z.B. Potenzial setzen)."""
        ids = request.data.get('ids', [])
        updates = request.data.get('updates', {})
        if not ids or not updates:
            return Response({'error': 'IDs und Updates erforderlich.'}, status=status.HTTP_400_BAD_REQUEST)

        allowed_fields = {'potenzial', 'branche', 'ort'}
        clean_updates = {k: v for k, v in updates.items() if k in allowed_fields}
        if not clean_updates:
            return Response({'error': 'Keine gültigen Felder.'}, status=status.HTTP_400_BAD_REQUEST)

        updated = Lead.objects.filter(pk__in=ids).update(**clean_updates)
        self._invalidate_stats_cache()
        logger.info('Bulk-Update: %d Leads aktualisiert (%s) von=%s', updated, clean_updates, request.user)
        return Response({'updated': updated})

    @action(detail=False, methods=['post'], url_path='import-csv')
    def import_csv(self, request):
        """CSV-Import für bestehende Lead-Listen."""
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'Keine Datei hochgeladen.'}, status=status.HTTP_400_BAD_REQUEST)

        if not file.name.endswith('.csv'):
            return Response({'error': 'Nur CSV-Dateien erlaubt.'}, status=status.HTTP_400_BAD_REQUEST)

        if file.size > 5 * 1024 * 1024:
            return Response({'error': 'Datei zu groß (max. 5 MB).'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            content = file.read().decode('utf-8-sig')
        except UnicodeDecodeError:
            try:
                file.seek(0)
                content = file.read().decode('latin-1')
            except Exception:
                return Response({'error': 'Datei konnte nicht gelesen werden.'}, status=status.HTTP_400_BAD_REQUEST)

        reader = csv.DictReader(io.StringIO(content), delimiter=';')

        HEADER_MAP = {
            'FIRMENNAME': 'firmenname',
            'WEBSITE': 'website',
            'BRANCHE': 'branche',
            'ORT': 'ort',
            'ANSPRECHPARTNER': 'ansprechpartner',
            'E-MAIL / KONTAKT': 'email_kontakt',
            'WEBSITE MODERN? (1-5)': 'website_modern',
            'MOBIL OPTIMIERT? (1-5)': 'mobil_optimiert',
            'KLAR VERSTÄNDLICH? (1-5)': 'klar_verstaendlich',
            'SOCIAL MEDIA': 'social_media',
            'POTENZIAL': 'potenzial',
        }

        created = 0
        errors = []
        for row_num, row in enumerate(reader, start=2):
            try:
                data = {}
                for csv_header, field_name in HEADER_MAP.items():
                    value = row.get(csv_header, '').strip()
                    if not value:
                        continue
                    if field_name in ('website_modern', 'mobil_optimiert', 'klar_verstaendlich'):
                        data[field_name] = int(value)
                    elif field_name == 'social_media':
                        data[field_name] = value.upper() in ('JA', 'TRUE', '1', 'YES')
                    else:
                        data[field_name] = value

                required = ['firmenname', 'branche', 'ort', 'website_modern', 'mobil_optimiert', 'klar_verstaendlich']
                missing = [f for f in required if f not in data]
                if missing:
                    errors.append(f'Zeile {row_num}: Pflichtfelder fehlen ({", ".join(missing)})')
                    continue

                lead = Lead(**data, erfasst_von=request.user)
                lead.full_clean()
                lead.save()
                created += 1
            except Exception as e:
                errors.append(f'Zeile {row_num}: {str(e)[:100]}')

        logger.info('CSV-Import: %d erstellt, %d Fehler, von=%s', created, len(errors), request.user)
        ImportExportLog.objects.create(
            benutzer=request.user,
            aktion=ImportExportLog.Aktion.IMPORT,
            dateiname=file.name,
            anzahl_datensaetze=created,
            anzahl_fehler=len(errors),
            details='; '.join(errors[:10]),
        )
        return Response({
            'created': created,
            'errors': errors[:20],
            'total_errors': len(errors),
        }, status=status.HTTP_201_CREATED if created > 0 else status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='set-stage')
    def set_stage(self, request, pk=None):
        """Pipeline-Stage eines Leads ändern."""
        lead = self.get_object()
        new_stage = request.data.get('stage', '').upper()
        valid_stages = [s.value for s in Lead.PipelineStage]
        if new_stage not in valid_stages:
            return Response(
                {'error': f'Ungültige Stage. Erlaubt: {", ".join(valid_stages)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        old_stage = lead.pipeline_stage
        lead.pipeline_stage = new_stage
        lead.save(update_fields=['pipeline_stage', 'aktualisiert_am'])

        Aktivitaet.objects.create(
            lead=lead, typ=Aktivitaet.Typ.STAGE_GEAENDERT,
            beschreibung=f'Pipeline-Stage geändert: {old_stage} → {new_stage}',
            benutzer=request.user,
        )
        logger.info('Stage geändert: lead=%s %s→%s von=%s', lead.pk, old_stage, new_stage, request.user)
        return Response(LeadSerializer(lead).data)

    @action(detail=True, methods=['post'], url_path='assign')
    def assign(self, request, pk=None):
        """Lead einem Benutzer zuweisen."""
        from apps.accounts.models import User
        lead = self.get_object()
        user_id = request.data.get('user_id')
        if user_id:
            try:
                user = User.objects.get(pk=user_id)
            except User.DoesNotExist:
                return Response({'error': 'Benutzer nicht gefunden.'}, status=status.HTTP_404_NOT_FOUND)
            lead.zugewiesen_an = user
            lead.save(update_fields=['zugewiesen_an', 'aktualisiert_am'])
            Aktivitaet.objects.create(
                lead=lead, typ=Aktivitaet.Typ.ZUGEWIESEN,
                beschreibung=f'Lead zugewiesen an {user}.',
                benutzer=request.user,
            )
            if user != request.user:
                _notify(
                    user, Benachrichtigung.Typ.LEAD_ZUGEWIESEN,
                    f'Lead zugewiesen: {lead.firmenname}',
                    f'{request.user} hat dir den Lead "{lead.firmenname}" zugewiesen.',
                    lead=lead,
                )
            logger.info('Lead zugewiesen: lead=%s an=%s von=%s', lead.pk, user, request.user)
        else:
            lead.zugewiesen_an = None
            lead.save(update_fields=['zugewiesen_an', 'aktualisiert_am'])
            Aktivitaet.objects.create(
                lead=lead, typ=Aktivitaet.Typ.ZUGEWIESEN,
                beschreibung='Lead-Zuweisung entfernt.',
                benutzer=request.user,
            )
        return Response(LeadSerializer(lead).data)

    @action(detail=True, methods=['get'], url_path='aktivitaeten')
    def lead_aktivitaeten(self, request, pk=None):
        """Aktivitäten-Log für einen einzelnen Lead."""
        lead = self.get_object()
        aktivitaeten = lead.aktivitaeten.select_related('benutzer').all()[:50]
        return Response(AktivitaetSerializer(aktivitaeten, many=True).data)

    @action(detail=False, methods=['get'], url_path='pipeline-summary')
    def pipeline_summary(self, request):
        """Zusammenfassung: Wie viele Leads pro Pipeline-Stage."""
        stages = Lead.objects.values('pipeline_stage').annotate(count=Count('id'))
        result = {s.value: 0 for s in Lead.PipelineStage}
        for entry in stages:
            result[entry['pipeline_stage']] = entry['count']
        return Response(result)

    @action(detail=False, methods=['get'], url_path='team-stats')
    def team_stats(self, request):
        """Team-Dashboard: Performance pro Mitarbeiter (cached 120s)."""
        from django.core.cache import cache
        cache_key = 'team_stats'
        data = cache.get(cache_key)
        if data is None:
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
            data = list(users)
            cache.set(cache_key, data, 120)
        return Response(data)

    # ===== Phase 2: Analytics-Endpoints =====

    @action(detail=False, methods=['get'], url_path='analytics/score-verteilung')
    def score_verteilung(self, request):
        """Score-Verteilung: Wie viele Leads pro Score-Bereich (1-5)."""
        from django.core.cache import cache
        cache_key = 'analytics_score_verteilung'
        data = cache.get(cache_key)
        if data is None:
            qs = Lead.objects.all()
            buckets = []
            for low, high, label in [(1, 1.99, '1.0-1.9'), (2, 2.99, '2.0-2.9'), (3, 3.99, '3.0-3.9'), (4, 5, '4.0-5.0')]:
                buckets.append({
                    'range': label,
                    'count': qs.filter(gesamt_score__gte=low, gesamt_score__lte=high).count(),
                })
            data = buckets
            cache.set(cache_key, data, 120)
        return Response(data)

    @action(detail=False, methods=['get'], url_path='analytics/trends')
    def trends(self, request):
        """Leads-Trends über Zeit: Anzahl Leads pro Monat (letzte 12 Monate)."""
        from django.core.cache import cache
        from django.db.models.functions import TruncMonth
        cache_key = 'analytics_trends'
        data = cache.get(cache_key)
        if data is None:
            start = date.today() - timedelta(days=365)
            monthly = (
                Lead.objects.filter(datum__gte=start)
                .annotate(monat=TruncMonth('datum'))
                .values('monat')
                .annotate(anzahl=Count('id'))
                .order_by('monat')
            )
            data = [
                {'monat': entry['monat'].strftime('%Y-%m'), 'count': entry['anzahl']}
                for entry in monthly
            ]
            cache.set(cache_key, data, 300)
        return Response(data)

    @action(detail=False, methods=['get'], url_path='analytics/branchen')
    def branchen_analyse(self, request):
        """Branchen-Analyse: Durchschnittliche Scores und Anzahl pro Branche."""
        from django.core.cache import cache
        cache_key = 'analytics_branchen'
        data = cache.get(cache_key)
        if data is None:
            branchen = (
                Lead.objects.exclude(branche='')
                .values('branche')
                .annotate(
                    anzahl=Count('id'),
                    avg_score=Avg('gesamt_score'),
                    potenzial_hoch=Count('id', filter=Q(potenzial=Lead.Potenzial.HOCH)),
                    potenzial_mittel=Count('id', filter=Q(potenzial=Lead.Potenzial.MITTEL)),
                    potenzial_niedrig=Count('id', filter=Q(potenzial=Lead.Potenzial.NIEDRIG)),
                )
                .order_by('-anzahl')
            )
            data = [
                {
                    'branche': b['branche'],
                    'count': b['anzahl'],
                    'avg_score': round(float(b['avg_score'] or 0), 2),
                    'potenzial': {
                        'hoch': b['potenzial_hoch'],
                        'mittel': b['potenzial_mittel'],
                        'niedrig': b['potenzial_niedrig'],
                    },
                }
                for b in branchen
            ]
            cache.set(cache_key, data, 300)
        return Response(data)

    @action(detail=False, methods=['get'], url_path='analytics/regional')
    def regional(self, request):
        """Regional-Analyse: Leads pro Stadt/Ort mit Avg-Score."""
        from django.core.cache import cache
        cache_key = 'analytics_regional'
        data = cache.get(cache_key)
        if data is None:
            orte = (
                Lead.objects.exclude(ort='')
                .values('ort')
                .annotate(
                    anzahl=Count('id'),
                    avg_score=Avg('gesamt_score'),
                )
                .order_by('-anzahl')[:50]
            )
            data = [
                {
                    'ort': o['ort'],
                    'count': o['anzahl'],
                    'avg_score': round(float(o['avg_score'] or 0), 2),
                }
                for o in orte
            ]
            cache.set(cache_key, data, 300)
        return Response(data)

    @action(detail=False, methods=['get'], url_path='analytics/conversion')
    def conversion(self, request):
        """Conversion-Funnel: Pipeline-Stage-Verlauf als Funnel-Daten."""
        from django.core.cache import cache
        cache_key = 'analytics_conversion'
        data = cache.get(cache_key)
        if data is None:
            total = Lead.objects.count()
            stages_order = [
                Lead.PipelineStage.RECHERCHIERT,
                Lead.PipelineStage.KONTAKTIERT,
                Lead.PipelineStage.TERMIN,
                Lead.PipelineStage.ANGEBOT,
                Lead.PipelineStage.GEWONNEN,
            ]
            # Kumulative Berechnung: jede Stage enthält auch alle "weiter fortgeschrittenen"
            data = []
            for i, stage in enumerate(stages_order):
                following_stages = stages_order[i:]
                count = Lead.objects.filter(pipeline_stage__in=[s.value for s in following_stages]).count()
                data.append({
                    'stage': stage.label,
                    'count': count,
                    'prozent': round(count / total * 100, 1) if total else 0,
                })
            cache.set(cache_key, data, 120)
        return Response(data)

    @action(detail=False, methods=['get'], url_path='export-pdf')
    def export_pdf(self, request):
        """Exportiert die aktuelle Lead-Liste als PDF."""
        import io
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet

        qs = self.filter_queryset(self.get_queryset())[:500]

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=15*mm, rightMargin=15*mm)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph('Lead-Export', styles['Title']))
        elements.append(Spacer(1, 6*mm))

        header = ['Firma', 'Ort', 'Branche', 'Score', 'Potenzial', 'Pipeline']
        rows = [header]
        for lead in qs:
            rows.append([
                str(lead.firmenname)[:40],
                str(lead.ort or '')[:25],
                str(lead.branche or '')[:25],
                str(lead.gesamt_score or ''),
                str(lead.get_potenzial_display() if lead.potenzial else ''),
                str(lead.get_pipeline_stage_display() if lead.pipeline_stage else ''),
            ])

        table = Table(rows, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1976d2')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ALIGN', (4, 0), (4, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ]))
        elements.append(table)
        doc.build(elements)

        buf.seek(0)
        from django.http import HttpResponse as DjangoHttpResponse
        response = DjangoHttpResponse(buf.read(), content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="leads_export.pdf"'
        return response

    @action(detail=True, methods=['post'], url_path='render-email')
    def render_email(self, request, pk=None):
        """Rendert eine E-Mail-Vorlage mit den Daten dieses Leads."""
        lead = self.get_object()
        vorlage_id = request.data.get('vorlage_id')
        if not vorlage_id:
            return Response({'error': 'vorlage_id erforderlich.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            vorlage = EmailVorlage.objects.get(pk=vorlage_id)
        except EmailVorlage.DoesNotExist:
            return Response({'error': 'Vorlage nicht gefunden.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            rendered = vorlage.render(lead)
        except KeyError as e:
            return Response({'error': f'Platzhalter-Fehler: {e}'}, status=status.HTTP_400_BAD_REQUEST)
        Aktivitaet.objects.create(
            lead=lead, typ=Aktivitaet.Typ.KONTAKTIERT,
            beschreibung=f'E-Mail-Vorlage "{vorlage.name}" gerendert.',
            benutzer=request.user,
        )
        return Response(rendered)


@extend_schema(tags=['Kommentare'])
class KommentarViewSet(viewsets.ModelViewSet):
    """CRUD für Kommentare. Filterbar nach Lead-ID."""
    serializer_class = KommentarSerializer
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        qs = Kommentar.objects.select_related('autor').all()
        lead_id = self.request.query_params.get('lead')
        if lead_id:
            qs = qs.filter(lead_id=lead_id)
        return qs

    def perform_create(self, serializer):
        kommentar = serializer.save(autor=self.request.user)
        logger.info('Kommentar erstellt: lead=%s von=%s', kommentar.lead_id, self.request.user)
        Aktivitaet.objects.create(
            lead=kommentar.lead, typ=Aktivitaet.Typ.KOMMENTAR,
            beschreibung=f'Kommentar hinzugefügt: "{kommentar.text[:80]}"',
            benutzer=self.request.user,
        )
        # Benachrichtigung an zugewiesenen Mitarbeiter
        lead = kommentar.lead
        if lead.zugewiesen_an and lead.zugewiesen_an != self.request.user:
            _notify(
                lead.zugewiesen_an, Benachrichtigung.Typ.KOMMENTAR,
                f'Neuer Kommentar: {lead.firmenname}',
                f'{self.request.user}: "{kommentar.text[:100]}"',
                lead=lead,
            )
        # @mentions
        from apps.accounts.models import User
        mentions = _extract_mentions(kommentar.text)
        if mentions:
            mentioned_users = User.objects.filter(username__in=mentions).exclude(pk=self.request.user.pk)
            for u in mentioned_users:
                _notify(
                    u, Benachrichtigung.Typ.MENTION,
                    f'Erwähnung in Kommentar: {lead.firmenname}',
                    f'{self.request.user} hat dich erwähnt: "{kommentar.text[:100]}"',
                    lead=lead,
                )
        # Webhook
        from .services.webhooks import dispatch_webhook
        dispatch_webhook('kommentar.erstellt', {
            'lead_id': lead.pk, 'kommentar_id': kommentar.pk,
            'text': kommentar.text[:200],
        })


@extend_schema(tags=['Aufgaben'])
class AufgabeViewSet(viewsets.ModelViewSet):
    """CRUD für Aufgaben pro Lead."""
    serializer_class = AufgabeSerializer

    def get_queryset(self):
        qs = Aufgabe.objects.select_related('zugewiesen_an', 'erstellt_von').all()
        lead_id = self.request.query_params.get('lead')
        if lead_id:
            qs = qs.filter(lead_id=lead_id)
        zugewiesen = self.request.query_params.get('zugewiesen_an')
        if zugewiesen:
            qs = qs.filter(zugewiesen_an_id=zugewiesen)
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter.upper())
        return qs

    def perform_create(self, serializer):
        aufgabe = serializer.save(erstellt_von=self.request.user)
        logger.info('Aufgabe erstellt: id=%s lead=%s von=%s', aufgabe.pk, aufgabe.lead_id, self.request.user)
        Aktivitaet.objects.create(
            lead=aufgabe.lead, typ=Aktivitaet.Typ.AUFGABE,
            beschreibung=f'Aufgabe erstellt: "{aufgabe.titel}"',
            benutzer=self.request.user,
        )
        if aufgabe.zugewiesen_an and aufgabe.zugewiesen_an != self.request.user:
            _notify(
                aufgabe.zugewiesen_an, Benachrichtigung.Typ.AUFGABE,
                f'Neue Aufgabe: {aufgabe.titel}',
                f'{self.request.user} hat dir eine Aufgabe für "{aufgabe.lead.firmenname}" zugewiesen.',
                lead=aufgabe.lead,
            )


@extend_schema(tags=['E-Mail'])
class EmailVorlageViewSet(viewsets.ModelViewSet):
    """CRUD für E-Mail-Vorlagen."""
    serializer_class = EmailVorlageSerializer
    queryset = EmailVorlage.objects.all()

    def perform_create(self, serializer):
        serializer.save(erstellt_von=self.request.user)


@extend_schema(tags=['Aktivitäten'])
class AktivitaetViewSet(viewsets.ReadOnlyModelViewSet):
    """Nur lesen: Aktivitäten-Log."""
    serializer_class = AktivitaetSerializer

    def get_queryset(self):
        qs = Aktivitaet.objects.select_related('benutzer', 'lead').all()
        lead_id = self.request.query_params.get('lead')
        if lead_id:
            qs = qs.filter(lead_id=lead_id)
        return qs


@extend_schema(tags=['Wiedervorlagen'])
class WiedervorlageViewSet(viewsets.ModelViewSet):
    """CRUD für Wiedervorlagen / Follow-up-Erinnerungen."""
    serializer_class = WiedervorlageSerializer

    def get_queryset(self):
        qs = Wiedervorlage.objects.select_related('erstellt_von', 'lead').all()
        lead_id = self.request.query_params.get('lead')
        if lead_id:
            qs = qs.filter(lead_id=lead_id)
        erledigt = self.request.query_params.get('erledigt')
        if erledigt is not None:
            qs = qs.filter(erledigt=erledigt.lower() in ('true', '1'))
        return qs

    def perform_create(self, serializer):
        wv = serializer.save(erstellt_von=self.request.user)
        logger.info('Wiedervorlage erstellt: id=%s lead=%s datum=%s von=%s', wv.pk, wv.lead_id, wv.datum, self.request.user)
        Aktivitaet.objects.create(
            lead=wv.lead, typ=Aktivitaet.Typ.WIEDERVORLAGE,
            beschreibung=f'Wiedervorlage am {wv.datum} erstellt.',
            benutzer=self.request.user,
        )


@extend_schema(tags=['Benachrichtigungen'])
class BenachrichtigungViewSet(viewsets.ModelViewSet):
    """In-App-Benachrichtigungen für den aktuellen Benutzer."""
    serializer_class = BenachrichtigungSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        return Benachrichtigung.objects.filter(empfaenger=self.request.user)

    @action(detail=False, methods=['get'], url_path='ungelesen')
    def ungelesen(self, request):
        """Anzahl ungelesener Benachrichtigungen."""
        count = Benachrichtigung.objects.filter(
            empfaenger=request.user, gelesen=False,
        ).count()
        return Response({'count': count})

    @action(detail=False, methods=['post'], url_path='alle-gelesen')
    def alle_gelesen(self, request):
        """Alle Benachrichtigungen als gelesen markieren."""
        updated = Benachrichtigung.objects.filter(
            empfaenger=request.user, gelesen=False,
        ).update(gelesen=True)
        return Response({'updated': updated})


@extend_schema(tags=['System'])
class ImportExportLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Protokoll aller Import/Export-Vorgänge (nur lesen)."""
    serializer_class = ImportExportLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = ImportExportLog.objects.select_related('benutzer').all()
        aktion = self.request.query_params.get('aktion')
        if aktion:
            qs = qs.filter(aktion=aktion.upper())
        return qs


@extend_schema(tags=['Website-Analyse'])
class WebsiteAnalyseViewSet(viewsets.ReadOnlyModelViewSet):
    """Website-Analysen anzeigen und neue Scans starten."""
    serializer_class = WebsiteAnalyseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = WebsiteAnalyse.objects.select_related('lead', 'erstellt_von').all()
        lead_id = self.request.query_params.get('lead')
        if lead_id:
            qs = qs.filter(lead_id=lead_id)
        return qs

    @action(detail=False, methods=['post'], url_path='scan')
    def scan(self, request):
        """Startet einen Website-Scan für einen Lead."""
        from .services import scan_website

        lead_id = request.data.get('lead_id')
        url = request.data.get('url')

        if not lead_id:
            return Response({'error': 'lead_id ist erforderlich.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            lead = Lead.objects.get(pk=lead_id)
        except Lead.DoesNotExist:
            return Response({'error': 'Lead nicht gefunden.'}, status=status.HTTP_404_NOT_FOUND)

        scan_url = url or lead.website
        if not scan_url:
            return Response({'error': 'Keine URL angegeben und Lead hat keine Website.'}, status=status.HTTP_400_BAD_REQUEST)

        result = scan_website(scan_url)
        analyse = WebsiteAnalyse.objects.create(
            lead=lead, erstellt_von=request.user, **result,
        )
        logger.info('Website-Scan: lead=%s url=%s von=%s', lead.pk, scan_url, request.user)

        # --- Lead-Bewertung aus Scan-Ergebnissen ableiten ---
        # website_modern: SSL + SEO-Basics + Impressum/Datenschutz
        modern_score = 1
        if result.get('ssl_gueltig'):
            modern_score += 1
        if result.get('seo_titel'):
            modern_score += 1
        if result.get('seo_description'):
            modern_score += 1
        if result.get('hat_impressum') and result.get('hat_datenschutz'):
            modern_score += 1

        # mobil_optimiert: Viewport-Meta + Ladezeit
        mobil_score = 1
        if result.get('hat_viewport_meta'):
            mobil_score += 2
        ladezeit = result.get('ladezeit_ms')
        if ladezeit is not None:
            if ladezeit < 1000:
                mobil_score += 2
            elif ladezeit < 2500:
                mobil_score += 1

        # klar_verstaendlich: Titel + Description + Impressum
        klar_score = 1
        if result.get('seo_titel'):
            klar_score += 1
        if result.get('seo_description'):
            klar_score += 1
        if result.get('hat_impressum'):
            klar_score += 1
        if result.get('hat_datenschutz'):
            klar_score += 1

        # Scores auf 1-5 begrenzen und Lead aktualisieren
        lead.website_modern = min(modern_score, 5)
        lead.mobil_optimiert = min(mobil_score, 5)
        lead.klar_verstaendlich = min(klar_score, 5)
        lead.save()  # löst _berechne_score() aus

        # Aktivität loggen
        Aktivitaet.objects.create(
            lead=lead, typ=Aktivitaet.Typ.WEBSITE_SCAN,
            beschreibung=f'Website-Analyse durchgeführt: {scan_url}',
            benutzer=request.user,
        )

        serializer = WebsiteAnalyseSerializer(analyse)
        return Response({
            **serializer.data,
            'lead_scores': {
                'website_modern': lead.website_modern,
                'mobil_optimiert': lead.mobil_optimiert,
                'klar_verstaendlich': lead.klar_verstaendlich,
                'gesamt_score': str(lead.gesamt_score),
                'potenzial': lead.potenzial,
            },
        }, status=status.HTTP_201_CREATED)


@extend_schema(tags=['E-Mail'])
class EmailNachrichtViewSet(viewsets.ModelViewSet):
    """E-Mails pro Lead anzeigen und senden."""
    serializer_class = EmailNachrichtSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        qs = EmailNachricht.objects.select_related('lead', 'gesendet_von').all()
        lead_id = self.request.query_params.get('lead')
        if lead_id:
            qs = qs.filter(lead_id=lead_id)
        return qs

    def perform_create(self, serializer):
        email = serializer.save(gesendet_von=self.request.user)
        logger.info('E-Mail gesendet: lead=%s an=%s von=%s', email.lead_id, email.an, self.request.user)

        # Aktivität loggen
        Aktivitaet.objects.create(
            lead=email.lead, typ=Aktivitaet.Typ.EMAIL,
            beschreibung=f'E-Mail gesendet an {email.an}: {email.betreff}',
            benutzer=self.request.user,
        )

        # Webhook auslösen
        from .services.webhooks import dispatch_webhook
        dispatch_webhook('kommentar.erstellt', {
            'lead_id': email.lead_id,
            'email_id': email.pk,
            'an': email.an,
            'betreff': email.betreff,
        })


@extend_schema(tags=['Webhooks'])
class WebhookViewSet(viewsets.ModelViewSet):
    """CRUD für Webhook-Registrierungen (nur Admin/Manager)."""
    serializer_class = WebhookSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrManager]

    def get_queryset(self):
        return Webhook.objects.filter(erstellt_von=self.request.user)

    def perform_create(self, serializer):
        serializer.save(erstellt_von=self.request.user)

    @action(detail=True, methods=['post'], url_path='test')
    def test_webhook(self, request, pk=None):
        """Sendet ein Test-Event an den Webhook."""
        webhook = self.get_object()
        from .services.webhooks import _send_webhook
        _send_webhook(webhook, 'test', {'message': 'Test-Event von OMA CRM'})
        last_log = WebhookLog.objects.filter(webhook=webhook).first()
        if last_log:
            return Response(WebhookLogSerializer(last_log).data)
        return Response({'status': 'gesendet'})

    @action(detail=True, methods=['get'], url_path='logs')
    def logs(self, request, pk=None):
        """Webhook-Logs für diesen Webhook."""
        webhook = self.get_object()
        logs = WebhookLog.objects.filter(webhook=webhook)[:50]
        serializer = WebhookLogSerializer(logs, many=True)
        return Response(serializer.data)


@extend_schema(tags=['API-Keys'])
class ApiKeyViewSet(viewsets.ModelViewSet):
    """API-Key-Verwaltung (nur eigene Keys)."""
    serializer_class = ApiKeySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ApiKey.objects.filter(benutzer=self.request.user)

    def perform_create(self, serializer):
        import secrets
        key = secrets.token_hex(32)
        serializer.save(benutzer=self.request.user, key=key)

    @action(detail=True, methods=['post'], url_path='regenerate')
    def regenerate(self, request, pk=None):
        """Generiert einen neuen Key."""
        import secrets
        api_key = self.get_object()
        api_key.key = secrets.token_hex(32)
        api_key.save(update_fields=['key'])
        return Response(ApiKeySerializer(api_key).data)


@extend_schema(tags=['Dateien'])
class LeadDateiViewSet(viewsets.ModelViewSet):
    """Datei-Upload und -Verwaltung pro Lead (Angebote, Verträge, etc.)."""
    serializer_class = LeadDateiSerializer
    permission_classes = [permissions.IsAuthenticated]

    ALLOWED_MIME_TYPES = {
        'application/pdf',
        'application/msword',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/vnd.ms-excel',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'image/jpeg', 'image/png', 'image/webp',
        'text/plain', 'text/csv',
    }
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

    def get_queryset(self):
        qs = LeadDatei.objects.select_related('hochgeladen_von', 'lead').all()
        lead_id = self.request.query_params.get('lead')
        if lead_id:
            qs = qs.filter(lead_id=lead_id)
        kategorie = self.request.query_params.get('kategorie')
        if kategorie:
            qs = qs.filter(kategorie=kategorie.upper())
        return qs

    def perform_create(self, serializer):
        datei = self.request.FILES.get('datei')
        if not datei:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'datei': 'Datei ist erforderlich.'})

        if datei.size > self.MAX_FILE_SIZE:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'datei': f'Datei zu groß (max. {self.MAX_FILE_SIZE // 1024 // 1024} MB).'})

        content_type = datei.content_type or ''
        if content_type not in self.ALLOWED_MIME_TYPES:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'datei': f'Dateityp "{content_type}" nicht erlaubt.'})

        instance = serializer.save(
            hochgeladen_von=self.request.user,
            groesse=datei.size,
            mime_type=content_type,
        )
        logger.info('Datei hochgeladen: lead=%s datei="%s" von=%s', instance.lead_id, instance.name, self.request.user)

        Aktivitaet.objects.create(
            lead=instance.lead, typ=Aktivitaet.Typ.AKTUALISIERT,
            beschreibung=f'Datei hochgeladen: {instance.name} ({instance.get_kategorie_display()})',
            benutzer=self.request.user,
        )


@extend_schema(tags=['Filter'])
class GespeicherterFilterViewSet(viewsets.ModelViewSet):
    """CRUD für gespeicherte Filter-Presets pro User."""
    serializer_class = GespeicherterFilterSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GespeicherterFilter.objects.filter(benutzer=self.request.user)

    def perform_create(self, serializer):
        serializer.save(benutzer=self.request.user)


# ===== Phase 7: Lead Machine =====


@extend_schema(tags=['Crawler'])
class CrawlJobViewSet(viewsets.ModelViewSet):
    """CRUD + Steuerung für Crawl-Jobs."""
    serializer_class = CrawlJobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CrawlJob.objects.select_related('erstellt_von', 'email_vorlage').all()

    def perform_create(self, serializer):
        serializer.save(erstellt_von=self.request.user)

    @action(detail=True, methods=['post'], url_path='starten')
    def starten(self, request, pk=None):
        """Startet einen Crawl-Job als Celery Task."""
        from .tasks import run_crawl_job

        job = self.get_object()
        if job.status not in (CrawlJob.Status.AUSSTEHEND, CrawlJob.Status.FEHLGESCHLAGEN):
            return Response(
                {'error': f'Job kann im Status "{job.get_status_display()}" nicht gestartet werden.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Sofort auf LAEUFT setzen, damit UI keinen Zwischenzustand "nicht gestartet" zeigt.
        job.status = CrawlJob.Status.LAEUFT
        job.gestartet_am = timezone.now()
        job.save(update_fields=['status', 'gestartet_am'])

        run_crawl_job.delay(job.id)
        return Response({'status': 'gestartet', 'job_id': job.id, 'job_status': job.status})

    @action(detail=False, methods=['post'], url_path='schnell-crawl')
    def schnell_crawl(self, request):
        """Erstellt und startet einen Crawl-Job in einem Schritt."""
        from .tasks import run_crawl_job

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = serializer.save(
            erstellt_von=request.user,
            status=CrawlJob.Status.LAEUFT,
            gestartet_am=timezone.now(),
        )
        run_crawl_job.delay(job.id)
        return Response(
            CrawlJobSerializer(job).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=['get'], url_path='branchen')
    def verfuegbare_branchen(self, request):
        """Gibt die verfügbaren Branchen-Kategorien für die gewählte Quelle zurück."""
        from .services.crawlers import get_crawler
        quelle = request.query_params.get('quelle', 'GELBE_SEITEN')
        try:
            crawler = get_crawler(quelle)
            return Response(crawler.get_verfuegbare_branchen())
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], url_path='quellen')
    def verfuegbare_quellen(self, request):
        """Gibt alle verfügbaren Crawler-Datenquellen zurück."""
        from .services.crawlers import get_verfuegbare_quellen
        return Response(get_verfuegbare_quellen())

    @action(detail=False, methods=['get'], url_path='statistik')
    def statistik(self, request):
        """Lead-Machine Dashboard-Statistiken."""
        from django.core.cache import cache
        from django.db.models import Sum

        cache_key = 'lead_machine_stats'
        data = cache.get(cache_key)
        if data is None:
            jobs = CrawlJob.objects.all()
            leads_mit_optin = Lead.objects.exclude(opt_in_status=Lead.OptInStatus.KEINER)

            data = {
                'jobs_gesamt': jobs.count(),
                'jobs_laufend': jobs.filter(status=CrawlJob.Status.LAEUFT).count(),
                'jobs_abgeschlossen': jobs.filter(status=CrawlJob.Status.ABGESCHLOSSEN).count(),
                'jobs_fehlgeschlagen': jobs.filter(status=CrawlJob.Status.FEHLGESCHLAGEN).count(),
                'leads_gecrawlt': jobs.aggregate(s=Sum('neue_leads'))['s'] or 0,
                'duplikate_gesamt': jobs.aggregate(s=Sum('duplikate'))['s'] or 0,
                'opt_in_pending': leads_mit_optin.filter(opt_in_status=Lead.OptInStatus.PENDING).count(),
                'opt_in_confirmed': leads_mit_optin.filter(opt_in_status=Lead.OptInStatus.CONFIRMED).count(),
                'opt_in_denied': leads_mit_optin.filter(opt_in_status=Lead.OptInStatus.DENIED).count(),
                'opt_in_expired': leads_mit_optin.filter(opt_in_status=Lead.OptInStatus.EXPIRED).count(),
            }
            total_sent = data['opt_in_pending'] + data['opt_in_confirmed'] + data['opt_in_denied'] + data['opt_in_expired']
            data['opt_in_rate'] = (
                round(data['opt_in_confirmed'] / total_sent * 100, 1)
                if total_sent > 0 else 0
            )
            cache.set(cache_key, data, 60)
        return Response(data)


@extend_schema(tags=['Crawler'])
class CrawlScheduleViewSet(viewsets.ModelViewSet):
    """CRUD für wiederkehrende Crawl-Schedules."""
    serializer_class = CrawlScheduleSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CrawlSchedule.objects.select_related('erstellt_von', 'email_vorlage').all()

    def perform_create(self, serializer):
        from django.utils import timezone
        schedule = serializer.save(erstellt_von=self.request.user)
        # Nächsten Lauf sofort setzen
        if not schedule.naechster_lauf:
            schedule.naechster_lauf = timezone.now()
            schedule.save(update_fields=['naechster_lauf'])

    @action(detail=True, methods=['post'], url_path='toggle')
    def toggle(self, request, pk=None):
        """Aktiviert/Deaktiviert einen Schedule."""
        schedule = self.get_object()
        schedule.aktiv = not schedule.aktiv
        schedule.save(update_fields=['aktiv'])
        return Response(CrawlScheduleSerializer(schedule).data)
