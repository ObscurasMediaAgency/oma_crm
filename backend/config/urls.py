from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from django.views.decorators.clickjacking import xframe_options_exempt
from drf_spectacular.utils import extend_schema
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@extend_schema(tags=['System'], responses={200: dict})
@api_view(['GET'])
@permission_classes([AllowAny])
def opt_in_bestaetigen(request, token):
    """Öffentlicher Endpoint: Opt-In bestätigen (kein Login nötig)."""
    from apps.leads.services.opt_in import confirm_opt_in
    result = confirm_opt_in(token)
    return Response(result)


@extend_schema(tags=['System'], responses={200: dict})
@api_view(['GET'])
@permission_classes([AllowAny])
def opt_in_ablehnen(request, token):
    """Öffentlicher Endpoint: Opt-In ablehnen (kein Login nötig)."""
    from apps.leads.services.opt_in import deny_opt_in
    result = deny_opt_in(token)
    return Response(result)


def health_check(request):
    """Einfacher Health-Check-Endpoint für Monitoring und Load Balancer."""
    from django.db import connection

    status = {'status': 'ok', 'services': {}}
    http_status = 200

    # Database
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        status['services']['database'] = 'ok'
    except Exception:
        status['services']['database'] = 'error'
        status['status'] = 'degraded'
        http_status = 503

    # Redis
    try:
        from django.core.cache import cache
        cache.set('health_check', 'ok', 10)
        if cache.get('health_check') == 'ok':
            status['services']['redis'] = 'ok'
        else:
            status['services']['redis'] = 'error'
            status['status'] = 'degraded'
    except Exception:
        status['services']['redis'] = 'error'
        status['status'] = 'degraded'

    return JsonResponse(status, status=http_status)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('apps.accounts.urls')),
    path('api/v1/', include('apps.leads.urls')),
    # OpenAPI 3.0
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', xframe_options_exempt(SpectacularSwaggerView.as_view(url_name='schema')), name='swagger-ui'),
    path('api/redoc/', xframe_options_exempt(SpectacularRedocView.as_view(url_name='schema')), name='redoc'),
    # Health Check
    path('health/', health_check, name='health-check'),
    # Opt-In (öffentlich, kein Login nötig)
    path('api/v1/opt-in/bestaetigen/<str:token>/', opt_in_bestaetigen, name='opt-in-bestaetigen'),
    path('api/v1/opt-in/ablehnen/<str:token>/', opt_in_ablehnen, name='opt-in-ablehnen'),
]
