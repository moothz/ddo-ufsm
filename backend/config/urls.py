"""
URL configuration for ddo-ufsm project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

api_v1_patterns = [
    path('', include('apps.accounts.urls')),
    path('', include('apps.obras.urls')),
    path('', include('apps.diarios.urls')),
    path('', include('apps.medicoes.urls')),
    path('', include('apps.orcamentos.urls')),
    path('', include('apps.cronogramas.urls')),
    path('', include('apps.vistorias.urls')),
    path('', include('apps.colaboradores.urls')),
    path('', include('apps.notificacoes.urls')),
    path('', include('apps.relatorios.urls')),
    path('', include('apps.auditoria.urls')),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('apps.accounts.urls_auth')),
    path('api/v1/', include(api_v1_patterns)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
