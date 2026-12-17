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
from .services import build_reajuste_demonstrativo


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


def _resolve_orcamento(obra, orcamento_id=None):
    if orcamento_id:
        return get_object_or_404(Orcamento, pk=orcamento_id, obra=obra)
    return getattr(obra, 'orcamento', None)


def _delete_orcamento(obra, orcamento):
    """Exclui uma planilha (original ou aditivo) validando ausência de medições aprovadas."""
    med_aprovada = orcamento.medicoes.filter(status='aprovada').exists()
    if orcamento.tipo == Orcamento.TIPO_ORIGINAL:
        med_aprovada = med_aprovada or obra.medicoes.filter(
            tipo_medicao='contrato',
            orcamento__isnull=True,
            status='aprovada',
        ).exists()

    if med_aprovada:
        return Response(
            {'detail': 'Não é possível excluir a planilha orçamentária pois existem medições aprovadas vinculadas a ela.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    was_aditivo = orcamento.tipo == Orcamento.TIPO_ADITIVO
    with transaction.atomic():
        from apps.medicoes.models import ItemMedicao
        ItemMedicao.objects.filter(item_orcamento__orcamento=orcamento).delete()
        orcamento.medicoes.update(orcamento=None)
        orcamento.delete()
        if was_aditivo:
            total_aditivos = obra.orcamentos.filter(tipo=Orcamento.TIPO_ADITIVO).count()
            Obra.objects.filter(pk=obra.pk).update(numero_aditivos=total_aditivos)

    return Response(status=status.HTTP_204_NO_CONTENT)


class ObraOrcamentosListCreateView(APIView):
    """Lista todas as planilhas (Original + Aditivos) ou cria um novo Termo Aditivo para a obra."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_view_orcamento(request.user, obra):
            return Response({'detail': 'Você não tem permissão para visualizar os orçamentos.'}, status=status.HTTP_403_FORBIDDEN)

        orcamentos = obra.orcamentos.prefetch_related('itens__item_pai').order_by('numero_aditivo', 'id')
        serializer = OrcamentoSerializer(orcamentos, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_edit_orcamento(request.user, obra):
            return Response(
                {'detail': 'Apenas administradores PROINFRA ou engenheiros fiscais vinculados podem adicionar aditivos.'},
                status=status.HTTP_403_FORBIDDEN
            )

        ultimo_aditivo = obra.orcamentos.filter(tipo=Orcamento.TIPO_ADITIVO).order_by('-numero_aditivo').first()
        proximo_num = (ultimo_aditivo.numero_aditivo + 1) if ultimo_aditivo else 1
        titulo = str(request.data.get('titulo') or '').strip() or f"Aditivo {proximo_num:02d}"

        orcamento = Orcamento.objects.create(
            obra=obra,
            tipo=Orcamento.TIPO_ADITIVO,
            numero_aditivo=proximo_num,
            titulo=titulo,
        )
        total_aditivos = obra.orcamentos.filter(tipo=Orcamento.TIPO_ADITIVO).count()
        if total_aditivos > (obra.numero_aditivos or 0):
            Obra.objects.filter(pk=obra.pk).update(numero_aditivos=total_aditivos)

        serializer = OrcamentoSerializer(orcamento, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class OrcamentoDetailView(APIView):
    """Consulta, atualiza título/reajuste ou exclui uma planilha orçamentária específica."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, orcamento_id):
        orcamento = get_object_or_404(Orcamento.objects.select_related('obra'), pk=orcamento_id)
        if not _can_view_orcamento(request.user, orcamento.obra):
            return Response({'detail': 'Permissão negada.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = OrcamentoSerializer(orcamento, context={'request': request})
        return Response(serializer.data)

    def patch(self, request, orcamento_id):
        orcamento = get_object_or_404(Orcamento.objects.select_related('obra'), pk=orcamento_id)
        if not _can_edit_orcamento(request.user, orcamento.obra):
            return Response({'detail': 'Permissão negada para alterar esta planilha.'}, status=status.HTTP_403_FORBIDDEN)

        if 'titulo' in request.data:
            orcamento.titulo = str(request.data.get('titulo') or '').strip()
        orcamento.save()
        serializer = OrcamentoSerializer(orcamento, context={'request': request})
        return Response(serializer.data)

    def delete(self, request, orcamento_id):
        orcamento = get_object_or_404(Orcamento.objects.select_related('obra'), pk=orcamento_id)
        if not _can_edit_orcamento(request.user, orcamento.obra):
            return Response(
                {'detail': 'Apenas administradores PROINFRA ou engenheiros fiscais vinculados podem excluir esta planilha.'},
                status=status.HTTP_403_FORBIDDEN
            )
        return _delete_orcamento(orcamento.obra, orcamento)


class ObraOrcamentoView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_view_orcamento(request.user, obra):
            return Response({'detail': 'Você não tem permissão para visualizar este orçamento.'}, status=status.HTTP_403_FORBIDDEN)

        orcamento_id = request.query_params.get('orcamento_id')
        orcamento = _resolve_orcamento(obra, orcamento_id=orcamento_id)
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

        orcamento_id = request.query_params.get('orcamento_id')
        orcamento = _resolve_orcamento(obra, orcamento_id=orcamento_id)
        if not orcamento:
            return Response({'detail': 'Nenhum orçamento cadastrado para esta obra.'}, status=status.HTTP_404_NOT_FOUND)

        return _delete_orcamento(obra, orcamento)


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

        orcamento_id = request.data.get('orcamento_id') or request.query_params.get('orcamento_id') or None
        tipo = request.data.get('tipo') or request.query_params.get('tipo') or None
        numero_aditivo = request.data.get('numero_aditivo') or request.query_params.get('numero_aditivo') or 0
        titulo = str(request.data.get('titulo') or '').strip()

        try:
            importer = OrcamentoImporter(arquivo)
            relatorio = importer.importar(
                obra,
                arquivo_nome=arquivo.name,
                substituir=substituir,
                orcamento_id=orcamento_id,
                tipo=tipo,
                numero_aditivo=int(numero_aditivo or 0),
                titulo=titulo,
            )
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
            orcamento = Orcamento.objects.create(
                obra=obra,
                tipo=Orcamento.TIPO_ORIGINAL,
                numero_aditivo=0,
                titulo='Orçamento Original',
            )

        serializer = OrcamentoReajusteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        orcamento.reajuste_percentual = serializer.validated_data['reajuste_percentual']
        if 'reajuste_data_base' in serializer.validated_data:
            orcamento.reajuste_data_base = serializer.validated_data['reajuste_data_base']
        if 'reajuste_valor_previsto' in serializer.validated_data:
            orcamento.reajuste_valor_previsto = serializer.validated_data['reajuste_valor_previsto']
        orcamento.save()

        return Response(OrcamentoSerializer(orcamento, context={'request': request}).data)


class ObraReajusteDemonstrativoView(APIView):
    """Retorna a planilha/demonstrativo de reajustes em separado do orçamento base."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_view_orcamento(request.user, obra):
            return Response({'detail': 'Permissão negada.'}, status=status.HTTP_403_FORBIDDEN)

        return Response(build_reajuste_demonstrativo(obra))


class ObraOrcamentoResumoView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, obra_id):
        obra = get_object_or_404(Obra, pk=obra_id)
        if not _can_view_orcamento(request.user, obra):
            return Response({'detail': 'Permissão negada.'}, status=status.HTTP_403_FORBIDDEN)

        orcamento_id = request.query_params.get('orcamento_id')
        orcamento = _resolve_orcamento(obra, orcamento_id=orcamento_id)
        if not orcamento:
            return Response({'detail': 'Nenhum orçamento cadastrado.'}, status=status.HTTP_404_NOT_FOUND)

        incluir_pais = str(request.query_params.get('incluir_pais', 'false')).lower() in ['true', '1', 't', 'yes']
        medicao_id = request.query_params.get('medicao_id')

        from apps.medicoes.models import Medicao
        from apps.medicoes.services import build_boletim_medicao

        medicao_em_edicao = None
        if medicao_id and str(medicao_id).isdigit():
            medicao_em_edicao = Medicao.objects.filter(pk=int(medicao_id), obra=obra).first()

        boletim = build_boletim_medicao(
            obra=obra,
            orcamento=orcamento,
            para_formulario=True,
            medicao_em_edicao=medicao_em_edicao,
            as_float=False,
        )

        resumo_data = []
        for linha in boletim['itens']:
            if not incluir_pais and linha['eh_item_pai']:
                continue

            if linha['eh_item_pai']:
                v_tot = float(linha['valor_total_contratado'])
                resumo_data.append({
                    'id': linha['id'],
                    'codigo': linha['codigo'],
                    'codigo_composicao': linha['codigo_composicao'],
                    'banco': linha['banco'],
                    'descricao': linha['descricao'],
                    'unidade': linha['unidade'],
                    'eh_item_pai': True,
                    'quantidade_contratada': 0.0,
                    'valor_unitario_base': 0.0,
                    'valor_unitario_reajustado': 0.0,
                    'valor_total_contratado': v_tot,
                    'valor_total_reajustado': v_tot,
                    'quantidade_acumulada_medicoes': 0.0,
                    'qtd_anterior': 0.0,
                    'pct_anterior': float(linha['pct_anterior']),
                    'valor_anterior': float(linha['valor_anterior']),
                    'saldo_quantidade': 0.0,
                    'saldo_valor': float(linha['valor_saldo']),
                })
                continue

            qtd_contratada = linha['quantidade_contratada']
            v_unit = linha['valor_unitario']
            v_tot = linha['valor_total_contratado']
            qtd_ant = linha['qtd_anterior']
            saldo_qtd_anterior = qtd_contratada - qtd_ant
            saldo_qtd_clamp = max(Decimal('0.0000'), saldo_qtd_anterior)
            saldo_valor_anterior = v_tot - linha['valor_anterior']

            resumo_data.append({
                'id': linha['id'],
                'codigo': linha['codigo'],
                'codigo_composicao': linha['codigo_composicao'],
                'banco': linha['banco'],
                'descricao': linha['descricao'],
                'unidade': linha['unidade'],
                'eh_item_pai': False,
                'quantidade_contratada': float(qtd_contratada),
                'valor_unitario_base': float(v_unit),
                'valor_unitario_reajustado': float(v_unit),
                'valor_total_contratado': float(v_tot),
                'valor_total_reajustado': float(v_tot),
                'quantidade_acumulada_medicoes': float(qtd_ant),
                'qtd_anterior': float(qtd_ant),
                'pct_anterior': float(linha['pct_anterior']),
                'valor_anterior': float(linha['valor_anterior']),
                'saldo_quantidade': float(saldo_qtd_clamp),
                'saldo_quantidade_real': float(saldo_qtd_anterior),
                'saldo_valor': float(max(Decimal('0.0000'), saldo_valor_anterior)),
                'saldo_valor_real': float(saldo_valor_anterior),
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
