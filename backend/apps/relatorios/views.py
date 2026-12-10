import datetime
from decimal import Decimal
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from apps.obras.models import Obra, MensagemObra
from apps.orcamentos.models import Orcamento
from apps.orcamentos.services import build_reajuste_demonstrativo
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
        dias_trabalhados_total = sum(1 for d in diarios_list if d.dia_trabalhado)
        dias_nao_trabalhados_total = len(diarios_list) - dias_trabalhados_total

        contexto = {
            'obra': obra,
            'diarios': diarios_list,
            'dias_trabalhados_total': dias_trabalhados_total,
            'dias_nao_trabalhados_total': dias_nao_trabalhados_total,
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


def _resolve_orcamento_relatorio(obra, orcamento_id=None):
    if orcamento_id:
        return get_object_or_404(Orcamento, pk=orcamento_id, obra=obra)
    return getattr(obra, 'orcamento', None)


def _render_reajuste_pdf(obra, request, medicao_destaque=None, download=False):
    demo = build_reajuste_demonstrativo(obra, medicao_destaque=medicao_destaque)
    hoje_formatado = datetime.date.today().strftime('%d/%m/%Y')
    logo_empresa_base64 = obter_imagem_base64(obra.empresa.logo) if obra.empresa and obra.empresa.logo else ''
    linha_destaque = next((l for l in demo['linhas'] if l['destacada']), None)

    sufixo = f"_medicao_{medicao_destaque.numero}" if medicao_destaque else ""
    nome_arquivo = f"reajuste{sufixo}_{obra.id_obra.replace('/', '_')}.pdf"
    contexto = {
        'obra': obra,
        'demo': demo,
        'linha_destaque': linha_destaque,
        'medicao_destaque': medicao_destaque,
        'data_emissao': hoje_formatado,
        'logo_empresa_base64': logo_empresa_base64,
    }
    return gerar_pdf('relatorios/reajuste_demonstrativo.html', contexto, nome_arquivo, request=request, download=download)


class RelatorioReajusteDemonstrativoView(APIView):
    """Gera o PDF separado do Demonstrativo de Reajustes Contratuais da obra."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra.objects.select_related('empresa__usuario'), pk=id)
        verificar_acesso_obra(request.user, obra)
        download = request.query_params.get('download', 'false').lower() == 'true'
        medicao_id = request.query_params.get('medicao_id')

        medicao_destaque = None
        if medicao_id:
            medicao_destaque = get_object_or_404(Medicao, pk=medicao_id, obra=obra, tipo_medicao=Medicao.TIPO_REAJUSTE)

        return _render_reajuste_pdf(obra, request, medicao_destaque=medicao_destaque, download=download)


class RelatorioMedicoesView(APIView):
    """
    Gera o PDF consolidado com o extrato e histórico das medições de uma obra,
    separando Medição de Contrato, Medição de Aditivo e Demonstrativo de Reajuste.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra.objects.select_related('empresa__usuario'), pk=id)
        verificar_acesso_obra(request.user, obra)
        download = request.query_params.get('download', 'false').lower() == 'true'

        medicao_id = request.query_params.get('medicao_id')
        medicoes_ids_str = request.query_params.get('medicoes_ids')
        tipo_param = request.query_params.get('tipo_medicao')
        orcamento_id_param = request.query_params.get('orcamento_id')

        base_qs = list(
            obra.medicoes.select_related(
                'aprovada_por__usuario', 'empresa__usuario', 'orcamento', 'medicao_referencia'
            ).prefetch_related('itens__item_orcamento__orcamento').all().order_by('numero', 'id')
        )

        if medicao_id:
            medicoes_list = [m for m in base_qs if str(m.id) == str(medicao_id)]
        elif medicoes_ids_str:
            ids_set = set([i.strip() for i in medicoes_ids_str.split(',') if i.strip()])
            medicoes_list = [m for m in base_qs if str(m.id) in ids_set]
        else:
            medicoes_list = list(base_qs)
            if tipo_param:
                medicoes_list = [m for m in medicoes_list if m.tipo_medicao == tipo_param]
            if orcamento_id_param and str(orcamento_id_param).isdigit():
                medicoes_list = [m for m in medicoes_list if m.orcamento_id == int(orcamento_id_param)]

        # Se todas as medições selecionadas (ou o filtro explícito) forem de reajuste, gera PDF do Demonstrativo em separado
        if tipo_param == Medicao.TIPO_REAJUSTE or (
            medicoes_list and all(m.tipo_medicao == Medicao.TIPO_REAJUSTE for m in medicoes_list)
        ):
            med_dest = medicoes_list[0] if len(medicoes_list) == 1 else None
            return _render_reajuste_pdf(obra, request, medicao_destaque=med_dest, download=download)

        # Resolve planilha orçamentária correspondente (Original ou Termo Aditivo específico)
        if orcamento_id_param:
            orcamento = _resolve_orcamento_relatorio(obra, orcamento_id=orcamento_id_param)
        elif medicoes_list and any(m.orcamento_id for m in medicoes_list):
            first_orc = next((m.orcamento for m in medicoes_list if m.orcamento_id), None)
            orcamento = first_orc
        else:
            orcamento = getattr(obra, 'orcamento', None)

        # Escopo de acumulado consistente com a planilha selecionada
        if orcamento and orcamento.tipo == Orcamento.TIPO_ADITIVO:
            todas_medicoes_qs = [
                m for m in base_qs
                if m.tipo_medicao == Medicao.TIPO_ADITIVO and m.orcamento_id == orcamento.id
            ]
        elif tipo_param in [Medicao.TIPO_CONTRATO, Medicao.TIPO_ADITIVO]:
            todas_medicoes_qs = [m for m in base_qs if m.tipo_medicao == tipo_param]
        else:
            todas_medicoes_qs = [m for m in base_qs if m.tipo_medicao == Medicao.TIPO_CONTRATO]

        if not medicoes_ids_str and not medicao_id:
            medicoes_list = [m for m in medicoes_list if m.tipo_medicao != Medicao.TIPO_REAJUSTE]

        # Calcula acumulado sequencial para exibição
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

        valor_total_orcamento = Decimal('0.00') if (orcamento and orcamento.tipo == Orcamento.TIPO_ADITIVO) else obra.valor_contrato_atualizado
        if orcamento:
            itens_folha = orcamento.itens.filter(eh_item_pai=False)
            if itens_folha.exists():
                valor_total_orcamento = sum((i.valor_total_base for i in itens_folha), Decimal('0.00'))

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

            for item in itens_qs:
                if not item.eh_item_pai:
                    ims_selecionadas = [im for im in item.itens_medicao.all() if im.medicao_id in medicoes_filtradas_ids]
                    qtd_nesta = sum((im.quantidade for im in ims_selecionadas), Decimal('0.0000'))
                    foi_medido = qtd_nesta > Decimal('0.0000')

                    ims_aprovadas = [im for im in item.itens_medicao.all() if im.medicao.status == 'aprovada']
                    qtd_acumulada = sum((im.quantidade for im in ims_aprovadas), Decimal('0.0000'))

                    v_unit = item.valor_unitario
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
        titulo_planilha = orcamento.titulo_exibicao if orcamento else 'Orçamento Original'
        eh_aditivo = bool(orcamento and orcamento.tipo == Orcamento.TIPO_ADITIVO)

        if len(medicoes_list) == 1:
            prefix = f"aditivo_{orcamento.numero_aditivo}_medicao_" if eh_aditivo else "medicao_"
            nome_arquivo = f"{prefix}{medicoes_list[0].numero}_{obra.id_obra.replace('/', '_')}.pdf"
        else:
            prefix = f"resumo_aditivo_{orcamento.numero_aditivo}_" if eh_aditivo else "resumo_medicoes_"
            nome_arquivo = f"{prefix}{obra.id_obra.replace('/', '_')}.pdf"

        logo_empresa_base64 = obter_imagem_base64(obra.empresa.logo) if obra.empresa and obra.empresa.logo else ''

        contexto = {
            'obra': obra,
            'orcamento': orcamento,
            'titulo_planilha': titulo_planilha,
            'eh_aditivo': eh_aditivo,
            'medicoes': medicoes_list,
            'todas_medicoes_count': len(todas_medicoes_qs),
            'total_selecionado': float(total_selecionado),
            'percentual_selecionado': percentual_selecionado,
            'total_aprovado': float(total_aprovado),
            'valor_total_orcamento': float(valor_total_orcamento),
            'percentual_executado': percentual_executado,
            'saldo_restante': float(saldo_restante),
            'itens_detalhe': itens_detalhe,
            'data_emissao': hoje_formatado,
            'filtro_ativo': bool(medicao_id or medicoes_ids_str or tipo_param or orcamento_id_param),
            'logo_empresa_base64': logo_empresa_base64,
        }

        return gerar_pdf('relatorios/medicao_resumo.html', contexto, nome_arquivo, request=request, download=download)


