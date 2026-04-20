import re

from django.core.validators import validate_email
from rest_framework import serializers

from .models import Aktivitaet, Aufgabe, Benachrichtigung, EmailVorlage, ImportExportLog, Kommentar, Lead, Wiedervorlage
from .models import WebsiteAnalyse, EmailNachricht, Webhook, WebhookLog, ApiKey
from .models import LeadDatei
from .models import GespeicherterFilter
from .models import CrawlJob, CrawlSchedule


class KommentarSerializer(serializers.ModelSerializer):
    autor_name = serializers.SerializerMethodField()

    class Meta:
        model = Kommentar
        fields = ['id', 'lead', 'autor', 'autor_name', 'text', 'erstellt_am']
        read_only_fields = ['autor', 'erstellt_am']

    def get_autor_name(self, obj):
        if obj.autor:
            name = obj.autor.get_full_name()
            return name if name else obj.autor.username
        return 'Unbekannt'


class LeadSerializer(serializers.ModelSerializer):
    erfasst_von_name = serializers.StringRelatedField(
        source='erfasst_von', read_only=True,
    )
    kommentare = KommentarSerializer(many=True, read_only=True)
    kommentar_count = serializers.IntegerField(
        source='kommentare.count', read_only=True,
    )
    zugewiesen_an_name = serializers.SerializerMethodField()

    def get_zugewiesen_an_name(self, obj):
        if obj.zugewiesen_an:
            name = obj.zugewiesen_an.get_full_name()
            return name if name else obj.zugewiesen_an.username
        return None

    class Meta:
        model = Lead
        fields = [
            'id',
            'firmenname',
            'website',
            'branche',
            'ort',
            'plz',
            'strasse',
            'hausnummer',
            'telefon',
            'ansprechpartner',
            'email_kontakt',
            'website_modern',
            'mobil_optimiert',
            'klar_verstaendlich',
            'social_media',
            'gesamt_score',
            'potenzial',
            'datum',
            'erfasst_von',
            'erfasst_von_name',
            'erstellt_am',
            'aktualisiert_am',
            'kommentare',
            'kommentar_count',
            'pipeline_stage',
            'zugewiesen_an',
            'zugewiesen_an_name',
        ]
        read_only_fields = ['gesamt_score', 'datum', 'erstellt_am', 'aktualisiert_am']

    def validate_email_kontakt(self, value):
        """E-Mail-Format validieren (wenn angegeben)."""
        if value:
            # Kann mehrere E-Mails/Kontaktinfos enthalten, prüfe nur einfache E-Mails
            emails = [v.strip() for v in value.replace(';', ',').split(',')]
            for email in emails:
                if '@' in email:
                    try:
                        validate_email(email)
                    except Exception:
                        raise serializers.ValidationError(f'Ungültige E-Mail: {email}')
        return value

    def validate_website(self, value):
        """URL-Format prüfen."""
        if value and not re.match(r'^https?://', value):
            raise serializers.ValidationError('Website muss mit http:// oder https:// beginnen.')
        return value

    def validate_ort(self, value):
        """PLZ/Ort-Prüfung: mindestens 2 Zeichen."""
        if value and len(value.strip()) < 2:
            raise serializers.ValidationError('Ort muss mindestens 2 Zeichen haben.')
        return value


class LeadListSerializer(serializers.ModelSerializer):
    """Leichtgewichtige Serialisierung für die Listenansicht."""
    erfasst_von_name = serializers.StringRelatedField(
        source='erfasst_von', read_only=True,
    )
    kommentar_count = serializers.IntegerField(
        source='kommentare.count', read_only=True,
    )

    class Meta:
        model = Lead
        fields = [
            'id',
            'firmenname',
            'website',
            'branche',
            'ort',
            'plz',
            'strasse',
            'hausnummer',
            'telefon',
            'ansprechpartner',
            'email_kontakt',
            'website_modern',
            'mobil_optimiert',
            'klar_verstaendlich',
            'gesamt_score',
            'potenzial',
            'social_media',
            'datum',
            'erfasst_von_name',
            'kommentar_count',
            'pipeline_stage',
            'zugewiesen_an',
            'zugewiesen_an_name',
        ]

    zugewiesen_an_name = serializers.SerializerMethodField()

    def get_zugewiesen_an_name(self, obj):
        if obj.zugewiesen_an:
            name = obj.zugewiesen_an.get_full_name()
            return name if name else obj.zugewiesen_an.username
        return None


