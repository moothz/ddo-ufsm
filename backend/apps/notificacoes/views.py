from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Notificacao
from .serializers import NotificacaoSerializer


class NotificacaoViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificacaoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Notificacao.objects.filter(destinatario=user).order_by('lida', '-criado_em')

        lida = self.request.query_params.get('lida')
        if lida is not None:
            qs = qs.filter(lida=lida.lower() in ['true', '1'])

        return qs

    @action(detail=True, methods=['post'], url_path='marcar-lida')
    def marcar_lida(self, request, pk=None):
        """Marca uma notificação individual como lida."""
        notificacao = self.get_object()
        notificacao.lida = True
        notificacao.save(update_fields=['lida', 'atualizado_em'])
        return Response({
            'mensagem': 'Notificação marcada como lida.',
            'notificacao': self.get_serializer(notificacao).data
        })

    @action(detail=False, methods=['post'], url_path='marcar-todas-lidas')
    def marcar_todas_lidas(self, request):
        """Marca todas as notificações do usuário logado como lidas."""
        Notificacao.objects.filter(destinatario=request.user, lida=False).update(lida=True)
        return Response({
            'mensagem': 'Todas as notificações foram marcadas como lidas com sucesso.'
        })

    @action(detail=False, methods=['get'], url_path='contador')
    def contador(self, request):
        """Retorna o número de notificações não lidas."""
        total = Notificacao.objects.filter(destinatario=request.user, lida=False).count()
        return Response({
            'total_nao_lidas': total
        })


from rest_framework.views import APIView
from apps.accounts.permissions import IsProinfra
from .models import ConfiguracaoSistema
from .serializers import ConfiguracaoSistemaSerializer


class ConfiguracaoSistemaView(APIView):
    """
    Obtém e atualiza as configurações gerais do sistema (disparos de e-mail e limiares).
    Exclusivo para administradores PROINFRA.
    """
    permission_classes = [permissions.IsAuthenticated, IsProinfra]

    def get(self, request):
        config = ConfiguracaoSistema.get_solo()
        serializer = ConfiguracaoSistemaSerializer(config)
        return Response(serializer.data)

    def patch(self, request):
        config = ConfiguracaoSistema.get_solo()
        serializer = ConfiguracaoSistemaSerializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
