import datetime
from decimal import Decimal
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from apps.obras.models import Obra
from apps.vistorias.models import Vistoria
from apps.diarios.models import Diario
from apps.medicoes.models import Medicao, ItemMedicao
from .utils import gerar_pdf, obter_imagem_base64


def verificar_acesso_obra(user, obra):
    """
    Verifica se o usuário autenticado tem permissão para visualizar dados e relatórios da obra.
    """
    if user.tipo == 'proinfra':
        return True
    elif user.tipo == 'engenheiro':
        return True
    elif user.tipo == 'empresa' and hasattr(user, 'empresa'):
        if obra.empresa_id == user.empresa.id:
            return True
    raise PermissionDenied('Você não possui permissão para acessar os relatórios desta obra.')


class RelatorioDiarioObraView(APIView):
    """
    Gera o PDF consolidado do Diário de Obra da UFSM para uma obra específica,
    com suporte a filtro por intervalo de datas.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra, pk=id)
        verificar_acesso_obra(request.user, obra)

        data_inicio_str = request.query_params.get('data_inicio')
        data_fim_str = request.query_params.get('data_fim')
        download = request.query_params.get('download', 'false').lower() == 'true'

        diarios_qs = obra.diarios.select_related('empresa__usuario', 'visto_por__usuario').prefetch_related('colaboradores', 'anexos', 'comentarios__engenheiro__usuario').all().order_by('data_publicacao')

        if data_inicio_str:
            try:
                dt_ini = datetime.datetime.strptime(data_inicio_str, '%Y-%m-%d').date()
                diarios_qs = diarios_qs.filter(data_publicacao__date__gte=dt_ini)
            except ValueError:
                pass

        if data_fim_str:
            try:
                dt_fim = datetime.datetime.strptime(data_fim_str, '%Y-%m-%d').date()
                diarios_qs = diarios_qs.filter(data_publicacao__date__lte=dt_fim)
            except ValueError:
                pass

        diarios_list = []
        for d in diarios_qs:
            fotos_base64 = []
            for anexo in d.anexos.all():
                if anexo.tipo == 'foto' and anexo.arquivo:
                    data_uri = obter_imagem_base64(anexo.arquivo)
                    if data_uri:
                        fotos_base64.append({
                            'data_uri': data_uri,
                            'legenda': anexo.legenda,
                        })
            d.fotos_base64 = fotos_base64
            diarios_list.append(d)

        hoje_formatado = datetime.date.today().strftime('%d/%m/%Y')
        nome_arquivo = f"diario_obras_{obra.id_obra.replace('/', '_')}.pdf"

        contexto = {
            'obra': obra,
            'diarios': diarios_list,
            'data_inicio_filtro': data_inicio_str,
            'data_fim_filtro': data_fim_str,
            'data_emissao': hoje_formatado,
        }

        return gerar_pdf('relatorios/diario_obras.html', contexto, nome_arquivo, request=request, download=download)


class RelatorioVistoriaView(APIView):
    """
    Gera o PDF oficial de um relatório individual de vistoria técnica realizada por Engenheiro Fiscal.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        vistoria = get_object_or_404(
            Vistoria.objects.select_related('obra__empresa__usuario', 'engenheiro__usuario').prefetch_related('fotos'),
            pk=id
        )
        verificar_acesso_obra(request.user, vistoria.obra)
        download = request.query_params.get('download', 'false').lower() == 'true'

        fotos_base64 = []
        for foto in vistoria.fotos.all().order_by('ordem', 'id'):
            if foto.arquivo:
                data_uri = obter_imagem_base64(foto.arquivo)
                if data_uri:
                    fotos_base64.append({
                        'data_uri': data_uri,
                        'legenda': foto.legenda,
                    })

        hoje_formatado = datetime.date.today().strftime('%d/%m/%Y')
        nome_arquivo = f"vistoria_{vistoria.id}_{vistoria.obra.id_obra.replace('/', '_')}.pdf"

        contexto = {
            'obra': vistoria.obra,
            'vistoria': vistoria,
            'fotos_base64': fotos_base64,
            'data_emissao': hoje_formatado,
        }

        return gerar_pdf('relatorios/vistoria.html', contexto, nome_arquivo, request=request, download=download)