class AufgabeSerializer(serializers.ModelSerializer):
    zugewiesen_an_name = serializers.SerializerMethodField()
    erstellt_von_name = serializers.SerializerMethodField()

    class Meta:
        model = Aufgabe
        fields = [
            'id', 'lead', 'titel', 'beschreibung', 'status',
            'deadline', 'zugewiesen_an', 'zugewiesen_an_name',
            'erstellt_von', 'erstellt_von_name',
            'erstellt_am', 'aktualisiert_am',
        ]
        read_only_fields = ['erstellt_von', 'erstellt_am', 'aktualisiert_am']

    def get_zugewiesen_an_name(self, obj):
        if obj.zugewiesen_an:
            return obj.zugewiesen_an.get_full_name() or obj.zugewiesen_an.username
        return None

    def get_erstellt_von_name(self, obj):
        if obj.erstellt_von:
            return obj.erstellt_von.get_full_name() or obj.erstellt_von.username
        return None


class EmailVorlageSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailVorlage
        fields = ['id', 'name', 'betreff', 'text', 'erstellt_von', 'erstellt_am', 'aktualisiert_am']
        read_only_fields = ['erstellt_von', 'erstellt_am', 'aktualisiert_am']


class AktivitaetSerializer(serializers.ModelSerializer):
    benutzer_name = serializers.SerializerMethodField()

    class Meta:
        model = Aktivitaet
        fields = ['id', 'lead', 'typ', 'beschreibung', 'benutzer', 'benutzer_name', 'erstellt_am']
        read_only_fields = ['benutzer', 'erstellt_am']

    def get_benutzer_name(self, obj):
        if obj.benutzer:
            return obj.benutzer.get_full_name() or obj.benutzer.username
        return None


class WiedervorlageSerializer(serializers.ModelSerializer):
    erstellt_von_name = serializers.SerializerMethodField()

    class Meta:
        model = Wiedervorlage
        fields = ['id', 'lead', 'datum', 'notiz', 'erledigt', 'erstellt_von', 'erstellt_von_name', 'erstellt_am']
        read_only_fields = ['erstellt_von', 'erstellt_am']

    def get_erstellt_von_name(self, obj):
        if obj.erstellt_von:
            return obj.erstellt_von.get_full_name() or obj.erstellt_von.username
        return None


class BenachrichtigungSerializer(serializers.ModelSerializer):
    class Meta:
        model = Benachrichtigung
        fields = ['id', 'empfaenger', 'typ', 'titel', 'nachricht', 'lead', 'gelesen', 'erstellt_am']
        read_only_fields = ['empfaenger', 'erstellt_am']


class ImportExportLogSerializer(serializers.ModelSerializer):
    benutzer_name = serializers.SerializerMethodField()

    class Meta:
        model = ImportExportLog
        fields = ['id', 'benutzer', 'benutzer_name', 'aktion', 'dateiname',
                  'anzahl_datensaetze', 'anzahl_fehler', 'details', 'erstellt_am']
        read_only_fields = ['benutzer', 'erstellt_am']

    def get_benutzer_name(self, obj):
        if obj.benutzer:
            return obj.benutzer.get_full_name() or obj.benutzer.username
        return None


class WebsiteAnalyseSerializer(serializers.ModelSerializer):
    erstellt_von_name = serializers.SerializerMethodField()

    class Meta:
        model = WebsiteAnalyse
        fields = [
            'id', 'lead', 'url', 'ssl_gueltig', 'mobil_optimiert',
            'ladezeit_ms', 'hat_viewport_meta', 'hat_impressum',
            'hat_datenschutz', 'seo_titel', 'seo_description',
            'fehler', 'erstellt_von', 'erstellt_von_name', 'erstellt_am',
        ]
        read_only_fields = ['erstellt_von', 'erstellt_am']

    def get_erstellt_von_name(self, obj):
        if obj.erstellt_von:
            return obj.erstellt_von.get_full_name() or obj.erstellt_von.username
        return None


