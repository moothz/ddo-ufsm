from collections import defaultdict
from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from apps.orcamentos.models import Orcamento
from apps.vistorias.models import Vistoria
from .models import Medicao, ItemMedicao


def obter_valor_total_obra(obra, orcamento=None):
    """
    Retorna o valor total de referência da planilha informada (ou soma das
    planilhas original e aditivas da obra, sem incidência de reajuste), usando
    valor_contrato como fallback.
    """
    total = Decimal('0.00')
    orcamentos_alvo = [orcamento] if orcamento is not None else list(obra.orcamentos.prefetch_related('itens').all())

    for orc in orcamentos_alvo:
        if not orc:
            continue
        itens = list(orc.itens.all())
        folhas = [i for i in itens if not i.eh_item_pai]
        if folhas:
            total += sum((i.quantidade_contratada * i.valor_unitario for i in folhas), Decimal('0.00'))
        else:
            raizes = [i for i in itens if i.item_pai_id is None]
            if raizes:
                total += sum((i.valor_total_base for i in raizes), Decimal('0.00'))

    if total <= Decimal('0.00') and orcamento is None:
        total = obra.valor_contrato_atualizado or Decimal('0.00')

    return total


def validar_usuario_fiscal_obra(user, obra):
    """Permite ação apenas a PROINFRA/superuser ou engenheiro fiscal vinculado à obra."""
    if user.tipo == 'proinfra' or user.is_superuser:
        return
    if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
        if obra.engenheiros.filter(id=user.engenheiro.id).exists():
            return
        raise PermissionDenied('Você não é fiscal vinculado a esta obra.')
    raise PermissionDenied('Apenas engenheiros fiscais vinculados ou PROINFRA podem realizar esta ação.')


def vincular_vistoria_medicao(medicao, vistoria, user):
    """
    Vincula ou desvincula (quando vistoria is None) uma Vistoria Pré-Medição a uma Medição.
    Garante permissões de fiscal vinculado/PROINFRA e imutabilidade de medições aprovadas.
    Permite que um mesmo relatório de Vistoria Pré-Medição seja vinculado a mais de um boletim
    de medição da mesma obra (ex.: Medição do Contrato + Medição de Reajuste / Aditivo).
    """
    validar_usuario_fiscal_obra(user, medicao.obra)

    if medicao.status == Medicao.STATUS_APROVADA:
        raise PermissionDenied(
            'Medições aprovadas são imutáveis e não podem ter a vistoria alterada.'
        )

    if vistoria is None:
        medicao.vistoria_pre_medicao = None
        medicao.save(update_fields=['vistoria_pre_medicao', 'atualizado_em'])
        return medicao

    if vistoria.obra_id != medicao.obra_id:
        raise serializers.ValidationError({
            'erro': 'A vistoria pré-medição selecionada não pertence à mesma obra desta medição.'
        })

    if vistoria.tipo != Vistoria.TIPO_PRE_MEDICAO:
        raise serializers.ValidationError({
            'erro': 'Apenas vistorias do tipo Pré-Medição podem ser vinculadas a uma medição.'
        })

    with transaction.atomic():
        medicao.vistoria_pre_medicao = vistoria
        medicao.save(update_fields=['vistoria_pre_medicao', 'atualizado_em'])

    return medicao


def listar_medicoes_escopo_planilha(obra, orcamento=None):
    """
    Retorna as medições da obra pertencentes à mesma planilha orçamentária
    (Orçamento Original ou Termo Aditivo específico), em ordem cronológica (numero, id).
    """
    qs = Medicao.objects.filter(obra=obra)
    if orcamento and orcamento.tipo == Orcamento.TIPO_ADITIVO:
        qs = qs.filter(tipo_medicao=Medicao.TIPO_ADITIVO, orcamento_id=orcamento.id)
    elif orcamento and orcamento.tipo == Orcamento.TIPO_ORIGINAL:
        qs = qs.filter(
            tipo_medicao=Medicao.TIPO_CONTRATO,
            orcamento_id__in=[orcamento.id],
        ) | Medicao.objects.filter(
            obra=obra,
            tipo_medicao=Medicao.TIPO_CONTRATO,
            orcamento__isnull=True,
        )
    else:
        qs = qs.filter(tipo_medicao=Medicao.TIPO_CONTRATO)

    return list(qs.order_by('numero', 'id'))


def _coletar_folhas_descendentes(item_pai, folhas, filhos_por_pai):
    prefixo = f"{item_pai.codigo}."
    desc = [f for f in folhas if f.codigo.startswith(prefixo)]
    if desc:
        return desc

    resultado = []
    pilha = list(filhos_por_pai.get(item_pai.id, []))
    vistos = set()
    while pilha:
        atual = pilha.pop()
        if atual.id in vistos:
            continue
        vistos.add(atual.id)
        if not atual.eh_item_pai:
            resultado.append(atual)
        else:
            pilha.extend(filhos_por_pai.get(atual.id, []))
    return resultado


