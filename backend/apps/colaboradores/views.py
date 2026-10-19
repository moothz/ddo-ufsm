from django.db.models import Q
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from .models import Colaborador
from .serializers import ColaboradorSerializer


class ColaboradorViewSet(viewsets.ModelViewSet):
    serializer_class = ColaboradorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Colaborador.objects.select_related('empresa__usuario').prefetch_related('obras').all()

        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            queryset = queryset.filter(empresa=user.empresa)

        empresa_id = self.request.query_params.get('empresa') or self.request.query_params.get('empresa_id')
        if empresa_id:
            queryset = queryset.filter(empresa_id=empresa_id)

        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if obra_param.isdigit():
                queryset = queryset.filter(Q(obras__id=int(obra_param)) | Q(obras__isnull=True)).distinct()
            else:
                queryset = queryset.filter(Q(obras__id_obra=obra_param) | Q(obras__isnull=True)).distinct()

        ativo = self.request.query_params.get('ativo')
        if ativo is not None:
            queryset = queryset.filter(ativo=ativo.lower() in ['true', '1'])

        busca = self.request.query_params.get('q') or self.request.query_params.get('busca')
        if busca:
            queryset = queryset.filter(nome__icontains=busca)

        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa'):
                raise PermissionDenied('Perfil de empresa inválido.')
            serializer.save(empresa=user.empresa)
        elif user.tipo == 'proinfra' or user.is_superuser:
            serializer.save()
        else:
            raise PermissionDenied('Apenas empresas ou PROINFRA podem cadastrar colaboradores.')

    def perform_update(self, serializer):
        user = self.request.user
        colaborador = self.get_object()

        if user.tipo == 'empresa' and (not hasattr(user, 'empresa') or colaborador.empresa_id != user.empresa.id):
            raise PermissionDenied('Permissão negada.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        if user.tipo == 'empresa' and (not hasattr(user, 'empresa') or instance.empresa_id != user.empresa.id):
            raise PermissionDenied('Permissão negada.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        # Soft delete: inativa colaborador em vez de deletar para manter integridade com diários
        instance.ativo = False
        instance.save(update_fields=['ativo'])

    @action(detail=True, methods=['post'], url_path='toggle-ativo')
    def toggle_ativo(self, request, pk=None):
        """Alterna o status de ativo/inativo do colaborador."""
        colaborador = self.get_object()
        user = request.user

        if user.tipo == 'empresa' and (not hasattr(user, 'empresa') or colaborador.empresa_id != user.empresa.id):
            raise PermissionDenied('Permissão negada.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        colaborador.ativo = not colaborador.ativo
        colaborador.save(update_fields=['ativo'])

        status_str = 'ativado' if colaborador.ativo else 'inativado'
        return Response({
            'mensagem': f'Colaborador {colaborador.nome} {status_str} com sucesso.',
            'colaborador': self.get_serializer(colaborador).data
        })
