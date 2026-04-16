from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import KommentarViewSet, LeadViewSet

router = DefaultRouter()
router.register(r'leads', LeadViewSet, basename='lead')
router.register(r'kommentare', KommentarViewSet, basename='kommentar')

urlpatterns = [
    path('', include(router.urls)),
]
