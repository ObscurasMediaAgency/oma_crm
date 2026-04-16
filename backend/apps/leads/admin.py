from django.contrib import admin

from .models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'firmenname', 'branche', 'ort', 'ansprechpartner',
        'gesamt_score', 'potenzial', 'social_media', 'datum', 'erfasst_von',
    ]
    list_filter = ['potenzial', 'branche', 'ort', 'social_media', 'erfasst_von']
    search_fields = ['firmenname', 'branche', 'ort', 'ansprechpartner']
    readonly_fields = ['gesamt_score', 'datum', 'erstellt_am', 'aktualisiert_am']
    list_per_page = 50
