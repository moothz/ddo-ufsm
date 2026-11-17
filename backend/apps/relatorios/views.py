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
        logo_empresa_base64 = obter_imagem_base64(obra.empresa.logo) if obra.empresa and obra.empresa.logo else ''

        contexto = {
            'obra': obra,
            'diarios': diarios_list,
            'data_inicio_filtro': data_inicio_str,
            'data_fim_filtro': data_fim_str,
            'data_emissao': hoje_formatado,
            'logo_empresa_base64': logo_empresa_base64,
        }

        return gerar_pdf('relatorios/diario_obras.html', contexto, nome_arquivo, request=request, download=download)


class RelatorioVistoriaView(APIView):
    """
    Gera o PDF oficial de um relatório individual de vistoria técnica realizada por Engenheiro Fiscal.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        vistoria = get_object_or_404(
            Vistoria.objects.select_related(
                'obra__empresa__usuario',
                'engenheiro__usuario',
                'medicao_vinculada'
            ).prefetch_related(
                'fotos',
                'pareceres__engenheiro__usuario',
                'pareceres__fotos'
            ),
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
    Gera o PDF consolidado com o extrato e histórico das medições de uma obra,
    suportando seleção de medições específicas e detalhamento completo com itens do orçamento.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra.objects.select_related('empresa__usuario'), pk=id)
        verificar_acesso_obra(request.user, obra)
        download = request.query_params.get('download', 'false').lower() == 'true'

        medicao_id = request.query_params.get('medicao_id')
        medicoes_ids_str = request.query_params.get('medicoes_ids')

        todas_medicoes_qs = obra.medicoes.select_related('aprovada_por__usuario', 'empresa__usuario').prefetch_related('itens__item_orcamento__orcamento').all().order_by('numero')

        if medicao_id:
            medicoes_list = [m for m in todas_medicoes_qs if str(m.id) == str(medicao_id)]
        elif medicoes_ids_str:
            ids_set = set([i.strip() for i in medicoes_ids_str.split(',') if i.strip()])
            medicoes_list = [m for m in todas_medicoes_qs if str(m.id) in ids_set]
        else:
            medicoes_list = list(todas_medicoes_qs)

        # Calcula acumulado sequencial geral para exibição
        acumulado_geral = Decimal('0.00')
        acumulado_por_id = {}
        total_aprovado = Decimal('0.00')
        for m in todas_medicoes_qs:
            v_total = Decimal(str(m.valor_total))
            if m.status == 'aprovada':
                total_aprovado += v_total
                acumulado_geral += v_total
            acumulado_por_id[m.id] = acumulado_geral

        for m in medicoes_list:
            m.valor_acumulado = acumulado_por_id.get(m.id, Decimal('0.00'))

        valor_total_orcamento = obra.valor_contrato
        orcamento = getattr(obra, 'orcamento', None)
        if orcamento:
            itens_folha = orcamento.itens.filter(eh_item_pai=False)
            if itens_folha.exists():
                valor_total_orcamento = sum((i.valor_total_reajustado for i in itens_folha), Decimal('0.00'))

        percentual_executado = float(round((total_aprovado / valor_total_orcamento) * Decimal('100.0'), 2)) if valor_total_orcamento > Decimal('0.00') else 0.0
        saldo_restante = max(Decimal('0.00'), valor_total_orcamento - total_aprovado)

        total_selecionado = sum((Decimal(str(m.valor_total)) for m in medicoes_list), Decimal('0.00'))
        percentual_selecionado = float(round((total_selecionado / valor_total_orcamento) * Decimal('100.0'), 2)) if valor_total_orcamento > Decimal('0.00') else 0.0
        for m in medicoes_list:
            v_m = Decimal(str(m.valor_total))
            m.percentual_obra = float(round((v_m / valor_total_orcamento) * Decimal('100.0'), 2)) if valor_total_orcamento > Decimal('0.00') else 0.0

        # Itens completos da planilha orçamentária com realce dos medidos na seleção
        itens_detalhe = []
        if orcamento:
            itens_qs = list(orcamento.itens.select_related('orcamento').prefetch_related('itens_medicao__medicao').all().order_by('ordem', 'id'))
            medicoes_filtradas_ids = set([m.id for m in medicoes_list])

            def _fmt_num(val):
                d = Decimal(str(val)).quantize(Decimal('0.0001'))
                s = format(d.normalize(), 'f')
                return s if s not in ('-0', '') else '0'

            # Passo 1: Calcula valores para todos os itens folha
            for item in itens_qs:
                if not item.eh_item_pai:
                    ims_selecionadas = [im for im in item.itens_medicao.all() if im.medicao_id in medicoes_filtradas_ids]
                    qtd_nesta = sum((im.quantidade for im in ims_selecionadas), Decimal('0.0000'))
                    foi_medido = qtd_nesta > Decimal('0.0000')

                    ims_aprovadas = [im for im in item.itens_medicao.all() if im.medicao.status == 'aprovada']
                    qtd_acumulada = sum((im.quantidade for im in ims_aprovadas), Decimal('0.0000'))

                    v_unit = item.valor_unitario_reajustado
                    v_total_nesta = round(qtd_nesta * v_unit, 2)
                    saldo_qtd = max(Decimal('0.0000'), item.quantidade_contratada - qtd_acumulada)
                    pct_nesta = (qtd_nesta / item.quantidade_contratada * Decimal('100')) if item.quantidade_contratada > Decimal('0') else Decimal('0')

                    item.foi_medido = foi_medido
                    item.qtd_nesta = float(qtd_nesta)
                    item.qtd_nesta_formatada = f"{_fmt_num(pct_nesta)}% ({_fmt_num(qtd_nesta)})"
                    item.valor_nesta = float(v_total_nesta)
                    item._valor_nesta_dec = v_total_nesta
                    item.qtd_acumulada = float(qtd_acumulada)
                    item.saldo_qtd = float(saldo_qtd)

            # Passo 2: Calcula subtotais medidos nos itens pai / subtítulos a partir das folhas descendentes
            folhas_list = [it for it in itens_qs if not it.eh_item_pai]
            for item in itens_qs:
                if item.eh_item_pai:
                    prefixo = f"{item.codigo}."
                    soma_nesta = sum((f._valor_nesta_dec for f in folhas_list if f.codigo.startswith(prefixo)), Decimal('0.00'))
                    item.foi_medido = False
                    item.qtd_nesta = 0.0
                    item.qtd_nesta_formatada = "-"
                    item.valor_nesta = float(soma_nesta)
                    item.qtd_acumulada = 0.0
                    item.saldo_qtd = 0.0
                itens_detalhe.append(item)

        hoje_formatado = datetime.date.today().strftime('%d/%m/%Y')
        if len(medicoes_list) == 1:
            nome_arquivo = f"medicao_{medicoes_list[0].numero}_{obra.id_obra.replace('/', '_')}.pdf"
        else:
            nome_arquivo = f"resumo_medicoes_{obra.id_obra.replace('/', '_')}.pdf"

        logo_empresa_base64 = obter_imagem_base64(obra.empresa.logo) if obra.empresa and obra.empresa.logo else ''

        contexto = {
            'obra': obra,
            'orcamento': orcamento,
            'medicoes': medicoes_list,
            'todas_medicoes_count': todas_medicoes_qs.count(),
            'total_selecionado': float(total_selecionado),
            'percentual_selecionado': percentual_selecionado,
            'total_aprovado': float(total_aprovado),
            'valor_total_orcamento': float(valor_total_orcamento),
            'percentual_executado': percentual_executado,
            'saldo_restante': float(saldo_restante),
            'itens_detalhe': itens_detalhe,
            'data_emissao': hoje_formatado,
            'filtro_ativo': bool(medicao_id or medicoes_ids_str),
            'logo_empresa_base64': logo_empresa_base64,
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
            itens_qs = list(orcamento.itens.select_related('orcamento').prefetch_related('itens_medicao__medicao').all().order_by('ordem', 'id'))

            # Passo 1: Pré-calcula medições aprovadas nos itens folha
            for item in itens_qs:
                if not item.eh_item_pai:
                    itens_medicao_aprovadas = [im for im in item.itens_medicao.all() if im.medicao.status == 'aprovada']
                    qtd_medida = sum((im.quantidade for im in itens_medicao_aprovadas), Decimal('0.0000'))
                    v_unit = item.valor_unitario_reajustado
                    v_total_item = item.valor_total_reajustado
                    v_medido = round(qtd_medida * v_unit, 4)
                    saldo_qtd = max(Decimal('0.0000'), item.quantidade_contratada - qtd_medida)
                    perc_exec = float(round((v_medido / v_total_item) * Decimal('100.0'), 2)) if v_total_item > 0 else 0.0

                    total_contratado += v_total_item
                    total_medido += v_medido

                    item._v_medido_dec = v_medido
                    item.qtd_medida = float(qtd_medida)
                    item.valor_medido = float(v_medido)
                    item.saldo_qtd = float(saldo_qtd)
                    item.percentual_executado = perc_exec

            # Passo 2: Calcula subtotais medidos e % executado dos itens pai e subtítulos
            folhas_list = [it for it in itens_qs if not it.eh_item_pai]
            for item in itens_qs:
                if item.eh_item_pai:
                    prefixo = f"{item.codigo}."
                    v_medido_pai = sum((f._v_medido_dec for f in folhas_list if f.codigo.startswith(prefixo)), Decimal('0.0000'))
                    v_total_pai = item.valor_total_reajustado
                    perc_pai = float(round((v_medido_pai / v_total_pai) * Decimal('100.0'), 2)) if v_total_pai > 0 else 0.0
                    item.qtd_medida = 0.0
                    item.valor_medido = float(v_medido_pai)
                    item.saldo_qtd = 0.0
                    item.percentual_executado = perc_pai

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
