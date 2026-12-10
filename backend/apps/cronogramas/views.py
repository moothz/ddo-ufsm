import io
from decimal import Decimal
import openpyxl
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.obras.models import Obra
from apps.accounts.permissions import IsProinfra, IsEngenheiroVinculado
from .models import Cronograma, ItemCronograma
from .serializers import CronogramaSerializer, ItemCronogramaSerializer
from .importers import CronogramaImporter


def verificar_acesso_obra(user, obra):
    """
    Verifica se o usuário pode visualizar o cronograma da obra.
    """
    if user.tipo == 'proinfra' or user.is_superuser:
        return True
    if user.tipo == 'engenheiro':
        return True
    if user.tipo == 'empresa' and hasattr(user, 'empresa'):
        if obra.empresa_id == user.empresa.id:
            return True
    raise PermissionDenied('Você não tem permissão para acessar o cronograma desta obra.')


def verificar_permissao_edicao_obra(user, obra):
    """
    Verifica se o usuário pode editar / importar o cronograma (PROINFRA ou Engenheiro Vinculado).
    """
    if user.tipo == 'proinfra' or user.is_superuser:
        return True
    if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
        if obra.engenheiros.filter(id=user.engenheiro.id).exists():
            return True
    raise PermissionDenied('Apenas administradores PROINFRA ou Engenheiros Fiscais vinculados a esta obra podem importar/editar o cronograma.')


class CronogramaObraView(APIView):
    """
    Recupera os dados completos do cronograma físico-financeiro de uma obra específica.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra, pk=id)
        verificar_acesso_obra(request.user, obra)

        try:
            cronograma = obra.cronograma
            serializer = CronogramaSerializer(cronograma, context={'request': request})
            data = serializer.data

            # Comparativo previsto vs executado
            medicoes_aprovadas = obra.medicoes.filter(status='aprovada').order_by('numero')
            total_aprovado = sum((Decimal(str(m.valor_total)) for m in medicoes_aprovadas), Decimal('0.00'))

            valor_orc = obra.valor_contrato_atualizado
            if hasattr(obra, 'orcamento') and obra.orcamento:
                itens_folha = obra.orcamento.itens.filter(eh_item_pai=False)
                if itens_folha.exists():
                    valor_orc = sum((i.valor_total_reajustado for i in itens_folha), Decimal('0.00'))

            perc_real = float(round((total_aprovado / valor_orc) * Decimal('100.0'), 2)) if valor_orc > 0 else 0.0

            data['percentual_executado_real'] = perc_real
            data['valor_executado_real'] = float(total_aprovado)
            return Response(data)
        except Cronograma.DoesNotExist:
            return Response(
                {'detalhe': 'Esta obra ainda não possui cronograma físico-financeiro importado.', 'itens': [], 'totais_etapas': {}},
                status=status.HTTP_200_OK
            )


class DownloadCronogramaView(APIView):
    """
    Faz o download seguro da planilha do cronograma (arquivo original no storage S3 ou geração XLSX via openpyxl).
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra, pk=id)
        verificar_acesso_obra(request.user, obra)

        try:
            cronograma = obra.cronograma
        except Cronograma.DoesNotExist:
            return Response({'erro': 'Nenhum cronograma cadastrado para esta obra.'}, status=status.HTTP_404_NOT_FOUND)

        safe_id_obra = (obra.id_obra or str(obra.id)).replace('/', '_')
        filename = f"cronograma_{safe_id_obra}.xlsx"

        # 1. Tenta ler o arquivo original diretamente do storage (S3/local)
        if cronograma.arquivo_original and cronograma.arquivo_original.name:
            try:
                with cronograma.arquivo_original.open('rb') as f:
                    file_bytes = f.read()
                if file_bytes:
                    response = HttpResponse(
                        file_bytes,
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = f'attachment; filename="{filename}"'
                    return response
            except Exception:
                pass

        # 2. Fallback: gera a planilha .xlsx a partir dos itens e etapas cadastrados no banco
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Cronograma Físico-Financeiro'

        etapas = (cronograma.totais_etapas or {}).get('etapas', [])
        ws.append([f"Obra: [{obra.id_obra}] {obra.nome or obra.objeto_contratado}"])
        ws.append([f"Contrato: {obra.numero_contrato} | Processo: {obra.numero_processo}"])
        ws.append([])

        headers = ['Item', 'Descrição dos Serviços', 'Total (R$)', 'Total (%)'] + list(etapas)
        ws.append(headers)

        for item in cronograma.itens.all().order_by('ordem', 'id'):
            row = [
                item.codigo,
                item.descricao,
                float(item.valor_total),
                f"{item.percentual}%",
            ]
            dados_mensais = item.dados_mensais or {}
            for etapa in etapas:
                cel = dados_mensais.get(etapa)
                if cel:
                    perc = cel.get('percentual', 0)
                    val = cel.get('valor', 0)
                    row.append(f"{perc}%\n{val:.2f}")
                else:
                    row.append('')
            ws.append(row)

        totais = cronograma.totais_etapas or {}
        if etapas:
            ws.append(['Porcentagem', ''] + ['', ''] + [totais.get('porcentagem', {}).get(e, 0) for e in etapas])
            ws.append(['Custo', ''] + ['', ''] + [totais.get('custo', {}).get(e, 0) for e in etapas])
            ws.append(['Porcentagem Acumulada', ''] + ['', ''] + [totais.get('porcentagem_acumulada', {}).get(e, 0) for e in etapas])
            ws.append(['Custo Acumulado', ''] + ['', ''] + [totais.get('custo_acumulado', {}).get(e, 0) for e in etapas])

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class ImportarCronogramaView(APIView):
    """
    Importa um arquivo Excel (.xlsx) contendo o cronograma físico-financeiro exportado do OrcaFascio.
    """
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, id):
        obra = get_object_or_404(Obra, pk=id)
        verificar_permissao_edicao_obra(request.user, obra)

        arquivo = request.FILES.get('arquivo')
        if not arquivo:
            return Response({'erro': 'Nenhum arquivo enviado.'}, status=status.HTTP_400_BAD_REQUEST)

        nome = arquivo.name.lower()
        if not (nome.endswith('.xlsx') or nome.endswith('.xls')):
            return Response({'erro': 'O arquivo deve ser uma planilha Excel (.xlsx).'}, status=status.HTTP_400_BAD_REQUEST)

        substituir = request.data.get('substituir', 'true').lower() == 'true'

        importer = CronogramaImporter(obra, arquivo.read(), nome_arquivo=arquivo.name)
        resultado = importer.importar(substituir=substituir)

        if not resultado['sucesso']:
            return Response(resultado, status=status.HTTP_400_BAD_REQUEST)

        cronograma = obra.cronograma
        serializer = CronogramaSerializer(cronograma, context={'request': request})
        resposta = {
            'mensagem': f'Cronograma importado com sucesso! {resultado["itens_importados"]} itens processados.',
            'relatorio': resultado,
            'cronograma': serializer.data,
        }
        return Response(resposta, status=status.HTTP_201_CREATED)


class ItemCronogramaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para consulta e manipulação de itens individuais do cronograma.
    """
    queryset = ItemCronograma.objects.select_related('cronograma__obra').all()
    serializer_class = ItemCronogramaSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        obra_id = self.request.query_params.get('obra')
        if obra_id:
            qs = qs.filter(cronograma__obra_id=obra_id)
        return qs

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        if request.method in permissions.SAFE_METHODS:
            verificar_acesso_obra(request.user, obj.cronograma.obra)
        else:
            verificar_permissao_edicao_obra(request.user, obj.cronograma.obra)