class EmailNachrichtSerializer(serializers.ModelSerializer):
    gesendet_von_name = serializers.SerializerMethodField()

    class Meta:
        model = EmailNachricht
        fields = ['id', 'lead', 'an', 'betreff', 'text', 'gesendet_von', 'gesendet_von_name', 'gesendet_am']
        read_only_fields = ['gesendet_von', 'gesendet_am']

    def get_gesendet_von_name(self, obj):
        if obj.gesendet_von:
            return obj.gesendet_von.get_full_name() or obj.gesendet_von.username
        return None


class WebhookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Webhook
        fields = ['id', 'url', 'event', 'secret', 'aktiv', 'erstellt_von', 'erstellt_am']
        read_only_fields = ['erstellt_von', 'erstellt_am']
        extra_kwargs = {'secret': {'write_only': True}}


class WebhookLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookLog
        fields = ['id', 'webhook', 'event', 'payload', 'status_code', 'response_body', 'erfolg', 'erstellt_am']


class ApiKeySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApiKey
        fields = ['id', 'name', 'key', 'benutzer', 'aktiv', 'letzter_zugriff', 'erstellt_am']
        read_only_fields = ['key', 'benutzer', 'letzter_zugriff', 'erstellt_am']


class LeadDateiSerializer(serializers.ModelSerializer):
    hochgeladen_von_name = serializers.SerializerMethodField()
    datei_url = serializers.SerializerMethodField()

    class Meta:
        model = LeadDatei
        fields = [
            'id', 'lead', 'datei', 'datei_url', 'name', 'kategorie',
            'groesse', 'mime_type', 'hochgeladen_von', 'hochgeladen_von_name',
            'erstellt_am',
        ]
        read_only_fields = ['hochgeladen_von', 'groesse', 'mime_type', 'erstellt_am']

    def get_hochgeladen_von_name(self, obj):
        if obj.hochgeladen_von:
            return obj.hochgeladen_von.get_full_name() or obj.hochgeladen_von.username
        return None

    def get_datei_url(self, obj):
        if obj.datei:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.datei.url)
            return obj.datei.url
        return None


class GespeicherterFilterSerializer(serializers.ModelSerializer):
    class Meta:
        model = GespeicherterFilter
        fields = ['id', 'name', 'filter_config', 'erstellt_am', 'aktualisiert_am']
        read_only_fields = ['erstellt_am', 'aktualisiert_am']


# ===== Phase 7: Lead Machine =====


class CrawlJobSerializer(serializers.ModelSerializer):
    erstellt_von_name = serializers.SerializerMethodField()

    class Meta:
        model = CrawlJob
        fields = [
            'id', 'branche', 'region', 'radius_km', 'quelle', 'status',
            'gefundene_firmen', 'neue_leads', 'duplikate',
            'fehler_details', 'auto_enrich', 'auto_outreach',
            'email_vorlage', 'erstellt_von', 'erstellt_von_name',
            'gestartet_am', 'abgeschlossen_am', 'erstellt_am',
        ]
        read_only_fields = [
            'status', 'gefundene_firmen', 'neue_leads', 'duplikate',
            'fehler_details', 'erstellt_von', 'gestartet_am',
            'abgeschlossen_am', 'erstellt_am',
        ]

    def get_erstellt_von_name(self, obj):
        if obj.erstellt_von:
            return obj.erstellt_von.get_full_name() or obj.erstellt_von.username
        return None


class CrawlScheduleSerializer(serializers.ModelSerializer):
    erstellt_von_name = serializers.SerializerMethodField()

    class Meta:
        model = CrawlSchedule
        fields = [
            'id', 'name', 'branche', 'region', 'radius_km', 'intervall',
            'auto_enrich', 'auto_outreach', 'email_vorlage',
            'aktiv', 'letzter_lauf', 'naechster_lauf',
            'erstellt_von', 'erstellt_von_name', 'erstellt_am',
        ]
        read_only_fields = [
            'letzter_lauf', 'naechster_lauf', 'erstellt_von', 'erstellt_am',
        ]

    def get_erstellt_von_name(self, obj):
        if obj.erstellt_von:
            return obj.erstellt_von.get_full_name() or obj.erstellt_von.username
        return None
