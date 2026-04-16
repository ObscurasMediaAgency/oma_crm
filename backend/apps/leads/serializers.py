from rest_framework import serializers

from .models import Lead


class LeadSerializer(serializers.ModelSerializer):
    erfasst_von_name = serializers.StringRelatedField(
        source='erfasst_von', read_only=True,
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
        ]
        read_only_fields = ['gesamt_score', 'datum', 'erstellt_am', 'aktualisiert_am']


class LeadListSerializer(serializers.ModelSerializer):
    """Leichtgewichtige Serialisierung für die Listenansicht."""
    erfasst_von_name = serializers.StringRelatedField(
        source='erfasst_von', read_only=True,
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
        ]
