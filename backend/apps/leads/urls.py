from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AktivitaetViewSet, AufgabeViewSet, BenachrichtigungViewSet,
    EmailVorlageViewSet, ImportExportLogViewSet,
    KommentarViewSet, LeadViewSet, WiedervorlageViewSet,
)

router = DefaultRouter()
router.register(r'leads', LeadViewSet, basename='lead')
router.register(r'kommentare', KommentarViewSet, basename='kommentar')
router.register(r'aufgaben', AufgabeViewSet, basename='aufgabe')
router.register(r'email-vorlagen', EmailVorlageViewSet, basename='email-vorlage')
router.register(r'aktivitaeten', AktivitaetViewSet, basename='aktivitaet')
router.register(r'wiedervorlagen', WiedervorlageViewSet, basename='wiedervorlage')
router.register(r'benachrichtigungen', BenachrichtigungViewSet, basename='benachrichtigung')
router.register(r'import-export-logs', ImportExportLogViewSet, basename='import-export-log')

urlpatterns = [
    path('', include(router.urls)),
]
