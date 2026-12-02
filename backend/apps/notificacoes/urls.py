from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    NotificacaoViewSet,
    ConfiguracaoSistemaView,
    TestarEnvioEmailView,
    IdentidadePublicaView,
)

router = DefaultRouter()
router.register(r'notificacoes', NotificacaoViewSet, basename='notificacao')

urlpatterns = [
    path('publico/identidade/', IdentidadePublicaView.as_view(), name='identidade-publica'),
    path('configuracoes/', ConfiguracaoSistemaView.as_view(), name='configuracao-sistema'),
    path('configuracoes/testar-email/', TestarEnvioEmailView.as_view(), name='configuracao-testar-email'),
    path('', include(router.urls)),
]
