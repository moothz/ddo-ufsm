from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import NotificacaoViewSet, ConfiguracaoSistemaView

router = DefaultRouter()
router.register(r'notificacoes', NotificacaoViewSet, basename='notificacao')

urlpatterns = [
    path('configuracoes/', ConfiguracaoSistemaView.as_view(), name='configuracao-sistema'),
    path('', include(router.urls)),
]