def build_boletim_medicao(
    obra,
    orcamento=None,
    medicoes_selecionadas=None,
    para_formulario=False,
    medicao_em_edicao=None,
    as_float=False,
):
    """
    Monta a estrutura completa do Boletim de Medição no padrão TCU:
    - Colunas base: Item, Código, Banco, Descrição, Und, Quant. Contratada (F), V. Unit. c/ BDI (G), Valor Total (H = F*G)
    - Acumulado Anterior: Quant. (I), % (J = I/F), Valor R$ (K = I*G)
    - Medição Atual:      Quant. (L), % (M = L/F), Valor R$ (N = L*G)
    - Acumulado Total:    Quant. (O = I+L), % (P = O/F), Valor R$ (Q = O*G)
    - Saldo a Medir:      Quant. (R = F-O), % (S = R/F), Valor R$ (T = H-Q)
    - Linhas de grupo/subgrupo exibem os somatórios na própria linha do título, com % ponderado pelo valor.
    - Valores não são arredondados por item durante os somatórios.
    """
    if orcamento is None:
        orcamento = getattr(obra, 'orcamento', None)

    def _conv(val):
        return float(val) if as_float else val

    todas_escopo = listar_medicoes_escopo_planilha(obra, orcamento=orcamento)

    if para_formulario:
        if medicao_em_edicao is not None:
            medicoes_anteriores = [
                m for m in todas_escopo
                if m.status == Medicao.STATUS_APROVADA
                and m.id != medicao_em_edicao.id
                and (
                    m.numero < medicao_em_edicao.numero
                    or (m.numero == medicao_em_edicao.numero and m.id < medicao_em_edicao.id)
                )
            ]
            medicoes_atuais = [medicao_em_edicao]
        else:
            medicoes_anteriores = [m for m in todas_escopo if m.status == Medicao.STATUS_APROVADA]
            medicoes_atuais = []
    else:
        medicoes_atuais = sorted(
            list(medicoes_selecionadas or []),
            key=lambda m: (m.numero, m.id),
        )
        if medicoes_atuais:
            primeira = medicoes_atuais[0]
            atuais_ids = {m.id for m in medicoes_atuais}
            medicoes_anteriores = [
                m for m in todas_escopo
                if m.status == Medicao.STATUS_APROVADA
                and m.id not in atuais_ids
                and (
                    m.numero < primeira.numero
                    or (m.numero == primeira.numero and m.id < primeira.id)
                )
            ]
        else:
            medicoes_anteriores = [m for m in todas_escopo if m.status == Medicao.STATUS_APROVADA]

    ant_ids = {m.id for m in medicoes_anteriores}
    atu_ids = {m.id for m in medicoes_atuais}
    relevantes_ids = ant_ids | atu_ids

    qtd_ant_por_item = defaultdict(lambda: Decimal('0'))
    qtd_atu_por_item = defaultdict(lambda: Decimal('0'))

    if orcamento and relevantes_ids:
        ims_qs = ItemMedicao.objects.filter(
            medicao_id__in=relevantes_ids,
            item_orcamento__orcamento_id=orcamento.id,
        ).values_list('medicao_id', 'item_orcamento_id', 'quantidade')
        for med_id, item_orc_id, qtd in ims_qs:
            q_dec = Decimal(str(qtd or '0'))
            if med_id in ant_ids:
                qtd_ant_por_item[item_orc_id] += q_dec
            if med_id in atu_ids:
                qtd_atu_por_item[item_orc_id] += q_dec

    itens_qs = (
        list(orcamento.itens.select_related('orcamento').all().order_by('ordem', 'id'))
        if orcamento
        else []
    )

    filhos_por_pai = defaultdict(list)
    for it in itens_qs:
        if it.item_pai_id:
            filhos_por_pai[it.item_pai_id].append(it)

    folhas = [it for it in itens_qs if not it.eh_item_pai]
    C_100 = Decimal('100')
    ZERO = Decimal('0')

    # Passo 1: Cálculo exato (sem arredondamento intermediário por item) para todos os itens folha
    for item in folhas:
        F = Decimal(str(item.quantidade_contratada or '0'))
        G = Decimal(str(item.valor_unitario_reajustado or '0'))
        H = F * G

        I = qtd_ant_por_item.get(item.id, ZERO)
        J = (I / F * C_100) if F > ZERO else ZERO
        K = I * G

        L = qtd_atu_por_item.get(item.id, ZERO)
        M = (L / F * C_100) if F > ZERO else ZERO
        N = L * G

        O = I + L
        P = (O / F * C_100) if F > ZERO else ZERO
        Q = O * G

        R = F - O
        S = (R / F * C_100) if F > ZERO else ZERO
        T = H - Q

        item._F = F
        item._G = G
        item._H = H
        item._I = I
        item._J = J
        item._K = K
        item._L = L
        item._M = M
        item._N = N
        item._O = O
        item._P = P
        item._Q = Q
        item._R = R
        item._S = S
        item._T = T
        item._foi_medido = L > ZERO
        item._acima_contratado = (F > ZERO and O > F) or (F == ZERO and O > ZERO)

    # Passo 2: Montagem da lista hierárquica completa (grupos na própria linha do título + folhas)
    linhas = []
    for item in itens_qs:
        if item.eh_item_pai:
            desc = _coletar_folhas_descendentes(item, folhas, filhos_por_pai)
            H_grp = sum((f._H for f in desc), ZERO)
            K_grp = sum((f._K for f in desc), ZERO)
            N_grp = sum((f._N for f in desc), ZERO)
            Q_grp = sum((f._Q for f in desc), ZERO)
            T_grp = H_grp - Q_grp

            J_grp = (K_grp / H_grp * C_100) if H_grp > ZERO else ZERO
            M_grp = (N_grp / H_grp * C_100) if H_grp > ZERO else ZERO
            P_grp = (Q_grp / H_grp * C_100) if H_grp > ZERO else ZERO
            S_grp = (T_grp / H_grp * C_100) if H_grp > ZERO else ZERO

            linhas.append({
                'id': item.id,
                'ordem': item.ordem,
                'codigo': item.codigo,
                'codigo_composicao': item.codigo_composicao or '',
                'banco': item.banco or '',
                'descricao': item.descricao,
                'unidade': item.unidade or '',
                'eh_item_pai': True,
                'nivel': (item.codigo or '').count('.'),
                'quantidade_contratada': None,
                'valor_unitario': None,
                'valor_total_contratado': _conv(H_grp),
                'qtd_anterior': None,
                'pct_anterior': _conv(J_grp),
                'valor_anterior': _conv(K_grp),
                'qtd_atual': None,
                'pct_atual': _conv(M_grp),
                'valor_atual': _conv(N_grp),
                'qtd_acumulada': None,
                'pct_acumulado': _conv(P_grp),
                'valor_acumulado': _conv(Q_grp),
                'qtd_saldo': None,
                'pct_saldo': _conv(S_grp),
                'valor_saldo': _conv(T_grp),
                'foi_medido': N_grp > ZERO,
                'acima_contratado': any(f._acima_contratado for f in desc),
            })
        else:
            linhas.append({
                'id': item.id,
                'ordem': item.ordem,
                'codigo': item.codigo,
                'codigo_composicao': item.codigo_composicao or '',
                'banco': item.banco or '',
                'descricao': item.descricao,
                'unidade': item.unidade or '',
                'eh_item_pai': False,
                'nivel': (item.codigo or '').count('.'),
                'quantidade_contratada': _conv(item._F),
                'valor_unitario': _conv(item._G),
                'valor_total_contratado': _conv(item._H),
                'qtd_anterior': _conv(item._I),
                'pct_anterior': _conv(item._J),
                'valor_anterior': _conv(item._K),
                'qtd_atual': _conv(item._L),
                'pct_atual': _conv(item._M),
                'valor_atual': _conv(item._N),
                'qtd_acumulada': _conv(item._O),
                'pct_acumulado': _conv(item._P),
                'valor_acumulado': _conv(item._Q),
                'qtd_saldo': _conv(item._R),
                'pct_saldo': _conv(item._S),
                'valor_saldo': _conv(item._T),
                'foi_medido': item._foi_medido,
                'acima_contratado': item._acima_contratado,
            })

    # Passo 3: Total Geral da Planilha / Obra
    H_tot = sum((f._H for f in folhas), ZERO)
    if H_tot <= ZERO and (not orcamento or orcamento.tipo == Orcamento.TIPO_ORIGINAL):
        H_tot = Decimal(str(obra.valor_contrato_atualizado or '0'))

    K_tot = sum((f._K for f in folhas), ZERO)
    N_tot = sum((f._N for f in folhas), ZERO)
    Q_tot = sum((f._Q for f in folhas), ZERO)
    T_tot = H_tot - Q_tot

    J_tot = (K_tot / H_tot * C_100) if H_tot > ZERO else ZERO
    M_tot = (N_tot / H_tot * C_100) if H_tot > ZERO else ZERO
    P_tot = (Q_tot / H_tot * C_100) if H_tot > ZERO else ZERO
    S_tot = (T_tot / H_tot * C_100) if H_tot > ZERO else ZERO

    totais = {
        'valor_total_contratado': _conv(H_tot),
        'pct_anterior': _conv(J_tot),
        'valor_anterior': _conv(K_tot),
        'pct_atual': _conv(M_tot),
        'valor_atual': _conv(N_tot),
        'pct_acumulado': _conv(P_tot),
        'valor_acumulado': _conv(Q_tot),
        'pct_saldo': _conv(S_tot),
        'valor_saldo': _conv(T_tot),
        'itens_medidos_count': sum(1 for f in folhas if f._foi_medido),
        'total_itens_folha': len(folhas),
        'itens_acima_contratado_count': sum(1 for f in folhas if f._acima_contratado),
    }

    return {
        'orcamento_id': orcamento.id if orcamento else None,
        'orcamento_titulo': orcamento.titulo_exibicao if orcamento else 'Orçamento Original',
        'eh_aditivo': bool(orcamento and orcamento.tipo == Orcamento.TIPO_ADITIVO),
        'medicoes_anteriores_numeros': [m.numero for m in medicoes_anteriores],
        'medicoes_atuais_numeros': [m.numero for m in medicoes_atuais],
        'itens': linhas,
        'totais': totais,
    }


