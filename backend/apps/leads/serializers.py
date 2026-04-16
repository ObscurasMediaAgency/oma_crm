import re

from django.core.validators import validate_email
from rest_framework import serializers

from .models import Kommentar, Lead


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

    class Meta:
        model = Lead
        fields = [
            'id',
            'firmenname',
            'website',
            'branche',
            'ort',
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
            'branche',
            'ort',
            'ansprechpartner',
            'gesamt_score',
            'potenzial',
            'social_media',
            'datum',
            'erfasst_von_name',
            'kommentar_count',
        ]
