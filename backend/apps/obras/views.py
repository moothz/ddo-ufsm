import datetime
from django.db.models import Count, Q
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.permissions import IsProinfra, IsEngenheiroVinculado, IsEmpresaVinculada
from apps.accounts.models import Engenheiro
from .models import Obra
from .serializers import (
    ObraSerializer,
    ObraListSerializer,
    ObraCreateUpdateSerializer,
    VincularEngenheiroSerializer,
    EngenheiroSimplesSerializer,
)


class ObraViewSet(viewsets.ModelViewSet):
    """
    API de Obras.
    - PROINFRA: visualiza todas, cria, edita, exclui e vincula engenheiros/empresa.
    - Engenheiro: visualiza todas em listagem e detalhe, filtra por minhas com ?minhas=true.
    - Empresa: visualiza estritamente apenas as obras vinculadas a ela.
    """
    queryset = Obra.objects.select_related('empresa__usuario').prefetch_related('engenheiros__usuario').all()
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'destroy', 'vincular_engenheiro', 'desvincular_engenheiro', 'dashboard_geral']:
            return [permissions.IsAuthenticated(), IsProinfra()]
        if self.action in ['update', 'partial_update']:
            return [permissions.IsAuthenticated(), IsProinfra()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if not user or not user.is_authenticated:
            return Obra.objects.none()

        qs = Obra.objects.select_related('empresa__usuario').prefetch_related('engenheiros__usuario').all()

        if user.tipo == 'proinfra':
            return qs
        elif user.tipo == 'engenheiro':
            # Se solicitado apenas as obras em que atua como fiscal
            if self.request.query_params.get('minhas') == 'true' and hasattr(user, 'engenheiro'):
                return qs.filter(engenheiros=user.engenheiro)
            return qs
        elif user.tipo == 'empresa':
            if hasattr(user, 'empresa'):
                return qs.filter(empresa=user.empresa)
            return Obra.objects.none()

        return Obra.objects.none()

    def get_serializer_class(self):
        if self.action == 'list':
            return ObraListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return ObraCreateUpdateSerializer
        return ObraSerializer

    @action(detail=True, methods=['post'], url_path='vincular-engenheiro', permission_classes=[permissions.IsAuthenticated, IsProinfra])
    def vincular_engenheiro(self, request, pk=None):
        obra = self.get_object()
        serializer = VincularEngenheiroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        engenheiro_id = serializer.validated_data['engenheiro_id']

        engenheiro = Engenheiro.objects.get(id=engenheiro_id)
        obra.engenheiros.add(engenheiro)

        return Response({
            'status': 'success',
            'mensagem': f'Engenheiro {engenheiro.usuario.nome} vinculado com sucesso à obra {obra.id_obra}.',
            'engenheiros': EngenheiroSimplesSerializer(obra.engenheiros.all(), many=True).data
        })

    @action(detail=True, methods=['post'], url_path='desvincular-engenheiro', permission_classes=[permissions.IsAuthenticated, IsProinfra])
    def desvincular_engenheiro(self, request, pk=None):
        obra = self.get_object()
        serializer = VincularEngenheiroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        engenheiro_id = serializer.validated_data['engenheiro_id']

        engenheiro = Engenheiro.objects.get(id=engenheiro_id)
        obra.engenheiros.remove(engenheiro)

        return Response({
            'status': 'success',
            'mensagem': f'Engenheiro {engenheiro.usuario.nome} desvinculado com sucesso da obra {obra.id_obra}.',
            'engenheiros': EngenheiroSimplesSerializer(obra.engenheiros.all(), many=True).data
        })

    @action(detail=True, methods=['get'], url_path='dashboard')
    def dashboard(self, request, pk=None):
        obra = self.get_object()
        hoje = datetime.date.today()

        dias_de_obra = (hoje - obra.data_inicio).days if obra.data_inicio and hoje >= obra.data_inicio else 0
        dias_restantes = (obra.previsao_termino - hoje).days if obra.previsao_termino and obra.previsao_termino >= hoje else 0

        # Contadores de diários, medições, vistorias
        num_diarios = obra.diarios.count() if hasattr(obra, 'diarios') else 0
        num_medicoes = obra.medicoes.count() if hasattr(obra, 'medicoes') else 0
        num_vistorias = obra.vistorias.count() if hasattr(obra, 'vistorias') else 0

        return Response({
            'obra_id': obra.id,
            'id_obra': obra.id_obra,
            'nome': obra.nome or obra.objeto_contratado,
            'status': obra.status,
            'valor_contrato': float(obra.valor_contrato),
            'percentual_executado': 0.0,
            'valor_executado': 0.0,
            'num_medicoes': num_medicoes,
            'num_diarios': num_diarios,
            'num_vistorias': num_vistorias,
            'dias_de_obra': dias_de_obra,
            'dias_restantes': dias_restantes,
            'ultima_publicacao': None,
        })

    @action(detail=False, methods=['get'], url_path='dashboard-geral', permission_classes=[permissions.IsAuthenticated, IsProinfra])
    def dashboard_geral(self, request):
        total_obras = Obra.objects.count()
        ativas = Obra.objects.filter(status='ativa').count()
        paralisadas = Obra.objects.filter(status='paralisada').count()
        concluidas = Obra.objects.filter(status='concluida').count()
        canceladas = Obra.objects.filter(status='cancelada').count()

        obras_recentes = ObraListSerializer(
            Obra.objects.select_related('empresa__usuario').order_by('-criado_em')[:5],
            many=True,
            context={'request': request}
        ).data

        return Response({
            'total_obras': total_obras,
            'ativas': ativas,
            'paralisadas': paralisadas,
            'concluidas': concluidas,
            'canceladas': canceladas,
            'medicoes_pendentes': 0,
            'obras_alerta_diario': 0,
            'obras_recentes': obras_recentes,
        })
