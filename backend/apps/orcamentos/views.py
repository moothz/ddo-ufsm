from decimal import Decimal
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from apps.accounts.permissions import IsProinfra, IsEngenheiroVinculado, IsEmpresaVinculada
from apps.obras.models import Obra
from .models import Orcamento, ItemOrcamento
from .serializers import (
    OrcamentoSerializer,
    ItemOrcamentoSerializer,
    ItemOrcamentoUpdateSerializer,
    OrcamentoReajusteSerializer,
    OrcamentoResumoItemSerializer,
)
from .importers import OrcamentoImporter


def _can_edit_orcamento(user, obra):
    if user.tipo == 'proinfra' or user.is_superuser:
        return True
    if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
        return obra.engenheiros.filter(id=user.engenheiro.id).exists()
    return False


def _can_view_orcamento(user, obra):
    if user.tipo == 'proinfra' or user.is_superuser:
        return True
    if user.tipo == 'engenheiro':
        return True
    if user.tipo == 'empresa' and hasattr(user, 'empresa'):
        return obra.empresa_id == user.empresa.id
    return False


class ObraOrcamentoView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_view_orcamento(request.user, obra):
            return Response({'detail': 'Você não tem permissão para visualizar este orçamento.'}, status=status.HTTP_403_FORBIDDEN)

        orcamento = getattr(obra, 'orcamento', None)
        if not orcamento:
            return Response({'detail': 'Nenhum orçamento cadastrado para esta obra.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = OrcamentoSerializer(orcamento, context={'request': request})
        return Response(serializer.data)

    def delete(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_edit_orcamento(request.user, obra):
            return Response(
                {'detail': 'Apenas administradores PROINFRA ou engenheiros fiscais vinculados podem excluir o orçamento.'},
                status=status.HTTP_403_FORBIDDEN
            )

        orcamento = getattr(obra, 'orcamento', None)
        if not orcamento:
            return Response({'detail': 'Nenhum orçamento cadastrado para esta obra.'}, status=status.HTTP_404_NOT_FOUND)

        if obra.medicoes.filter(status='aprovada').exists():
            return Response(
                {'detail': 'Não é possível excluir a planilha orçamentária pois existem medições aprovadas vinculadas a esta obra.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            from apps.medicoes.models import ItemMedicao
            ItemMedicao.objects.filter(item_orcamento__orcamento=orcamento).delete()
            orcamento.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)


class ObraOrcamentoImportarView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_edit_orcamento(request.user, obra):
            return Response({'detail': 'Apenas administradores PROINFRA ou engenheiros fiscais vinculados podem importar o orçamento.'}, status=status.HTTP_403_FORBIDDEN)

        arquivo = request.FILES.get('arquivo') or request.FILES.get('file')
        if not arquivo:
            return Response({'detail': 'Nenhum arquivo enviado. Envie um arquivo Excel (.xlsx).'}, status=status.HTTP_400_BAD_REQUEST)

        substituir_raw = request.data.get('substituir', request.query_params.get('substituir', 'false'))
        substituir = str(substituir_raw).lower() in ['true', '1', 't', 'yes']

        try:
            importer = OrcamentoImporter(arquivo)
            relatorio = importer.importar(obra, arquivo_nome=arquivo.name, substituir=substituir)
            return Response({
                'status': 'success',
                'mensagem': f"Orçamento importado com sucesso! {relatorio['itens_importados']} itens processados.",
                'relatorio': relatorio
            }, status=status.HTTP_201_CREATED)
        except ValueError as ve:
            return Response({'detail': str(ve)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'detail': f'Erro ao processar planilha de orçamento: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)


class ObraOrcamentoReajusteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_edit_orcamento(request.user, obra):
            return Response({'detail': 'Permissão negada para alterar reajuste.'}, status=status.HTTP_403_FORBIDDEN)

        orcamento = getattr(obra, 'orcamento', None)
        if not orcamento:
            return Response({'detail': 'Nenhum orçamento cadastrado para esta obra.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = OrcamentoReajusteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        orcamento.reajuste_percentual = serializer.validated_data['reajuste_percentual']
        orcamento.reajuste_data_base = serializer.validated_data['reajuste_data_base']
        orcamento.save()

        return Response(OrcamentoSerializer(orcamento, context={'request': request}).data)


class ObraOrcamentoResumoView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_view_orcamento(request.user, obra):
            return Response({'detail': 'Permissão negada.'}, status=status.HTTP_403_FORBIDDEN)

        orcamento = getattr(obra, 'orcamento', None)
        if not orcamento:
            return Response({'detail': 'Nenhum orçamento cadastrado.'}, status=status.HTTP_404_NOT_FOUND)

        incluir_pais = str(request.query_params.get('incluir_pais', 'false')).lower() in ['true', '1', 't', 'yes']
        if incluir_pais:
            itens = orcamento.itens.all().order_by('ordem', 'id')
        else:
            itens = orcamento.itens.filter(eh_item_pai=False).order_by('ordem', 'id')
        resumo_data = []

        for item in itens:
            if item.eh_item_pai:
                valor_total_pai = item.valor_total_reajustado
                resumo_data.append({
                    'id': item.id,
                    'codigo': item.codigo,
                    'descricao': item.descricao,
                    'unidade': item.unidade,
                    'eh_item_pai': True,
                    'quantidade_contratada': 0.0,
                    'valor_unitario_base': 0.0,
                    'valor_unitario_reajustado': 0.0,
                    'valor_total_contratado': float(valor_total_pai),
                    'valor_total_reajustado': float(valor_total_pai),
                    'quantidade_acumulada_medicoes': 0.0,
                    'saldo_quantidade': 0.0,
                    'saldo_valor': 0.0,
                })
                continue

            qtd_acumulada = Decimal('0.0000')
            # Acumula quantidades apenas de medições APROVADAS
            if hasattr(item, 'itens_medicao'):
                medicoes_aprovadas = item.itens_medicao.filter(medicao__status='aprovada')
                qtd_acumulada = sum((im.quantidade for im in medicoes_aprovadas), Decimal('0.0000'))

            saldo_qtd = max(Decimal('0.0000'), item.quantidade_contratada - qtd_acumulada)
            valor_unit_reaj = item.valor_unitario_reajustado
            valor_total_contratado = round(item.quantidade_contratada * valor_unit_reaj, 4)
            saldo_valor = round(saldo_qtd * valor_unit_reaj, 4)

            resumo_data.append({
                'id': item.id,
                'codigo': item.codigo,
                'descricao': item.descricao,
                'unidade': item.unidade,
                'eh_item_pai': False,
                'quantidade_contratada': float(item.quantidade_contratada),
                'valor_unitario_base': float(item.valor_unitario),
                'valor_unitario_reajustado': float(valor_unit_reaj),
                'valor_total_contratado': float(valor_total_contratado),
                'valor_total_reajustado': float(valor_total_contratado),
                'quantidade_acumulada_medicoes': float(qtd_acumulada),
                'saldo_quantidade': float(saldo_qtd),
                'saldo_valor': float(saldo_valor),
            })

        return Response(resumo_data)


class ItemOrcamentoViewSet(viewsets.ModelViewSet):
    queryset = ItemOrcamento.objects.all()
    serializer_class = ItemOrcamentoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ['update', 'partial_update']:
            return ItemOrcamentoUpdateSerializer
        return ItemOrcamentoSerializer

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        obra = obj.orcamento.obra
        if self.action in ['update', 'partial_update', 'destroy']:
            if not _can_edit_orcamento(request.user, obra):
                self.permission_denied(request, message='Permissão negada para editar este item de orçamento.')
        else:
            if not _can_view_orcamento(request.user, obra):
                self.permission_denied(request, message='Permissão negada para visualizar este item.')
