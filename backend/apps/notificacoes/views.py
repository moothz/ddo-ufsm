from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db.models import Q
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.permissions import IsProinfra
from .models import Notificacao, ConfiguracaoSistema
from .serializers import NotificacaoSerializer, ConfiguracaoSistemaSerializer
from .services import obter_ids_obras_fiscais


class NotificacaoViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificacaoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _filtrar_escopo_usuario(self, qs):
        user = self.request.user
        if user.tipo not in ('proinfra', 'engenheiro'):
            return qs

        param = self.request.query_params.get('somente_minhas_obras')
        if param is not None:
            somente_minhas = param.lower() in ('true', '1', 'yes', 'sim')
        else:
            somente_minhas = bool(getattr(user, 'notif_somente_obras_vinculadas', False))

        if not somente_minhas:
            return qs

        obra_ids = obter_ids_obras_fiscais(user)
        return qs.filter(Q(obra_id__in=obra_ids) | Q(obra__isnull=True))

    def get_queryset(self):
        user = self.request.user
        qs = Notificacao.objects.filter(destinatario=user).order_by('lida', '-criado_em')
        qs = self._filtrar_escopo_usuario(qs)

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
        """Marca todas as notificações visíveis do usuário logado como lidas."""
        qs = self._filtrar_escopo_usuario(
            Notificacao.objects.filter(destinatario=request.user, lida=False)
        )
        qs.update(lida=True)
        return Response({
            'mensagem': 'Todas as notificações foram marcadas como lidas com sucesso.'
        })

    @action(detail=False, methods=['get'], url_path='contador')
    def contador(self, request):
        """Retorna o número de notificações não lidas."""
        qs = self._filtrar_escopo_usuario(
            Notificacao.objects.filter(destinatario=request.user, lida=False)
        )
        total = qs.count()
        return Response({
            'total_nao_lidas': total
        })


class IdentidadePublicaView(APIView):
    """
    Endpoint público (sem autenticação) que retorna a identidade visual e institucional
    configurada no sistema para uso no frontend (login, cabeçalhos, portal público e tema).
    """
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        config = ConfiguracaoSistema.get_solo()
        return Response(config.get_identidade_dict(request=request))


class ConfiguracaoSistemaView(APIView):
    """
    Obtém e atualiza as configurações gerais do sistema (identidade visual, disparos de e-mail e limiares).
    Exclusivo para administradores.
    """
    permission_classes = [permissions.IsAuthenticated, IsProinfra]

    def _build_response_data(self, config, request):
        serializer = ConfiguracaoSistemaSerializer(config, context={'request': request})
        data = dict(serializer.data)
        data.update({
            'sistema_nome': config.get_identidade_dict(request=request)['sistema_nome'],
            'email_backend': getattr(settings, 'EMAIL_BACKEND', ''),
            'smtp_senha_configurada': bool(getattr(settings, 'EMAIL_HOST_PASSWORD', '')),
        })
        return data

    def get(self, request):
        config = ConfiguracaoSistema.get_solo()
        return Response(self._build_response_data(config, request))

    def patch(self, request):
        config = ConfiguracaoSistema.get_solo()
        serializer = ConfiguracaoSistemaSerializer(
            config,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        config = serializer.save()
        return Response(self._build_response_data(config, request))


class TestarEnvioEmailView(APIView):
    """
    Permite ao administrador testar o disparo de e-mail SMTP imediatamente.
    """
    permission_classes = [permissions.IsAuthenticated, IsProinfra]

    def post(self, request):
        destino = str(request.data.get('email') or request.user.email or '').strip()
        if not destino:
            return Response(
                {'detail': 'Informe um endereço de e-mail válido para o teste.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_email(destino)
        except DjangoValidationError:
            return Response(
                {'detail': f'Endereço de e-mail inválido: {destino}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        config = ConfiguracaoSistema.get_solo()
        identidade = config.get_identidade_dict(request=request)
        remetente = (
            config.copa_email_remetente
            or getattr(settings, 'DEFAULT_FROM_EMAIL', '')
            or getattr(settings, 'EMAIL_HOST_USER', '')
            or 'noreply@localhost'
        )
        backend_usado = getattr(settings, 'EMAIL_BACKEND', '')
        senha_configurada = bool(getattr(settings, 'EMAIL_HOST_PASSWORD', ''))

        celery_ativo = False
        try:
            from config.celery import app as celery_app
            pings = celery_app.control.ping(timeout=1.0)
            celery_ativo = bool(pings)
        except Exception:
            celery_ativo = False

        try:
            send_mail(
                subject=f"{identidade['prefixo_email']} Teste de Notificação por E-mail",
                message=(
                    f"Este é um e-mail de teste enviado pelo Sistema de {identidade['sistema_nome']} "
                    f"({identidade['orgao_barra_instituicao']}).\n"
                    f"Backend utilizado: {backend_usado}\n"
                    f"Worker Celery ativo: {'Sim' if celery_ativo else 'Não'}"
                ),
                from_email=remetente,
                recipient_list=[destino],
                fail_silently=False,
            )
        except Exception as exc:
            return Response(
                {
                    'detail': f'Falha ao enviar e-mail de teste: {exc}',
                    'email_backend': backend_usado,
                    'smtp_senha_configurada': senha_configurada,
                    'celery_ativo': celery_ativo,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        aviso_dev = ''
        if 'console' in backend_usado.lower() or not senha_configurada:
            aviso_dev = ' (Atenção: EMAIL_HOST_PASSWORD não está configurada no .env; e-mails estão em modo console/teste).'

        return Response({
            'status': 'success',
            'mensagem': f'E-mail de teste processado para {destino}{aviso_dev}',
            'email_backend': backend_usado,
            'smtp_senha_configurada': senha_configurada,
            'celery_ativo': celery_ativo,
        })
