from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AktivitaetViewSet, AufgabeViewSet, BenachrichtigungViewSet,
    EmailVorlageViewSet, ImportExportLogViewSet,
    KommentarViewSet, LeadViewSet, WiedervorlageViewSet,
    WebsiteAnalyseViewSet, EmailNachrichtViewSet,
    WebhookViewSet, ApiKeyViewSet, LeadDateiViewSet,
    GespeicherterFilterViewSet,
    CrawlJobViewSet, CrawlScheduleViewSet,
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
router.register(r'website-analysen', WebsiteAnalyseViewSet, basename='website-analyse')
router.register(r'emails', EmailNachrichtViewSet, basename='email-nachricht')
router.register(r'webhooks', WebhookViewSet, basename='webhook')
router.register(r'api-keys', ApiKeyViewSet, basename='api-key')
router.register(r'dateien', LeadDateiViewSet, basename='lead-datei')
router.register(r'gespeicherte-filter', GespeicherterFilterViewSet, basename='gespeicherter-filter')
router.register(r'crawl-jobs', CrawlJobViewSet, basename='crawl-job')
router.register(r'crawl-schedules', CrawlScheduleViewSet, basename='crawl-schedule')

urlpatterns = [
    path('', include(router.urls)),
]
