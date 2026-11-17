from decimal import Decimal


def build_reajuste_demonstrativo(obra, medicao_destaque=None):
    """
    Constrói os dados estruturados do Demonstrativo de Reajustes em separado
    das planilhas orçamentárias (Contrato Original e Aditivos).
    """
    orcamento_original = (
        obra.orcamentos.filter(tipo='original').order_by('id').first()
        or obra.orcamentos.order_by('numero_aditivo', 'id').first()
    )

    reajuste_pct = orcamento_original.reajuste_percentual if orcamento_original else Decimal('0.0000')
    data_base = orcamento_original.reajuste_data_base if orcamento_original else None
    valor_previsto = orcamento_original.reajuste_valor_previsto if orcamento_original else Decimal('0.00')

    reajustes_qs = list(
        obra.medicoes.filter(tipo_medicao='reajuste')
        .select_related('medicao_referencia__orcamento', 'aprovada_por__usuario')
        .order_by('numero', 'id')
    )

    linhas = []
    acumulado_geral = Decimal('0.00')
    total_aprovado = Decimal('0.00')

    for m in reajustes_qs:
        pct_linha = m.reajuste_percentual_aplicado if m.reajuste_percentual_aplicado is not None else reajuste_pct
        pct_linha = pct_linha or Decimal('0.0000')

        val_nota = Decimal(str(m.valor_total or '0.00'))
        if m.medicao_referencia:
            val_base = Decimal(str(m.medicao_referencia.valor_total or '0.00'))
            desc_default = (
                f"MEDIÇÃO {m.medicao_referencia.numero:02d}"
                if m.medicao_referencia.tipo_medicao == 'contrato'
                else f"MEDIÇÃO {m.medicao_referencia.numero:02d} ({m.medicao_referencia.orcamento.titulo_exibicao if m.medicao_referencia.orcamento else 'Aditivo'})"
            )
        else:
            val_base = round(val_nota / pct_linha, 2) if pct_linha > Decimal('0.0000') else Decimal('0.00')
            desc_default = f"REAJUSTE #{m.numero:02d}"

        anteriores = acumulado_geral
        acumulado_geral += val_nota
        if m.status == 'aprovada':
            total_aprovado += val_nota

        saldo_linha = (valor_previsto - acumulado_geral) if valor_previsto > Decimal('0.00') else Decimal('0.00')
        data_ref = m.data_fim or (m.data_aprovacao.date() if m.data_aprovacao else m.data_criacao.date())

        linhas.append({
            'medicao_id': m.id,
            'numero': m.numero,
            'data': data_ref,
            'descricao': m.descricao_referencia or desc_default,
            'medicao_referencia_id': m.medicao_referencia_id,
            'medicao_referencia_numero': m.medicao_referencia.numero if m.medicao_referencia else None,
            'medicao_referencia_tipo': m.medicao_referencia.tipo_medicao if m.medicao_referencia else None,
            'total_medicao_base': float(round(val_base, 2)),
            'reajuste_percentual': float(pct_linha),
            'reajuste_percentual_exibicao': float(round(pct_linha * Decimal('100.0'), 4)),
            'valor_reajuste': float(round(val_nota, 2)),
            'medicoes_anteriores': float(round(anteriores, 2)),
            'acumulado_total': float(round(acumulado_geral, 2)),
            'saldo': float(round(saldo_linha, 2)),
            'status': m.status,
            'status_display': m.get_status_display(),
            'destacada': bool(medicao_destaque and m.id == medicao_destaque.id),
        })

    saldo_atual = (valor_previsto - acumulado_geral) if valor_previsto > Decimal('0.00') else Decimal('0.00')

    medicoes_elegiveis_qs = (
        obra.medicoes.filter(tipo_medicao__in=['contrato', 'aditivo'])
        .select_related('orcamento')
        .order_by('tipo_medicao', 'numero', 'id')
    )
    medicoes_elegiveis = []
    for me in medicoes_elegiveis_qs:
        planilha_nome = (
            me.orcamento.titulo_exibicao
            if me.orcamento
            else ('Orçamento Original' if me.tipo_medicao == 'contrato' else 'Aditivo')
        )
        medicoes_elegiveis.append({
            'id': me.id,
            'numero': me.numero,
            'tipo_medicao': me.tipo_medicao,
            'planilha_titulo': planilha_nome,
            'status': me.status,
            'status_display': me.get_status_display(),
            'data_inicio': me.data_inicio,
            'data_fim': me.data_fim,
            'valor_total': float(round(Decimal(str(me.valor_total)), 2)),
        })

    return {
        'obra_id': obra.id,
        'id_obra': obra.id_obra,
        'obra_nome': obra.nome,
        'contrato': obra.numero_contrato,
        'reajuste_percentual': float(reajuste_pct),
        'reajuste_percentual_exibicao': float(round(reajuste_pct * Decimal('100.0'), 4)),
        'reajuste_data_base': data_base,
        'reajuste_valor_previsto': float(round(valor_previsto, 2)),
        'total_reajustes_aprovados': float(round(total_aprovado, 2)),
        'total_reajustes_geral': float(round(acumulado_geral, 2)),
        'saldo_reajuste': float(round(saldo_atual, 2)),
        'linhas': linhas,
        'medicoes_elegiveis': medicoes_elegiveis,
    }
