from django.conf import settings
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.permissions import (
    IsProinfra,
    IsEngenheiro,
    IsEmpresa,
    IsEngenheiroVinculado,
    IsEmpresaVinculada
)
from apps.notificacoes.services import criar_notificacao
from .models import Vistoria, FotoVistoria
from .serializers import VistoriaSerializer, FotoVistoriaSerializer


class VistoriaViewSet(viewsets.ModelViewSet):
    serializer_class = VistoriaSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Vistoria.objects.select_related(
            'obra',
            'engenheiro__usuario'
        ).prefetch_related('fotos').all()

        # Isolamento por tipo de usuário
        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            queryset = queryset.filter(obra__empresa=user.empresa)
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            pass

        # Filtro por obra
        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if obra_param.isdigit():
                queryset = queryset.filter(obra_id=int(obra_param))
            else:
                queryset = queryset.filter(obra__id_obra=obra_param)

        # Filtro por período
        data_inicio = self.request.query_params.get('data_inicio')
        if data_inicio:
            queryset = queryset.filter(data_vistoria__date__gte=data_inicio)

        data_fim = self.request.query_params.get('data_fim')
        if data_fim:
            queryset = queryset.filter(data_vistoria__date__lte=data_fim)

        busca = self.request.query_params.get('q') or self.request.query_params.get('busca')
        if busca:
            queryset = queryset.filter(descricao__icontains=busca)

        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        obra = serializer.validated_data.get('obra')

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Você não é fiscal vinculado a esta obra para publicar vistorias.')
            engenheiro = user.engenheiro
        elif user.tipo == 'proinfra' or user.is_superuser:
            if hasattr(user, 'engenheiro'):
                engenheiro = user.engenheiro
            else:
                from apps.accounts.models import Engenheiro
                engenheiro, _ = Engenheiro.objects.get_or_create(usuario=user, defaults={'siape': 'ADMIN'})
        else:
            raise PermissionDenied('Apenas engenheiros fiscais ou PROINFRA podem cadastrar vistorias.')

        vistoria = serializer.save(engenheiro=engenheiro)

        # Notificar empresa
        if obra.empresa and obra.empresa.usuario:
            criar_notificacao(
                destinatario=obra.empresa.usuario,
                tipo='nova_vistoria',
                titulo=f"Nova Vistoria Registrada - Obra {obra.id_obra}",
                mensagem=f"O engenheiro fiscal {user.nome} realizou uma nova vistoria técnica na obra {obra.id_obra}.",
                link=f"/empresa/obras/{obra.id}/vistorias"
            )

    def perform_update(self, serializer):
        user = self.request.user
        vistoria = self.get_object()

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if vistoria.engenheiro_id != user.engenheiro.id and not vistoria.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Permissão negada.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if instance.engenheiro_id != user.engenheiro.id and not instance.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Permissão negada.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        instance.delete()

    @action(detail=True, methods=['get', 'post'], url_path='fotos')
    def fotos(self, request, pk=None):
        """Lista ou faz upload de fotos para a vistoria."""
        vistoria = self.get_object()

        if request.method == 'GET':
            fotos = vistoria.fotos.all()
            serializer = FotoVistoriaSerializer(fotos, many=True, context={'request': request})
            return Response(serializer.data)

        # POST: Upload
        user = request.user
        if user.tipo != 'engenheiro' and user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Apenas engenheiros fiscais podem anexar fotos a vistorias.')

        arquivo = request.FILES.get('arquivo')
        if not arquivo:
            return Response({'erro': 'Arquivo não fornecido.'}, status=status.HTTP_400_BAD_REQUEST)

        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if arquivo.size > max_bytes:
            return Response(
                {'erro': f'O arquivo excede o limite máximo permitido de {settings.MAX_UPLOAD_SIZE_MB}MB.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        legenda = request.data.get('legenda', '')
        publico_raw = request.data.get('publico', True)
        if isinstance(publico_raw, str):
            publico = publico_raw.lower() in ['true', '1', 't']
        else:
            publico = bool(publico_raw)

        ordem = int(request.data.get('ordem', 0))

        foto = FotoVistoria.objects.create(
            vistoria=vistoria,
            arquivo=arquivo,
            legenda=legenda,
            publico=publico,
            ordem=ordem
        )

        serializer = FotoVistoriaSerializer(foto, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['delete'], url_path='fotos/(?P<foto_id>[^/.]+)')
    def remover_foto(self, request, foto_id=None):
        """Remove uma foto de vistoria."""
        try:
            foto = FotoVistoria.objects.select_related('vistoria').get(id=foto_id)
        except FotoVistoria.DoesNotExist:
            return Response({'erro': 'Foto não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        if user.tipo != 'engenheiro' and user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        foto.delete()
        return Response({'mensagem': 'Foto removida com sucesso.'}, status=status.HTTP_204_NO_CONTENT)