def build_resumo_quantidades_medicoes(obra, orcamento=None, incluir_nao_aprovadas=True):
    """
    Constrói a matriz 'Resumo Quantidades' (consulta das quantidades de todas as medições
    lado a lado, total medido, %, saldo e alerta de quantidade acima do contratado).
    """
    if orcamento is None:
        orcamento = getattr(obra, 'orcamento', None)

    medicoes_escopo = listar_medicoes_escopo_planilha(obra, orcamento=orcamento)
    if not incluir_nao_aprovadas:
        medicoes_escopo = [m for m in medicoes_escopo if m.status == Medicao.STATUS_APROVADA]

    medicoes_cols = [
        {
            'id': m.id,
            'numero': m.numero,
            'label': f"Med. {m.numero:02d}",
            'status': m.status,
            'status_display': m.get_status_display(),
            'data_inicio': m.data_inicio,
            'data_fim': m.data_fim,
            'valor_total': float(m.valor_total),
        }
        for m in medicoes_escopo
    ]

    med_ids = [m.id for m in medicoes_escopo]
    qtd_matrix = defaultdict(dict)
    if orcamento and med_ids:
        for med_id, item_orc_id, qtd in ItemMedicao.objects.filter(
            medicao_id__in=med_ids,
            item_orcamento__orcamento_id=orcamento.id,
        ).values_list('medicao_id', 'item_orcamento_id', 'quantidade'):
            qtd_matrix[item_orc_id][med_id] = Decimal(str(qtd or '0'))

    itens_qs = (
        list(orcamento.itens.select_related('orcamento').all().order_by('ordem', 'id'))
        if orcamento
        else []
    )
    ZERO = Decimal('0')
    C_100 = Decimal('100')

    linhas = []
    for item in itens_qs:
        if item.eh_item_pai:
            linhas.append({
                'id': item.id,
                'codigo': item.codigo,
                'codigo_composicao': item.codigo_composicao or '',
                'banco': item.banco or '',
                'descricao': item.descricao,
                'unidade': '',
                'eh_item_pai': True,
                'quantidade_contratada': None,
                'quantidades_por_medicao': {},
                'total_medido_aprovado': None,
                'total_medido_geral': None,
                'pct_acumulado': None,
                'saldo_quantidade': None,
                'acima_contratado': False,
            })
            continue

        F = Decimal(str(item.quantidade_contratada or '0'))
        por_med = {}
        soma_aprovada = ZERO
        soma_geral = ZERO
        for m in medicoes_escopo:
            q = qtd_matrix.get(item.id, {}).get(m.id, ZERO)
            por_med[str(m.id)] = float(q)
            soma_geral += q
            if m.status == Medicao.STATUS_APROVADA:
                soma_aprovada += q

        saldo = F - soma_aprovada
        pct = (soma_aprovada / F * C_100) if F > ZERO else ZERO
        acima = (F > ZERO and soma_aprovada > F) or (F == ZERO and soma_aprovada > ZERO) or (F > ZERO and soma_geral > F)

        linhas.append({
            'id': item.id,
            'codigo': item.codigo,
            'codigo_composicao': item.codigo_composicao or '',
            'banco': item.banco or '',
            'descricao': item.descricao,
            'unidade': item.unidade or '',
            'eh_item_pai': False,
            'quantidade_contratada': float(F),
            'quantidades_por_medicao': por_med,
            'total_medido_aprovado': float(soma_aprovada),
            'total_medido_geral': float(soma_geral),
            'pct_acumulado': float(pct),
            'saldo_quantidade': float(saldo),
            'acima_contratado': acima,
        })

    return {
        'orcamento_id': orcamento.id if orcamento else None,
        'orcamento_titulo': orcamento.titulo_exibicao if orcamento else 'Orçamento Original',
        'medicoes': medicoes_cols,
        'itens': linhas,
    }