class RelatorioOrcamentoAcumuladoView(APIView):
    """
    Gera o PDF hierárquico consolidado do Orçamento (Original ou Termo Aditivo)
    com quantidades medidas acumuladas e saldo restante.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(Obra.objects.select_related('empresa__usuario'), pk=id)
        verificar_acesso_obra(request.user, obra)
        download = request.query_params.get('download', 'false').lower() == 'true'
        orcamento_id = request.query_params.get('orcamento_id')

        orcamento = _resolve_orcamento_relatorio(obra, orcamento_id=orcamento_id)
        itens_orcamento = []
        total_contratado = Decimal('0.00')
        total_medido = Decimal('0.00')

        if orcamento:
            itens_qs = list(orcamento.itens.select_related('orcamento').prefetch_related('itens_medicao__medicao').all().order_by('ordem', 'id'))

            for item in itens_qs:
                if not item.eh_item_pai:
                    itens_medicao_aprovadas = [im for im in item.itens_medicao.all() if im.medicao.status == 'aprovada']
                    qtd_medida = sum((im.quantidade for im in itens_medicao_aprovadas), Decimal('0.0000'))
                    v_unit = item.valor_unitario
                    v_total_item = item.valor_total_base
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

            folhas_list = [it for it in itens_qs if not it.eh_item_pai]
            for item in itens_qs:
                if item.eh_item_pai:
                    prefixo = f"{item.codigo}."
                    v_medido_pai = sum((f._v_medido_dec for f in folhas_list if f.codigo.startswith(prefixo)), Decimal('0.0000'))
                    v_total_pai = item.valor_total_base
                    perc_pai = float(round((v_medido_pai / v_total_pai) * Decimal('100.0'), 2)) if v_total_pai > 0 else 0.0
                    item.qtd_medida = 0.0
                    item.valor_medido = float(v_medido_pai)
                    item.saldo_qtd = 0.0
                    item.percentual_executado = perc_pai

                itens_orcamento.append(item)

        percentual_geral = float(round((total_medido / total_contratado) * Decimal('100.0'), 2)) if total_contratado > 0 else 0.0
        hoje_formatado = datetime.date.today().strftime('%d/%m/%Y')
        titulo_planilha = orcamento.titulo_exibicao if orcamento else 'Orçamento Original'
        eh_aditivo = bool(orcamento and orcamento.tipo == Orcamento.TIPO_ADITIVO)
        sufixo = f"aditivo_{orcamento.numero_aditivo}_" if eh_aditivo else ""
        nome_arquivo = f"orcamento_{sufixo}{obra.id_obra.replace('/', '_')}.pdf"
        logo_empresa_base64 = obter_imagem_base64(obra.empresa.logo) if obra.empresa and obra.empresa.logo else ''

        total_contratado_final = total_contratado if (total_contratado > 0 or eh_aditivo) else obra.valor_contrato_atualizado

        contexto = {
            'obra': obra,
            'orcamento': orcamento,
            'titulo_planilha': titulo_planilha,
            'eh_aditivo': eh_aditivo,
            'itens_orcamento': itens_orcamento,
            'total_contratado': float(total_contratado_final),
            'total_medido': float(total_medido),
            'percentual_geral': percentual_geral,
            'data_emissao': hoje_formatado,
            'logo_empresa_base64': logo_empresa_base64,
        }

        return gerar_pdf('relatorios/orcamento_acumulado.html', contexto, nome_arquivo, request=request, download=download)


class RelatorioMensagensObraView(APIView):
    """
    Gera o PDF oficial com a transcrição cronológica das mensagens do chat da obra.
    Suporta seleção de canal ('empresa' ou 'fiscais'), mantendo isolamento da empresa.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        obra = get_object_or_404(
            Obra.objects.select_related('empresa__usuario'),
            pk=id
        )
        verificar_acesso_obra(request.user, obra)

        canal = (request.query_params.get('canal') or MensagemObra.CANAL_EMPRESA).strip().lower()
        if canal not in (MensagemObra.CANAL_EMPRESA, MensagemObra.CANAL_FISCAIS):
            return Response(
                {'erro': 'Canal inválido. Informe "empresa" ou "fiscais".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if request.user.tipo == 'empresa' and canal == MensagemObra.CANAL_FISCAIS:
            raise PermissionDenied('A empresa não possui acesso ao canal interno dos fiscais.')

        download = request.query_params.get('download', 'false').lower() == 'true'

        mensagens_qs = (
            MensagemObra.objects.filter(obra=obra, canal=canal)
            .select_related('autor', 'autor__engenheiro')
            .order_by('criado_em', 'id')
        )

        mensagens_list = []
        participantes = []
        participantes_vistos = set()

        for idx, msg in enumerate(mensagens_qs, start=1):
            autor = msg.autor
            if autor.tipo == 'engenheiro' and hasattr(autor, 'engenheiro') and autor.engenheiro.cargo:
                autor_cargo = autor.engenheiro.cargo
            elif autor.tipo == 'proinfra':
                autor_cargo = 'Administração / PROINFRA'
            elif autor.tipo == 'empresa':
                autor_cargo = 'Empresa Contratada'
            else:
                autor_cargo = autor.get_tipo_display()

            dt_local = timezone.localtime(msg.criado_em)
            mensagens_list.append({
                'indice': idx,
                'id': msg.id,
                'autor_nome': autor.nome,
                'autor_tipo': autor.tipo,
                'autor_cargo': autor_cargo,
                'texto': msg.texto,
                'data_hora': dt_local.strftime('%d/%m/%Y às %H:%M:%S'),
                'data_curta': dt_local.strftime('%d/%m/%Y'),
                'hora_curta': dt_local.strftime('%H:%M:%S'),
            })

            chave_part = (autor.nome, autor_cargo)
            if chave_part not in participantes_vistos:
                participantes_vistos.add(chave_part)
                participantes.append({'nome': autor.nome, 'cargo': autor_cargo})

        agora_local = timezone.localtime(timezone.now())
        canal_label = (
            'Somente Fiscais' if canal == MensagemObra.CANAL_FISCAIS else 'Fiscais e Empresa'
        )
        nome_arquivo = f"mensagens_{canal}_{obra.id_obra.replace('/', '_')}.pdf"
        logo_empresa_base64 = (
            obter_imagem_base64(obra.empresa.logo)
            if obra.empresa and obra.empresa.logo
            else ''
        )

        contexto = {
            'obra': obra,
            'canal': canal,
            'canal_label': canal_label,
            'mensagens': mensagens_list,
            'total_mensagens': len(mensagens_list),
            'participantes': participantes,
            'periodo_inicio': mensagens_list[0]['data_hora'] if mensagens_list else None,
            'periodo_fim': mensagens_list[-1]['data_hora'] if mensagens_list else None,
            'data_emissao': agora_local.strftime('%d/%m/%Y às %H:%M'),
            'gerado_por': request.user.nome,
            'logo_empresa_base64': logo_empresa_base64,
        }

        return gerar_pdf(
            'relatorios/mensagens_obra.html',
            contexto,
            nome_arquivo,
            request=request,
            download=download,
        )
