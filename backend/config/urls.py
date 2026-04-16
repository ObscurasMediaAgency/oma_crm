from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView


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
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    # Health Check
    path('health/', health_check, name='health-check'),
]
