import csv
import logging
from datetime import date

from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Lead
from .serializers import LeadListSerializer, LeadSerializer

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