class RelatorioMedicoesView(APIView):
    """
    Gera o PDF consolidado com o extrato e histórico de todas as medições de uma obra.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra.objects.select_related('empresa__usuario'), pk=id)
        verificar_acesso_obra(request.user, obra)
        download = request.query_params.get('download', 'false').lower() == 'true'

        medicoes_qs = obra.medicoes.select_related('aprovada_por__usuario', 'empresa__usuario').prefetch_related('itens__item_orcamento__orcamento').all().order_by('numero')

        medicoes_list = []
        total_aprovado = Decimal('0.00')
        acumulado = Decimal('0.00')

        for m in medicoes_qs:
            v_total = Decimal(str(m.valor_total))
            if m.status == 'aprovada':
                total_aprovado += v_total
                acumulado += v_total
            
            m.valor_acumulado = acumulado
            medicoes_list.append(m)

        valor_total_orcamento = obra.valor_contrato
        if hasattr(obra, 'orcamento') and obra.orcamento:
            itens_folha = obra.orcamento.itens.filter(eh_item_pai=False)
            if itens_folha.exists():
                valor_total_orcamento = sum((i.valor_total_reajustado for i in itens_folha), Decimal('0.00'))

        percentual_executado = float(round((total_aprovado / valor_total_orcamento) * Decimal('100.0'), 2)) if valor_total_orcamento > Decimal('0.00') else 0.0
        saldo_restante = max(Decimal('0.00'), valor_total_orcamento - total_aprovado)

        hoje_formatado = datetime.date.today().strftime('%d/%m/%Y')
        nome_arquivo = f"resumo_medicoes_{obra.id_obra.replace('/', '_')}.pdf"

        contexto = {
            'obra': obra,
            'medicoes': medicoes_list,
            'total_aprovado': float(total_aprovado),
            'valor_total_orcamento': float(valor_total_orcamento),
            'percentual_executado': percentual_executado,
            'saldo_restante': float(saldo_restante),
            'data_emissao': hoje_formatado,
        }

        return gerar_pdf('relatorios/medicao_resumo.html', contexto, nome_arquivo, request=request, download=download)


class RelatorioOrcamentoAcumuladoView(APIView):
    """
    Gera o PDF hierárquico consolidado do Orçamento com valores unitários reajustados,
    quantidades medidas acumuladas e saldo restante.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra.objects.select_related('empresa__usuario'), pk=id)
        verificar_acesso_obra(request.user, obra)
        download = request.query_params.get('download', 'false').lower() == 'true'

        orcamento = getattr(obra, 'orcamento', None)
        itens_orcamento = []
        total_contratado = Decimal('0.00')
        total_medido = Decimal('0.00')

        if orcamento:
            itens_qs = orcamento.itens.select_related('orcamento').prefetch_related('itens_medicao__medicao').all().order_by('ordem', 'id')

            # Pré-calcula medições aprovadas
            for item in itens_qs:
                if not item.eh_item_pai:
                    # Medições aprovadas
                    itens_medicao_aprovadas = item.itens_medicao.filter(medicao__status='aprovada')
                    qtd_medida = sum((im.quantidade for im in itens_medicao_aprovadas), Decimal('0.0000'))
                    v_unit = item.valor_unitario_reajustado
                    v_total_item = item.valor_total_reajustado
                    v_medido = round(qtd_medida * v_unit, 4)
                    saldo_qtd = max(Decimal('0.0000'), item.quantidade_contratada - qtd_medida)
                    perc_exec = float(round((v_medido / v_total_item) * Decimal('100.0'), 2)) if v_total_item > 0 else 0.0

                    total_contratado += v_total_item
                    total_medido += v_medido

                    item.qtd_medida = float(qtd_medida)
                    item.valor_medido = float(v_medido)
                    item.saldo_qtd = float(saldo_qtd)
                    item.percentual_executado = perc_exec
                else:
                    item.qtd_medida = 0.0
                    item.valor_medido = float(item.valor_total_reajustado) # pai representa total
                    item.saldo_qtd = 0.0
                    item.percentual_executado = 0.0

                itens_orcamento.append(item)

        percentual_geral = float(round((total_medido / total_contratado) * Decimal('100.0'), 2)) if total_contratado > 0 else 0.0
        hoje_formatado = datetime.date.today().strftime('%d/%m/%Y')
        nome_arquivo = f"orcamento_{obra.id_obra.replace('/', '_')}.pdf"

        contexto = {
            'obra': obra,
            'orcamento': orcamento,
            'itens_orcamento': itens_orcamento,
            'total_contratado': float(total_contratado if total_contratado > 0 else obra.valor_contrato),
            'total_medido': float(total_medido),
            'percentual_geral': percentual_geral,
            'data_emissao': hoje_formatado,
        }

        return gerar_pdf('relatorios/orcamento_acumulado.html', contexto, nome_arquivo, request=request, download=download)
