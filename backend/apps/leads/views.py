import csv
import io
import logging
from datetime import date

from django.db.models import Q
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Kommentar, Lead
from .serializers import KommentarSerializer, LeadListSerializer, LeadSerializer

logger = logging.getLogger('apps.leads')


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
    queryset = Lead.objects.select_related('erfasst_von').all()
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['branche', 'ort', 'potenzial', 'social_media', 'erfasst_von']
    search_fields = ['firmenname', 'branche', 'ort', 'ansprechpartner', 'email_kontakt']
    ordering_fields = ['firmenname', 'gesamt_score', 'potenzial', 'datum', 'ort']
    ordering = ['-datum']

    def get_serializer_class(self):
        if self.action == 'list':
            return LeadListSerializer
        return LeadSerializer

    def perform_create(self, serializer):
        lead = serializer.save(erfasst_von=self.request.user)
        logger.info('Lead erstellt: id=%s firma="%s" von=%s', lead.pk, lead.firmenname, self.request.user)

    def perform_update(self, serializer):
        lead = serializer.save()
        logger.info('Lead aktualisiert: id=%s firma="%s" von=%s', lead.pk, lead.firmenname, self.request.user)

    def perform_destroy(self, instance):
        logger.info('Lead gelöscht: id=%s firma="%s" von=%s', instance.pk, instance.firmenname, self.request.user)
        super().perform_destroy(instance)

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

        for nr, lead in enumerate(leads, start=1):
            writer.writerow(lead.to_export_row(nr))

        logger.info('CSV-Export: %d Leads exportiert von=%s', leads.count(), request.user)
        return response

    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        """Statistiken für das Dashboard."""
        qs = self.get_queryset()
        total = qs.count()
        potenzial_hoch = qs.filter(potenzial=Lead.Potenzial.HOCH).count()
        potenzial_mittel = qs.filter(potenzial=Lead.Potenzial.MITTEL).count()
        potenzial_niedrig = qs.filter(potenzial=Lead.Potenzial.NIEDRIG).count()

        return Response({
            'total': total,
            'potenzial_hoch': potenzial_hoch,
            'potenzial_mittel': potenzial_mittel,
            'potenzial_niedrig': potenzial_niedrig,
        })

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
        return Response({
            'created': created,
            'errors': errors[:20],
            'total_errors': len(errors),
        }, status=status.HTTP_201_CREATED if created > 0 else status.HTTP_400_BAD_REQUEST)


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
