"""
URL configuration for ddo-ufsm project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

# Personalização do Django Admin
_orgao_sigla = getattr(settings, 'ORGAO_SIGLA', 'PROINFRA')
_instituicao_sigla = getattr(settings, 'INSTITUICAO_SIGLA', 'UFSM')
_sistema_nome = getattr(settings, 'SISTEMA_NOME', 'Controle de Obras')
_rotulo_inst = ' '.join(p for p in [_orgao_sigla, _instituicao_sigla] if p).strip() or 'Admin'

admin.site.site_header = f'{_rotulo_inst} — Administração'
admin.site.site_title = f'DDO {_instituicao_sigla} Admin'.strip()
admin.site.index_title = f'Painel de Administração — {_sistema_nome} {_rotulo_inst}'.strip()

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
    path('django-admin/', admin.site.urls),
    path('api/auth/', include('apps.accounts.urls_auth')),
    path('api/v1/', include(api_v1_patterns)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
